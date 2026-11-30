# Démo 8 — PostgreSQL : cohabitation relationnel / NoSQL

**Chapitre du cours :** 4 · Choisir et mettre en place › Cohabitation avec les bases relationnelles, PostgreSQL et ses extensions
**Durée :** 15 à 20 min
**Cas d'usage :** le même catalogue hétérogène que la démo MongoDB, mais dans PostgreSQL ; puis une recherche par similarité vectorielle

> **Message clé :** avant d'ajouter un nouveau moteur, se demander si la base relationnelle existante ne suffit pas. PostgreSQL gère des **documents JSONB indexables**, des **vecteurs** (pgvector), des séries temporelles (TimescaleDB), des graphes (Apache AGE), du géographique (PostGIS)… **avec les transactions et les jointures SQL**. Le NoSQL dédié reste pertinent quand le volume, la distribution ou un modèle très spécifique l'exigent.

## Préparation

```bash
./demo up postgres
./demo load postgres     # 200 000 produits (~10 s)
./demo shell postgres
```
Dans psql, activer le chronomètre : `\timing on`

---

## Étape 1 — Un modèle hybride (3 min)

```sql
\d produits
SELECT id, nom, prix, attributs FROM produits WHERE categorie = 'smartphone' LIMIT 3;
SELECT id, nom, prix, attributs FROM produits WHERE categorie = 'livre' LIMIT 3;
```
👉 Colonnes typées et contraintes pour le **commun**, JSONB pour le **variable**. Un seul moteur, un seul backup, une seule supervision.

## Étape 2 — Interroger du JSON en SQL (4 min)

```sql
-- Extraction de champs : -> renvoie du JSON, ->> du texte
SELECT nom, attributs->>'os' AS os, (attributs->'ecran'->>'pouces')::numeric AS ecran
  FROM produits WHERE categorie = 'smartphone' LIMIT 5;

-- Contenance (@>) : smartphones Android 512 Go
SELECT count(*) FROM produits
 WHERE attributs @> '{"os": "Android", "stockage_go": 512}';

-- Existence d'une clé et recherche dans un tableau
SELECT count(*) FROM produits WHERE attributs ? 'garantie_ans';
SELECT count(*) FROM produits WHERE attributs->'tailles' ? 'XL';

-- SQL/JSON path (norme SQL:2016)
SELECT nom, jsonb_path_query(attributs, '$.ecran.pouces') FROM produits
 WHERE jsonb_path_exists(attributs, '$.ecran ? (@.pouces > 6.5)') LIMIT 3;

-- Agrégat SQL classique sur un attribut JSON
SELECT attributs->>'classe_energie' AS classe, count(*), round(avg(prix), 2) AS prix_moyen
  FROM produits WHERE categorie = 'electromenager' GROUP BY 1 ORDER BY 1;
```

## Étape 3 — Indexer le JSON (4 min) ⭐

```sql
EXPLAIN ANALYZE SELECT nom, prix FROM produits WHERE attributs @> '{"edition": "collector"}';
```
Noter **Seq Scan** (les 200 000 lignes lues pour 200 résultats) et le temps d'exécution.

```sql
CREATE INDEX idx_attributs ON produits USING GIN (attributs jsonb_path_ops);
EXPLAIN ANALYZE SELECT nom, prix FROM produits WHERE attributs @> '{"edition": "collector"}';
```
👉 **Bitmap Index Scan** sur l'index GIN : temps divisé par 10 à 50.

## Étape 4 — Modifier et produire du JSON (3 min)

```sql
-- Mise à jour d'un champ imbriqué, dans une transaction ACID
BEGIN;
UPDATE produits SET attributs = jsonb_set(attributs, '{ecran,type}', '"AMOLED"') WHERE id = 1;
SELECT attributs FROM produits WHERE id = 1;
ROLLBACK;

-- Produire directement le document JSON attendu par une API
SELECT jsonb_build_object('categorie', categorie, 'nb', count(*),
         'top3', jsonb_path_query_array(jsonb_agg(jsonb_build_object('nom', nom, 'prix', prix) ORDER BY prix DESC), '$[0 to 2]'))
  FROM produits GROUP BY categorie;
```

## Étape 5 — Recherche vectorielle avec pgvector (3 min)

```sql
SELECT titre, embedding FROM articles;

-- « Je cherche un contenu sport + alimentation » : vecteur requête [0.7, 0.7, 0]
SELECT titre, round((embedding <=> '[0.7, 0.7, 0]')::numeric, 3) AS distance_cosinus
  FROM articles ORDER BY embedding <=> '[0.7, 0.7, 0]' LIMIT 3;
```
👉 Ici 3 dimensions pour l'explication ; en réalité 384 à 3 072 dimensions calculées par un modèle d'IA (embeddings), avec des index HNSW (`CREATE INDEX … USING hnsw (embedding vector_cosine_ops)`). C'est la base des assistants « RAG » : même enjeu que la recherche Elasticsearch, dans la base existante.

## Points de discussion

**Quand rester sur PostgreSQL** : volume tenant sur une machine (même gros), besoin de transactions et de jointures, équipe déjà compétente, JSON comme complément.

**Quand passer à un moteur NoSQL dédié** : écritures massives distribuées (Cassandra), latence sub-milliseconde en mémoire (Redis), graphes profonds (Neo4j), recherche plein texte avancée (Elasticsearch), schéma 100 % document et sharding natif (MongoDB).

Extensions à citer : **PostGIS**, **TimescaleDB**, **Apache AGE** (graphe/Cypher), **Citus** (distribution horizontale), **pg_search / ParadeDB** (recherche BM25).
