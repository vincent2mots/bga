# Démos — Bases de données NoSQL, enjeux et solutions

Neuf démonstrations prêtes à l'emploi, **une par technologie**, pour illustrer l'intérêt de chaque famille NoSQL. Tout tourne dans **GitHub Codespaces** : rien à installer sur le poste du formateur, un navigateur suffit.

| # | Techno | Famille | Ce que la démo prouve | Durée | Chapitre |
|---|---|---|---|---|---|
| 1 | [Redis](demos/01-redis) | Clé-valeur, mémoire | Cache ×1 000, structures atomiques (classement, compteurs, limiteur de débit), pub/sub | 20-25 min | 3 |
| 2 | [MongoDB](demos/02-mongodb) | Documents | Schéma souple, agrégat imbriqué, index, pipeline d'agrégation, bascule du replica set | 25-30 min | 2 · 3 |
| 3 | [Cassandra](demos/03-cassandra) | Colonnes distribuées | Anneau sans maître, modélisation par requête, **cohérence réglable** et panne de nœud | 30 min | 2 · 3 |
| 4 | [Neo4j](demos/04-neo4j) | Graphes | Anneaux de fraude, chemins variables, recommandation, **PageRank** | 25 min | 3 · 5 |
| 5 | [Elasticsearch](demos/05-elasticsearch) | Recherche JSON | Analyse du français, pertinence, fautes de frappe, facettes, géo | 25 min | 3 |
| 6 | [Prometheus](demos/06-prometheus) | Séries temporelles | Métriques, PromQL (taux, centiles), Grafana, **alerte en direct** | 20-25 min | 3 · 4 |
| 7 | [CockroachDB](demos/07-cockroachdb) | NewSQL | SQL + ACID distribué, ranges Raft, **choix CP** face à Cassandra | 20 min | 2 |
| 8 | [PostgreSQL](demos/08-postgresql) | Relationnel multi-modèle | JSONB indexé, SQL/JSON, vecteurs (pgvector) : faut-il vraiment un NoSQL ? | 15-20 min | 4 |
| 9 | [Spark + Parquet](demos/09-spark) | Big data | Parquet ÷6 en taille et en temps, DAG, MapReduce, PageRank | 20-25 min | 5 |

Chaque dossier contient un `README.md` avec : le **message clé**, la préparation, le déroulé pas à pas (commandes à copier), ce qu'il faut faire remarquer, et un tableau atouts / limites pour lancer la discussion.

---

## 1. Mise en place (une seule fois)

Ce dossier fait partie du dépôt `bga` ; la configuration Codespaces est dans `.devcontainer/nosql-demos/devcontainer.json` à la racine du dépôt.

Si vous lancez `docker compose` à la main, ajoutez `--env-file versions.env` (le script `./demo` le fait pour vous).

1. Sur la page GitHub du dépôt : **Code › Codespaces › ⋯ › New with options**.
   - *Dev container configuration* : **Démos NoSQL - enjeux et solutions**
   - *Machine type* : **4 cores / 16 GB** (8 cores si disponible, plus confortable pour Cassandra et Elasticsearch)
2. Attendre ~3 min la construction : Docker, Java 17, Python et les dépendances s'installent seuls. VS Code s'ouvre dans le navigateur, le terminal directement dans `NOSQL/demos-codespaces`.
3. Dans le terminal :
   ```bash
   ./demo help
   ```

**Coût** : un compte GitHub personnel gratuit inclut 120 h-cœur par mois, soit ~30 h sur une machine 4 cœurs, de quoi couvrir les 2 jours. Penser à **arrêter le Codespace** le soir (menu Codespaces › *Stop current codespace*) ; il s'arrête aussi seul après 30 min d'inactivité. Les images Docker restent en cache d'un démarrage à l'autre.

## 2. La veille de la formation (30 min)

Lancer chaque techno une fois pour télécharger les images (~6 Go au total) et vérifier que tout répond :

```bash
for t in redis mongo neo4j elastic prometheus cockroach postgres cassandra; do ./demo up $t; done
./demo down
```
Puis exécuter une fois `demos/09-spark/demo_spark.py`.

## 3. Pendant la formation

```bash
./demo up <techno>     # démarre la techno ET arrête les autres (libère la mémoire)
./demo load <techno>   # charge le jeu de données
./demo shell <techno>  # client en ligne de commande (redis-cli, mongosh, cqlsh, cypher-shell, psql...)
./demo urls            # liens vers les interfaces web (Kibana, Grafana, Neo4j Browser...)
./demo add <techno>    # démarre une 2e techno sans arrêter la première
./demo reset           # tout supprimer et repartir de zéro
```

Astuces :
- **Cassandra met 3 à 4 min à démarrer** : la lancer pendant la pause ou la partie théorique.
- Les interfaces web s'ouvrent dans un nouvel onglet via l'onglet **Ports** de VS Code ou `./demo urls`.
- Augmenter la taille de police du terminal (Ctrl + `+`) pour la salle.
- Les commandes à taper sont dans les README : les garder ouverts en aperçu Markdown (Ctrl+Shift+V) dans un second onglet.

## 4. Proposition de planning sur les 2 jours

| Moment | Chapitre du programme | Démos |
|---|---|---|
| J1 matin | 1. Introduction · 2. Relationnel et NoSQL | **8 PostgreSQL** (étape 1-2, point de départ relationnel) · **7 CockroachDB** (NewSQL, ACID, CP) |
| J1 après-midi | 3. Familles : clé-valeur, documents | **1 Redis** · **2 MongoDB** (dont réplication et cohérence) |
| J2 matin | 3. Familles : colonnes, graphes, recherche, séries temporelles | **3 Cassandra** (CAP en direct, comparer avec la démo 7) · **4 Neo4j** · **5 Elasticsearch** · **6 Prometheus** |
| J2 après-midi | 4. Choisir et mettre en place · 5. NoSQL et big data | **8 PostgreSQL** (étapes 3-5, cohabitation) · **9 Spark + Parquet** |

**Fil conducteur conseillé** : terminer chaque démo par le tableau atouts / limites, et le reporter dans une grille commune au tableau blanc (modèle, cohérence, scalabilité, requêtes, cas d'usage). Elle sert de support à la réflexion collective du chapitre 4 « quel moteur retenir selon le contexte ».

Deux moments forts à ne pas manquer :
- **Démo 3 étape 4 + démo 7 étape 4** : on arrête des nœuds en direct ; Cassandra continue de répondre (AP, cohérence réglable), CockroachDB refuse sans majorité (CP). Le théorème CAP devient concret.
- **Démo 6 étape 4** : l'incident simulé fait passer une alerte en *firing* devant la salle.

## 5. En cas de problème

| Symptôme | Solution |
|---|---|
| `./demo up` reste bloqué sur « Attente de… » | `docker compose logs <conteneur>` ; souvent un manque de mémoire : `./demo down` puis relancer |
| Cassandra : un nœud ne rejoint pas l'anneau | attendre 1 min de plus, sinon `./demo reset` puis `./demo up cassandra` |
| Neo4j Browser ne se connecte pas | passer le port 7687 en *Public* (onglet Ports), sinon utiliser `./demo shell neo4j` |
| Kibana affiche « server is not ready yet » | attendre 30 s et recharger |
| Plus de place disque | `docker system prune -a` (supprime les images inutilisées) |
| Le Codespace est trop lent | recréer le Codespace en 8 cœurs, ne lancer qu'une techno à la fois |

## Arborescence

```
../../.devcontainer/nosql-demos/  environnement Codespaces (Docker-in-Docker, Python, Java 17)
docker-compose.yml                tous les moteurs, un profil Docker Compose par techno
versions.env                      versions des images et mots de passe de démo
demo                              script de pilotage
demos/NN-techno/                  README + scripts et données de chaque démo
```

Mots de passe (démo uniquement) : Neo4j `neo4j` / `formation123` · PostgreSQL `formation` / `formation`. Sécurité désactivée sur Elasticsearch et CockroachDB (`--insecure`) : **environnement de formation uniquement**.
