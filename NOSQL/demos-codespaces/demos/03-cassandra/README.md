# Démo 3 — Cassandra : colonnes distribuées, cohérence réglable

**Chapitre du cours :** 3 · Familles NoSQL › Colonnes distribuées — et chapitre 2 (CAP, cohérence) + architecture shared-nothing
**Durée :** 30 min
**Cas d'usage :** télémétrie de 100 capteurs IoT répartis sur 3 sites (écriture massive, lecture par capteur et par jour)

> **Message clé :** Cassandra est conçue pour **écrire énormément, partout, sans point unique de défaillance**. Le prix à payer : on modélise **à partir des requêtes** (une table par requête, dénormalisation assumée) et on choisit **à chaque requête** son niveau de cohérence.

## Préparation

> ⏱️ Le cluster de 3 nœuds met **3 à 4 minutes** à démarrer (les nœuds rejoignent l'anneau l'un après l'autre). Le lancer pendant la pause ou pendant la théorie.

```bash
./demo up cassandra
./demo load cassandra   # 86 400 mesures + alertes (~30 s), sur les 3 derniers jours (UTC)
./demo shell cassandra
```

Les requêtes utilisent `toDate(now())` : recharger les données **le jour même** de la démo (le chargement efface et recrée le keyspace).

---

## Étape 1 — L'anneau : architecture shared-nothing (4 min)

Dans un terminal bash :
```bash
docker exec cassandra1 nodetool status
```
👉 3 nœuds `UN` (Up/Normal), aucun maître. Chaque nœud possède des plages de jetons (*tokens*) ; la colonne `Owns` montre la répartition. Avec un facteur de réplication de 3 sur 3 nœuds, chacun possède 100 % des données.

```bash
docker exec cassandra1 nodetool describering iot | head -20     # plages de jetons
```

## Étape 2 — Modéliser par la requête (8 min)

```sql
DESCRIBE KEYSPACE iot;
USE iot;

-- La requête pour laquelle la table a été conçue : rapide, une seule partition lue
SELECT ts, temperature, humidite FROM mesures_par_capteur
 WHERE capteur_id = 'C042' AND jour = toDate(now()) LIMIT 10;

-- Tranche horaire : rapide aussi (clustering = tri physique)
SELECT ts, temperature FROM mesures_par_capteur
 WHERE capteur_id = 'C042' AND jour = toDate(now())
   AND ts >= toTimestamp(toDate(now())) + 14h AND ts < toTimestamp(toDate(now())) + 16h;
```

Si la dernière requête est refusée par votre version de cqlsh, remplacer par des dates en dur (`'2026-12-01 14:00:00+0000'`).

Maintenant une requête « naturelle » en SQL :
```sql
SELECT * FROM mesures_par_capteur WHERE temperature > 30;
```
👉 **Refusée** : `Cannot execute this query as it might involve data filtering… use ALLOW FILTERING`. Cassandra refuse les requêtes qui obligent à parcourir tout le cluster. Pas de jointure, pas de `GROUP BY` libre.

La solution Cassandra : une **autre table** pensée pour cette requête, alimentée en même temps (dénormalisation) :
```sql
SELECT * FROM alertes_par_site WHERE site = 'Rennes' AND jour = toDate(now());
```

## Étape 3 — Où sont mes données ? (3 min)

```bash
docker exec cassandra1 nodetool getendpoints iot mesures_par_capteur 'C042:2026-12-01'
```
(Remplacer la date par celle du jour.) 👉 Le hash de la clé de partition donne les nœuds qui détiennent les répliques.

```sql
TRACING ON;
SELECT * FROM mesures_par_capteur WHERE capteur_id = 'C042' AND jour = toDate(now()) LIMIT 1;
TRACING OFF;
```
👉 Lire la trace : coordinateur, envoi de la requête aux répliques, lecture des memtables/SSTables.

## Étape 4 — Cohérence réglable et théorème CAP (10 min) ⭐

```sql
CONSISTENCY;             -- ONE par défaut dans cqlsh
CONSISTENCY QUORUM;      -- 2 répliques sur 3 doivent répondre
SELECT count(*) FROM mesures_par_capteur WHERE capteur_id = 'C001' AND jour = toDate(now());
```

**Panne d'un nœud** — dans un terminal bash :
```bash
docker stop cassandra3
docker exec cassandra1 nodetool status      # cassandra3 passe en DN (Down)
```

Dans cqlsh :
```sql
CONSISTENCY QUORUM;
INSERT INTO mesures_par_capteur (capteur_id, jour, ts, site, temperature, humidite)
 VALUES ('C001', toDate(now()), toTimestamp(now()), 'Lyon', 21.5, 50);    -- ✅ OK (2/3)

CONSISTENCY ALL;
SELECT * FROM mesures_par_capteur WHERE capteur_id = 'C001' AND jour = toDate(now()) LIMIT 1;
-- ❌ NoHostAvailable / Unavailable : 3 répliques exigées, 2 disponibles

CONSISTENCY ONE;
SELECT * FROM mesures_par_capteur WHERE capteur_id = 'C001' AND jour = toDate(now()) LIMIT 1;  -- ✅
```

👉 À faire formuler par la salle : **QUORUM en écriture + QUORUM en lecture** (2 + 2 > 3) ⇒ lecture toujours à jour, et tolérance à la perte d'un nœud. **ONE/ONE** ⇒ disponibilité maximale, cohérence à terme (BASE). C'est le curseur C ↔ A du théorème CAP, **réglé requête par requête**.

Redémarrer le nœud :
```bash
docker start cassandra3
```
👉 Les écritures manquées lui sont rejouées par les autres nœuds (*hinted handoff*), puis la réparation (`nodetool repair`, arbres de Merkle) garantit la convergence.

## Étape 5 — Particularités utiles (5 min)

**TTL natif** (purge automatique des données IoT anciennes) :
```sql
CONSISTENCY ONE;
INSERT INTO mesures_par_capteur (capteur_id, jour, ts, site, temperature, humidite)
 VALUES ('C999', toDate(now()), toTimestamp(now()), 'Test', 20, 50) USING TTL 30;
SELECT TTL(temperature) FROM mesures_par_capteur WHERE capteur_id = 'C999' AND jour = toDate(now());
```

**Upsert et « dernier qui écrit gagne »** : un `INSERT` sur une clé existante écrase sans erreur.
```sql
SELECT temperature, WRITETIME(temperature) FROM mesures_par_capteur
 WHERE capteur_id = 'C999' AND jour = toDate(now());
```

**Transactions légères** (Paxos, coûteuses) : `INSERT … IF NOT EXISTS`.

**Bonus — débit d'écriture** (dans bash, ~1 min) :
```bash
docker exec cassandra1 /opt/cassandra/tools/bin/cassandra-stress write n=200000 -rate threads=50 -node cassandra1
```

## Points de discussion

| Atout | Limite |
|---|---|
| Écritures massives, linéairement scalable | Modélisation contrainte : une table par requête |
| Aucun maître, multi-datacenter natif | Pas de jointures, agrégations très limitées |
| Cohérence réglable par requête | Exploitation exigeante (repair, compaction, tombstones) |

Alternatives au cours : **ScyllaDB** (réécriture C++ compatible, plus performante), **HBase** (écosystème Hadoop, cohérence forte). Managés : Amazon Keyspaces, Azure Managed Instance for Apache Cassandra, DataStax Astra DB.
