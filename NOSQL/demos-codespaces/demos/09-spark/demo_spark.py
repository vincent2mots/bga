# %% [markdown]
# # Démo 9 — Apache Spark et Parquet
# Exécuter cellule par cellule dans VS Code (« Run Cell » au-dessus de chaque `# %%`),
# ou d'un bloc : `python3 demos/09-spark/demo_spark.py`

# %% 1. Démarrer Spark (mode local : tous les cœurs de la machine jouent le rôle des exécuteurs)
import os
import shutil
import time

from pyspark.sql import SparkSession, functions as F

spark = (SparkSession.builder.appName("formation-nosql")
         .master("local[*]")
         .config("spark.sql.shuffle.partitions", "8")
         .config("spark.ui.showConsoleProgress", "false")
         .getOrCreate())
spark.sparkContext.setLogLevel("WARN")
print("Spark", spark.version, "- interface web sur le port 4040")

BASE = "/tmp/spark-demo"
N = 5_000_000


def taille_mo(chemin: str) -> float:
    return sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(chemin) for f in fs) / 1e6


def chrono(libelle: str, action):
    t0 = time.perf_counter()
    resultat = action()
    print(f"{libelle:<45} {time.perf_counter() - t0:6.2f} s")
    return resultat


# %% 2. Générer 5 millions de ventes (traitement distribué, rien n'est calculé avant l'écriture : évaluation paresseuse)
shutil.rmtree(BASE, ignore_errors=True)
categories = F.array(*[F.lit(c) for c in ["livre", "smartphone", "vetement", "electromenager", "jouet"]])
ventes = (spark.range(N)
          .withColumn("date", F.date_add(F.lit("2025-01-01"), (F.rand(1) * 365).cast("int")))
          .withColumn("mois", F.month("date"))
          .withColumn("magasin", F.concat(F.lit("MAG-"), (F.rand(2) * 200).cast("int")))
          .withColumn("categorie", categories[(F.rand(3) * 5).cast("int")])
          .withColumn("quantite", (F.rand(4) * 5 + 1).cast("int"))
          .withColumn("prix_unitaire", F.round(F.rand(5) * 200 + 5, 2))
          .withColumn("client_id", (F.rand(6) * 100_000).cast("int"))
          .withColumn("commentaire", F.concat(F.lit("Commande traitée par l'agence "), F.col("magasin")))
          .withColumnRenamed("id", "vente_id"))

chrono("Écriture CSV", lambda: ventes.write.option("header", True).csv(f"{BASE}/csv"))
chrono("Écriture Parquet (colonnes + compression)", lambda: ventes.write.parquet(f"{BASE}/parquet"))
chrono("Écriture Parquet partitionné par mois", lambda: ventes.write.partitionBy("mois").parquet(f"{BASE}/parquet_mois"))

print(f"\nTaille CSV     : {taille_mo(BASE + '/csv'):7.1f} Mo")
print(f"Taille Parquet : {taille_mo(BASE + '/parquet'):7.1f} Mo")

# %% 3. Même requête analytique sur CSV et sur Parquet
csv = spark.read.option("header", True).schema(ventes.schema).csv(f"{BASE}/csv")
parquet = spark.read.parquet(f"{BASE}/parquet")


def ca_livres_par_magasin(df):
    return (df.where(F.col("categorie") == "livre")
              .groupBy("magasin")
              .agg(F.round(F.sum(F.col("quantite") * F.col("prix_unitaire")), 2).alias("ca"))
              .orderBy(F.desc("ca")))


chrono("Requête sur CSV (lit toutes les colonnes)", lambda: ca_livres_par_magasin(csv).collect())
chrono("Requête sur Parquet (lit 4 colonnes / 9)", lambda: ca_livres_par_magasin(parquet).collect())
ca_livres_par_magasin(parquet).show(5)

# %% 4. Pourquoi Parquet est plus rapide : le plan d'exécution
ca_livres_par_magasin(parquet).explain()
# Repérer dans la ligne « FileScan parquet » :
#   ReadSchema    -> seules les colonnes utiles sont lues (stockage en colonnes)
#   PushedFilters -> le filtre est poussé au lecteur, qui saute des blocs grâce aux statistiques min/max

# %% 5. Élagage de partitions : ne lire que le mois de novembre
par_mois = spark.read.parquet(f"{BASE}/parquet_mois")
chrono("Novembre, sans partitionnement", lambda: parquet.where("mois = 11").agg(F.sum("quantite")).collect())
chrono("Novembre, avec partitionnement", lambda: par_mois.where("mois = 11").agg(F.sum("quantite")).collect())
par_mois.where("mois = 11").agg(F.sum("quantite")).explain()   # PartitionFilters : 1 répertoire sur 12

# %% 6. Spark SQL : les analystes gardent le SQL
parquet.createOrReplaceTempView("ventes")
spark.sql("""
    SELECT categorie, mois, CAST(round(sum(quantite * prix_unitaire)) AS BIGINT) AS ca, count(DISTINCT client_id) AS clients
    FROM ventes
    WHERE mois BETWEEN 10 AND 12
    GROUP BY categorie, mois
    ORDER BY categorie, mois
""").show(15)

# %% 7. MapReduce « à la main » : le comptage de mots, exemple historique de Hadoop
textes = spark.sparkContext.parallelize([
    "le nosql complète le relationnel",
    "redis est une base clé valeur en mémoire",
    "cassandra est une base orientée colonnes distribuée",
    "mongodb est une base orientée documents",
    "neo4j est une base orientée graphes",
], numSlices=3)
comptage = (textes.flatMap(lambda ligne: ligne.split())        # MAP : une ligne -> des mots
                  .map(lambda mot: (mot, 1))                   # MAP : mot -> (mot, 1)
                  .reduceByKey(lambda a, b: a + b))            # SHUFFLE + REDUCE : somme par mot
print(sorted(comptage.collect(), key=lambda kv: -kv[1])[:6])

# %% 8. PageRank itératif : 10 itérations en mémoire (là où MapReduce relirait le disque à chaque tour)
liens = spark.sparkContext.parallelize([
    ("accueil", ["produits", "blog", "contact"]), ("produits", ["accueil", "panier"]),
    ("blog", ["accueil", "produits", "article-nosql"]), ("article-nosql", ["produits"]),
    ("panier", ["paiement"]), ("paiement", ["accueil"]), ("contact", ["accueil"]),
]).cache()
rangs = liens.mapValues(lambda _: 1.0)
for _ in range(10):
    contributions = liens.join(rangs).flatMap(
        lambda p: [(cible, p[1][1] / len(p[1][0])) for cible in p[1][0]])
    rangs = contributions.reduceByKey(lambda a, b: a + b).mapValues(lambda r: 0.15 + 0.85 * r)
for page, rang in sorted(rangs.collect(), key=lambda kv: -kv[1]):
    print(f"{page:<15} {rang:.3f}")

# %% 9. Pour finir : ouvrir l'interface Spark (port 4040) pour montrer jobs, étapes (stages) et DAG, puis arrêter
# spark.stop()
