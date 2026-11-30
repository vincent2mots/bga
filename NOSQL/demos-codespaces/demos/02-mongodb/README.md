# Démo 2 — MongoDB : base orientée documents

**Chapitre du cours :** 3 · Familles NoSQL › Documents (JSON) — et chapitre 2 (modèle de l'agrégat, réplication)
**Durée :** 25 à 30 min
**Cas d'usage :** catalogue e-commerce dont les produits n'ont pas tous les mêmes attributs

> **Message clé :** le document JSON = **l'agrégat** du chapitre 2. On stocke ensemble ce qu'on lit ensemble (produit + ses avis), le schéma est souple mais contrôlable, et l'on garde un vrai langage de requête (filtres, index secondaires, agrégations), contrairement au clé-valeur.

## Préparation

```bash
./demo up mongo      # replica set de 3 nœuds, ~20 s
./demo load mongo    # 20 000 produits, 1 000 clients, 5 000 commandes (~10 s)
./demo shell mongo
```

---

## Étape 1 — Un document, des schémas différents (5 min)

```js
db.produits.findOne({ categorie: "smartphone" })
db.produits.findOne({ categorie: "livre" })
db.produits.findOne({ categorie: "electromenager" })
```

👉 Faire remarquer : même collection, **attributs différents** selon la catégorie, objets imbriqués (`dimensions_cm`), tableaux (`couleurs`, `avis`). En relationnel : une table par catégorie, ou un modèle EAV illisible, ou des colonnes NULL partout.

Ajouter un champ sans `ALTER TABLE` :
```js
db.produits.insertOne({ _id: 99999, categorie: "smartphone", nom: "Fairfone 6", prix: 549,
  reparabilite: { indice: 9.3, pieces_detachees: true }, avis: [] })
```

## Étape 2 — Requêtes riches (5 min)

```js
// Smartphones 5G avec au moins 256 Go, moins de 600 €
db.produits.find(
  { categorie: "smartphone", reseau: "5G", stockage_go: { $gte: 256 }, prix: { $lt: 600 } },
  { nom: 1, prix: 1, stockage_go: 1, _id: 0 }
).sort({ prix: 1 }).limit(5)

// Requête sur un sous-document et dans un tableau d'objets
db.produits.find({ "entretien.lavage_max": 30, "avis.note": 1 }).count()

// Mise à jour atomique d'un document : ajout d'un avis
db.produits.updateOne({ _id: 1 }, { $push: { avis: { auteur: "Vincent", note: 5, commentaire: "Démo réussie" } } })
```

## Étape 3 — Index et plan d'exécution (5 min)

```js
db.produits.find({ marque: "Krups", prix: { $lt: 100 } }).explain("executionStats").executionStats
```
Noter `totalDocsExamined` ≈ 20 000 et le stage **COLLSCAN**.

```js
db.produits.createIndex({ marque: 1, prix: 1 })
db.produits.find({ marque: "Krups", prix: { $lt: 100 } }).explain("executionStats").executionStats
```
👉 `totalDocsExamined` ≈ nombre de résultats, stage **IXSCAN**. Mêmes notions qu'en SQL : un NoSQL documents se tune comme un SGBDR.

## Étape 4 — Pipeline d'agrégation (5 min)

```js
// Note moyenne et nombre d'avis par catégorie
db.produits.aggregate([
  { $unwind: "$avis" },
  { $group: { _id: "$categorie", note_moyenne: { $avg: "$avis.note" }, nb_avis: { $sum: 1 } } },
  { $sort: { note_moyenne: -1 } }
])

// Chiffre d'affaires par ville : jointure entre collections ($lookup)
db.commandes.aggregate([
  { $match: { statut: { $ne: "annulée" } } },
  { $unwind: "$lignes" },
  { $lookup: { from: "produits", localField: "lignes.produit_id", foreignField: "_id", as: "p" } },
  { $lookup: { from: "clients", localField: "client_id", foreignField: "_id", as: "c" } },
  { $group: { _id: { $first: "$c.ville" },
              ca: { $sum: { $multiply: ["$lignes.quantite", { $first: "$p.prix" }] } } } },
  { $sort: { ca: -1 } }
])
```

👉 Débat **imbriquer ou référencer** : les avis sont imbriqués (lus avec le produit, bornés en nombre), les commandes sont référencées (volumineuses, croissance illimitée, la limite d'un document est de 16 Mo). `$lookup` existe mais coûte cher : si on en a partout, le modèle est mal pensé… ou il fallait du relationnel.

## Étape 5 — Schéma souple… mais contrôlable (3 min)

```js
db.runCommand({ collMod: "clients", validator: { $jsonSchema: {
  bsonType: "object", required: ["prenom", "ville"],
  properties: { fidelite: { enum: ["bronze", "argent", "or"] } } } } })

db.clients.insertOne({ _id: 5000, prenom: "Zoé", ville: "Brest", fidelite: "platine" })   // refusé
db.clients.insertOne({ _id: 5000, prenom: "Zoé", ville: "Brest", fidelite: "or" })        // accepté
```

## Étape 6 — Haute disponibilité : réplication et élection (6 min)

```js
rs.status().members.map(m => ({ nom: m.name, etat: m.stateStr }))
```
Dans un **autre terminal**, tuer le primaire :
```bash
docker stop mongo1
```
Revenir dans mongosh : il tourne dans le conteneur `mongo3` et sa chaîne de connexion liste les 3 nœuds, il bascule donc tout seul vers le nouveau primaire :
```js
rs.status().members.map(m => ({ nom: m.name, etat: m.stateStr, sante: m.health }))
db.produits.insertOne({ _id: 100000, nom: "écrit pendant la panne", categorie: "test" })
```
👉 Un secondaire est élu primaire en ~10 s ; l'appli continue d'écrire. Redémarrer : `docker start mongo1`. Comme il a une priorité plus forte, il reprend la main après resynchronisation.

Pour illustrer le chapitre 2 (cohérence réglable) :
```js
db.produits.insertOne({ _id: 100001, nom: "écriture sûre" }, { writeConcern: { w: "majority" } })
db.produits.find({ _id: 100001 }).readConcern("majority")
db.getMongo().setReadPref("secondaryPreferred")   // lecture sur un secondaire : potentiellement en retard
```

## Points de discussion

| Atout | Limite |
|---|---|
| Modèle proche des objets applicatifs (JSON) | Jointures possibles mais coûteuses |
| Schéma souple + validation optionnelle | Duplication de données à gérer (dénormalisation) |
| Index secondaires, agrégations, recherche, géo | Le sharding exige de bien choisir la clé de partition |
| Réplication et basculement automatiques | Transactions multi-documents possibles, mais à limiter |

Équivalents managés : MongoDB Atlas (multi-cloud), Amazon DocumentDB, Azure Cosmos DB (API MongoDB). Alternative open source au cours : Couchbase.
