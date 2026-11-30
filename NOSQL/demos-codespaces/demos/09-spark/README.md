# Démo 9 — Apache Spark et Parquet : plateforme big data intégrée

**Chapitre du cours :** 5 · NoSQL et big data (formats Parquet, MapReduce, DAG, PageRank, Spark)
**Durée :** 20 à 25 min
**Cas d'usage :** 5 millions de lignes de ventes à analyser ; comptage de mots ; PageRank d'un petit site web

> **Message clé :** les bases NoSQL opérationnelles servent l'application ; l'**analytique de masse** se fait ailleurs, sur des fichiers en **format colonne** (Parquet) traités par un moteur **distribué en mémoire** (Spark). Spark généralise MapReduce : un **DAG** d'opérations, exécuté en mémoire, avec du SQL, du streaming, du machine learning et des graphes.

## Préparation

Aucun conteneur : Spark tourne directement dans le Codespace (mode `local[*]`, Java 17 et PySpark sont installés automatiquement).

Ouvrir [`demo_spark.py`](demo_spark.py) dans VS Code et cliquer sur **Run Cell** au-dessus de chaque bloc `# %%` (la première exécution propose d'installer/choisir le noyau Python : accepter).
Alternative sans interface : `python3 demos/09-spark/demo_spark.py` (~1 min).

> Choisir un Codespace **4 cœurs** minimum ; arrêter les conteneurs des autres démos (`./demo down`) pour libérer la mémoire.

---

## Déroulé (une cellule = une étape)

| Cellule | Ce qu'on montre | Résultat obtenu lors du test (4 cœurs) |
|---|---|---|
| 1 | Session Spark locale ; port **4040** = interface Spark | |
| 2 | Génération de 5 M de ventes, écriture CSV, Parquet, Parquet partitionné | CSV **457 Mo** vs Parquet **72 Mo** (÷ 6) |
| 3 | Même agrégat sur CSV et sur Parquet | CSV **6,0 s** vs Parquet **0,9 s** (÷ 6) |
| 4 | Plan d'exécution : `ReadSchema` (4 colonnes lues sur 9) et `PushedFilters` | |
| 5 | Partitionnement par mois : `PartitionFilters`, 1 répertoire lu sur 12 | 0,5 s → 0,2 s |
| 6 | Spark SQL : les analystes gardent le SQL | |
| 7 | Comptage de mots en **map / shuffle / reduce** : l'exemple fondateur de Hadoop | |
| 8 | **PageRank** itératif en 10 tours, en mémoire | `accueil` > `produits` > `blog`… |
| 9 | Interface Spark (port 4040) : jobs, stages, DAG, shuffle | |

## Points à faire passer

- **Format ligne (CSV, SequenceFile) vs format colonne (Parquet, ORC)** : une requête analytique ne lit que quelques colonnes ; en colonne, les valeurs similaires sont contiguës et se compressent très bien (dictionnaire, RLE). Les statistiques min/max par bloc permettent de sauter des blocs entiers.
- **Évaluation paresseuse et DAG** : les transformations (`where`, `groupBy`…) ne font que construire un plan ; seule une action (`collect`, `write`, `show`) le déclenche. L'optimiseur Catalyst réordonne et pousse les filtres.
- **Shuffle** : l'étape coûteuse (échange réseau entre nœuds), visible dans l'interface Spark entre deux *stages*.
- **MapReduce vs Spark** : PageRank itère ; MapReduce écrirait et relirait HDFS à chaque itération, Spark garde les données en mémoire (`cache()`).
- **Connexion aux moteurs opérationnels** : connecteurs Spark pour Cassandra, MongoDB, Elasticsearch, Neo4j, JDBC (successeurs de Sqoop, retiré par la fondation Apache en 2021).

## Aller plus loin

Écosystème actuel à citer : formats de tables **Delta Lake / Apache Iceberg** (ACID sur Parquet), plateformes **Databricks**, **Microsoft Fabric**, **Snowflake**, **Google BigQuery** ; DuckDB pour l'analytique Parquet sur un seul poste.
