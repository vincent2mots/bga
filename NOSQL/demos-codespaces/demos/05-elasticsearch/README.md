# Démo 5 — Elasticsearch : moteur de recherche JSON

**Chapitre du cours :** 3 · Familles NoSQL › Recherche JSON
**Durée :** 25 min
**Cas d'usage :** un site d'offres d'emploi (3 000 offres) : recherche plein texte en français, fautes de frappe, facettes, géolocalisation

> **Message clé :** Elasticsearch stocke des documents JSON, mais son cœur est l'**index inversé** : il ne répond pas « oui/non » comme une base, il **classe par pertinence**. Il excelle en recherche, filtres à facettes et agrégations analytiques quasi temps réel ; ce n'est pas une base transactionnelle de référence.

## Préparation

```bash
./demo up elastic      # ~1 à 2 min (Elasticsearch puis Kibana)
./demo load elastic    # crée l'index avec analyseur français + 3 000 offres
./demo urls elastic    # ouvrir Kibana > Dev Tools
```

Copier le contenu de [`requetes-kibana.txt`](requetes-kibana.txt) dans la console Dev Tools. Chaque requête s'exécute avec **Ctrl+Entrée**.

---

## Étape 1 — Ce qui se passe à l'indexation : l'analyse (5 min)

Requêtes `_analyze` du bloc 1 :
- `Les Développeuses d'applications travaillaient à l'Hôpital` → quelques racines seulement (`les` et `d'` disparaissent, `Hôpital` devient `hopital`, les pluriels et conjugaisons sont tronqués) : élision, minuscules, mots vides, accents, racinisation.
- `dev IA` → l'analyseur de recherche ajoute les **synonymes** (`developpeur`, `intelligence artificielle`).

👉 Dessiner l'**index inversé** au tableau : terme → liste des documents qui le contiennent. C'est ce qui rend la recherche rapide sur des millions de documents.

## Étape 2 — Pertinence (5 min)

Bloc 2 : observer `_score` et l'ordre des résultats. Le `multi_match` avec `titre^3` fait remonter les offres dont le **titre** contient les mots. `_explain` détaille le calcul **BM25**.

👉 Question à la salle : « comment feriez-vous ça en SQL ? » → `LIKE '%python%'` : pas de racinisation, pas de classement, pas d'index utilisable.

## Étape 3 — Fautes de frappe, synonymes, surlignage (4 min)

Bloc 3 :
- `dévelopeur pyhton` trouve les offres « Développeur Python » (distance de Levenshtein, `fuzziness`)
- `dev js` trouve « Développeur JavaScript » (synonymes)
- le surlignage (`highlight`) renvoie les extraits avec `<em>…</em>`, comme sur un moteur web.

## Étape 4 — Autocomplétion (2 min)

Bloc 4 : `ing int` → « Ingénieur en intelligence artificielle ». Type de champ `search_as_you_type`.

## Étape 5 — Facettes et filtres (5 min) ⭐

Bloc 5 : une seule requête renvoie à la fois les résultats **et** les compteurs par ville, compétence et tranche de salaire, exactement ce qu'affiche la colonne de gauche d'un site d'e-commerce ou d'emploi.

👉 Distinguer `must` (participe au score) et `filter` (oui/non, mis en cache, plus rapide).

## Étape 6 — Géographie et analytique (3 min)

- Bloc 6 : offres « data » à moins de 30 km de Lyon (Lyon et Villeurbanne, pas Grenoble).
- Bloc 7 : salaire moyen par métier, publications par semaine : le même moteur sert à l'**analytique**.

👉 Facultatif : créer une *Data View* `offres` dans Kibana et ouvrir **Discover** ou **Lens** pour montrer la visualisation sans code.

## Étape 7 — Distribution et quasi temps réel (2 min)

Bloc 8 : l'index est découpé en **3 shards** (`_cat/shards`), unité de distribution sur un cluster. Un document indexé avec `PUT` est trouvable environ 1 s après (*refresh*) : « near real-time ».

## Points de discussion

| Atout | Limite |
|---|---|
| Recherche plein texte, pertinence, langues | Pas de transactions, cohérence à terme |
| Facettes et agrégations très rapides | Gourmand en mémoire (JVM + cache disque) |
| Scalabilité horizontale (shards, répliques) | Changer un mapping impose de réindexer |
| Écosystème Kibana, observabilité (logs) | Rarement la source de vérité : on l'alimente depuis une base |

Architecture typique à dessiner : **base opérationnelle (SQL ou MongoDB) → synchronisation (CDC, Logstash, Kafka) → Elasticsearch pour la recherche.**

Alternatives : **OpenSearch** (fork Apache 2.0 d'AWS), **Solr** (Lucene aussi), Meilisearch, Typesense. Managés : Elastic Cloud, Amazon OpenSearch Service.
