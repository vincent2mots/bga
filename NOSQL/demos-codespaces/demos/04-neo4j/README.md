# Démo 4 — Neo4j : base orientée graphes

**Chapitre du cours :** 3 · Familles NoSQL › Graphes — et chapitre 5 (algorithmes de graphes, PageRank)
**Durée :** 25 min
**Cas d'usage :** détection de fraude (anneaux de comptes partageant téléphone, adresse, terminal), recommandation, influence dans un réseau de parrainage

> **Message clé :** dans un graphe, **les relations sont des données de premier rang**, stockées physiquement : naviguer de proche en proche coûte le même prix quelle que soit la taille de la base (*index-free adjacency*). Les questions du type « qui est relié à qui, par quel chemin, à combien de sauts ? » deviennent simples, là où le SQL empile des jointures ou des CTE récursives.

## Préparation

```bash
./demo up neo4j      # ~1 min (téléchargement du plugin Graph Data Science au 1er démarrage)
./demo load neo4j    # 1 000 clients, 50 commerçants, ~5 000 relations
```

**Deux façons de présenter :**

1. **Neo4j Browser (visuel, recommandé)** : `./demo urls neo4j`, ouvrir l'URL du port 7474.
   Dans l'onglet **Ports** de VS Code, clic droit sur le port **7687** › *Port Visibility* › **Public**.
   Dans l'écran de connexion de Neo4j Browser :
   - Connect URL : `neo4j+s://<nom-du-codespace>-7687.app.github.dev:443` (l'adresse du port 7687 affichée dans l'onglet Ports, sans `https://`)
   - Utilisateur `neo4j`, mot de passe `formation123`
2. **Terminal** (toujours fonctionnel) : `./demo shell neo4j`, résultats en tableau.

---

## Étape 1 — Le modèle (3 min)

```cypher
CALL db.schema.visualization();
MATCH (c:Client {id: 6})-[r]-(x) RETURN c, r, x;
```
👉 Nœuds avec étiquettes et propriétés, relations typées et orientées, elles-mêmes porteuses de propriétés (`ACHETE {montant, date}`). Pas de table de liaison.

## Étape 2 — Détecter les identifiants partagés (5 min)

```cypher
MATCH (c:Client)-[:A_TELEPHONE|HABITE|UTILISE]->(ident)
WITH ident, collect(c.id) AS clients WHERE size(clients) > 2
RETURN labels(ident)[0] AS type, coalesce(ident.numero, ident.libelle, ident.id) AS identifiant, clients
ORDER BY size(clients) DESC;
```

Visualiser les anneaux dans le Browser :
```cypher
MATCH p = (c:Client)-[:A_TELEPHONE|HABITE|UTILISE]->(ident)<-[:A_TELEPHONE|HABITE|UTILISE]-(:Client)
WHERE c.id <= 18
RETURN p;
```
👉 On voit trois groupes suspects… dont deux sont en fait reliés par un même terminal (client 6 et clients 16-18).

## Étape 3 — Chemins de longueur variable (5 min) ⭐

```cypher
// Tous les clients reliés au client 1, directement ou indirectement, jusqu'à 6 sauts
MATCH (a:Client {id: 1})-[:A_TELEPHONE|HABITE|UTILISE*1..6]-(b:Client)
RETURN DISTINCT b.id AS client_lie ORDER BY client_lie;

// Le plus court chemin entre deux clients
MATCH (a:Client {id: 1}), (b:Client {id: 13})
MATCH p = shortestPath((a)-[:A_TELEPHONE|HABITE|UTILISE*]-(b))
RETURN [n IN nodes(p) | coalesce(n.nom, n.numero, n.libelle, n.id)] AS chemin;
```

👉 **Équivalent SQL** à montrer au tableau : une CTE récursive avec trois tables de liaison (`client_telephone`, `client_adresse`, `client_appareil`), une `UNION` par type de lien et une détection de cycles. Illisible, et le coût explose à chaque saut supplémentaire (jointures sur des index globaux), alors qu'ici chaque saut suit un pointeur.

## Étape 4 — Recommandation « ils ont aussi acheté chez… » (3 min)

```cypher
MATCH (moi:Client {id: 500})-[:ACHETE]->(m:Commercant)<-[:ACHETE]-(autre:Client)-[:ACHETE]->(reco:Commercant)
WHERE NOT (moi)-[:ACHETE]->(reco)
RETURN reco.nom AS commercant, reco.categorie AS categorie, count(DISTINCT autre) AS score
ORDER BY score DESC LIMIT 5;
```
👉 Filtrage collaboratif en 3 lignes, en temps réel, sans pré-calcul.

## Étape 5 — Algorithmes de graphes : composantes connexes et PageRank (7 min)

Le plugin **Graph Data Science** projette le graphe en mémoire et exécute des algorithmes parallèles.

**Composantes connexes (WCC) : retrouver automatiquement les anneaux**
```cypher
CALL gds.graph.drop('identites', false);
CALL gds.graph.project('identites', ['Client', 'Telephone', 'Adresse', 'Appareil'],
  {A_TELEPHONE: {orientation: 'UNDIRECTED'}, HABITE: {orientation: 'UNDIRECTED'}, UTILISE: {orientation: 'UNDIRECTED'}});

CALL gds.wcc.stream('identites') YIELD nodeId, componentId
WITH gds.util.asNode(nodeId) AS n, componentId WHERE n:Client
WITH componentId, collect(n.id) AS clients WHERE size(clients) > 2
RETURN size(clients) AS taille, clients ORDER BY taille DESC;
```
👉 Les foyers légitimes (2 personnes à la même adresse) sont écartés ; restent deux anneaux de 12 et 6 comptes.

**PageRank : qui sont les parrains les plus influents ?**
```cypher
CALL gds.graph.drop('parrainages', false);
CALL gds.graph.project('parrainages', 'Client', {A_PARRAINE: {orientation: 'REVERSE'}});

CALL gds.pageRank.stream('parrainages') YIELD nodeId, score
RETURN gds.util.asNode(nodeId).nom AS client, round(score, 2) AS score
ORDER BY score DESC LIMIT 10;
```
👉 Lien direct avec le chapitre 5 : PageRank, l'algorithme historique de Google, appliqué à un réseau de parrainage. Comparer avec le simple nombre de filleuls :
```cypher
MATCH (p:Client)-[:A_PARRAINE]->(f) RETURN p.nom, count(f) AS filleuls ORDER BY filleuls DESC LIMIT 5;
```
PageRank valorise aussi les filleuls de filleuls.

## Points de discussion

| Atout | Limite |
|---|---|
| Parcours de relations en temps constant par saut | Moins adapté aux agrégations massives sur tout le jeu |
| Langage Cypher expressif (normalisé en GQL, ISO 2024) | Scalabilité horizontale plus complexe (sharding d'un graphe) |
| Algorithmes intégrés (centralité, communautés, chemins) | Écosystème et compétences plus rares |

Alternatives : OrientDB / ArcadeDB (multi-modèle), Amazon Neptune, Memgraph, PostgreSQL + Apache AGE. Managé : **Neo4j AuraDB** (offre gratuite, possible de recharger `01-chargement.cypher` dedans pour montrer le DBaaS — mais sans GDS).
