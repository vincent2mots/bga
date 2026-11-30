# Démo 1 — Redis : clé-valeur en mémoire

**Chapitre du cours :** 3 · Familles NoSQL › Clé-valeur et mémoire
**Durée :** 20 à 25 min
**Cas d'usage :** accélérer un site e-commerce (cache, sessions, compteurs, classement, limitation de débit, messagerie)

> **Message clé :** Redis n'est pas « une base de données qu'on interroge » mais une boîte à outils de **structures de données en mémoire**, accessibles par clé, en temps sub-milliseconde. On ne fait pas de requête ad hoc : on choisit la bonne structure pour le bon usage.

## Préparation

```bash
./demo up redis      # ~10 s
./demo load redis    # sessions, classement, file de commandes...
```

Ouvrir deux terminaux : un avec `./demo shell redis`, l'autre pour les scripts Python.

> ⚠️ `redis-cli` ne connaît pas les commentaires : ne pas copier ce qui suit le `#` dans les blocs ci-dessous.

---

## Étape 1 — Le modèle clé-valeur et le TTL (3 min)

```redis
SET produit:1:nom "Cafetière italienne"
GET produit:1:nom
SET promo:black-friday "-30%" EX 20   # expire dans 20 s
TTL promo:black-friday
KEYS *   # ⚠️ à ne jamais faire en production (bloquant)
SCAN 0 MATCH session:* COUNT 100   # l'alternative non bloquante
```

👉 Faire remarquer : pas de schéma, pas de table, **la clé est le seul chemin d'accès**. La convention de nommage `objet:id:attribut` remplace le schéma.

## Étape 2 — Cache-aside avec TTL (4 min)

```bash
python3 demos/01-redis/cache_aside.py
```

Résultat attendu : ~1 500 ms au premier appel (MISS), < 1 ms ensuite (HIT).

👉 Faire remarquer : un facteur 1 000 à 10 000 ; c'est **le** cas d'usage n°1 de Redis. Questions à poser à la salle : que se passe-t-il si le prix change en base ? (invalidation, TTL court, write-through).

## Étape 3 — Les structures de données (8 min)

**Hash = session utilisateur**
```redis
HGETALL session:u42
HINCRBY session:u42 panier_items 1
TTL session:u42
```

**Compteur atomique**
```redis
INCR compteur:visites
INCRBY compteur:visites 100
```

**Sorted set = classement temps réel** (impossible à faire aussi simplement et vite en SQL à grande échelle)
```redis
ZREVRANGE classement:jeu 0 2 WITHSCORES   # podium
ZINCRBY classement:jeu 500 hugo   # hugo marque 500 points
ZREVRANK classement:jeu hugo   # son nouveau rang (0 = premier)
ZRANGEBYSCORE classement:jeu 1500 +inf   # joueurs au-dessus de 1500
```

**Set = opérations ensemblistes (recommandation simple)**
```redis
SINTER produits:vus:u42 produits:vus:u43   # produits vus par les deux
SDIFF  produits:vus:u43 produits:vus:u42   # à recommander à u42
```

**List = file d'attente de traitements**
```redis
LPOP file:commandes
LLEN file:commandes
```

## Étape 4 — Limitation de débit d'API (2 min)

```bash
python3 demos/01-redis/rate_limit.py
```

👉 Les appels 6 à 8 sont refusés (HTTP 429). `INCR` est atomique (Redis traite les commandes sur un seul thread) : pas de verrou, pas de conflit entre serveurs d'API.

## Étape 5 — Pub/Sub : messagerie temps réel (3 min)

Terminal A :
```bash
docker exec -it redis redis-cli SUBSCRIBE notifications
```
Terminal B :
```bash
docker exec -it redis redis-cli PUBLISH notifications "Commande cmd-1001 expédiée"
```

👉 Mentionner les **Streams** (`XADD`/`XREAD`) pour une messagerie persistante avec groupes de consommateurs, « mini-Kafka ».

## Étape 6 — Performances et mémoire (4 min)

```bash
docker exec redis redis-benchmark -q -n 100000 -t set,get
docker exec redis redis-benchmark -q -n 100000 -t set,get -P 16   # pipelining
```

Résultat attendu : de l'ordre de 100 000 ops/s, plusieurs centaines de milliers avec pipelining, sur un petit Codespace.

**Éviction quand la mémoire est pleine** (dans redis-cli) :
```redis
CONFIG SET maxmemory 10mb
CONFIG SET maxmemory-policy allkeys-lru
```
Dans un terminal bash, écrire 100 000 clés aléatoires de 100 octets :
```bash
docker exec redis redis-benchmark -q -t set -n 100000 -r 100000 -d 100
```
Retour dans redis-cli :
```redis
INFO stats
DBSIZE
CONFIG SET maxmemory 0
```
👉 `evicted_keys` ≈ 35 000 : Redis a supprimé les clés les moins récemment utilisées pour rester sous 10 Mo. Avec la politique `noeviction`, il aurait refusé les écritures (erreur OOM).

**Persistance** :
```redis
CONFIG GET save   # snapshots RDB
CONFIG GET appendonly   # journal AOF
```

👉 Faire remarquer : toutes les données doivent tenir en RAM → coût, dimensionnement. Persistance possible, mais Redis reste d'abord un **complément** à une base principale.

## Bonus — RedisInsight (interface graphique)

`./demo urls redis` → ouvrir RedisInsight, ajouter la base avec **host = `redis`**, **port = `6379`**. Montrer l'arborescence des clés et le profiler.

## Bonus — Redis 8 : JSON et recherche intégrés

```redis
JSON.SET produit:100 $ '{"nom":"Bouilloire","prix":39.9,"tags":["cuisine","inox"]}'
JSON.GET produit:100 $.prix
FT.CREATE idx:produits ON JSON PREFIX 1 produit: SCHEMA $.nom AS nom TEXT $.prix AS prix NUMERIC
FT.SEARCH idx:produits "@prix:[0 50]"
```

👉 Ouvre le débat : Redis glisse vers le document et la recherche. Évoquer aussi les changements de licence (2024 puis retour à l'open source AGPL avec Redis 8) et le fork **Valkey** (Linux Foundation, AWS, Google).

## Points de discussion

| Atout | Limite |
|---|---|
| Latence < 1 ms, ~100k+ ops/s par cœur | Données limitées à la RAM |
| Structures riches et atomiques | Pas de requêtes ad hoc ni de jointures |
| Simple à déployer (réplication, Sentinel, Cluster) | Persistance « best effort » selon configuration |

Équivalents managés : Amazon ElastiCache / MemoryDB, Azure Managed Redis, Google Memorystore.
