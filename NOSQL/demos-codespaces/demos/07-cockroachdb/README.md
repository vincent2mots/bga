# Démo 7 — CockroachDB : le NewSQL

**Chapitre du cours :** 2 · Relationnel et NoSQL › NewSQL avec l'étude de CockroachDB
**Durée :** 20 min
**Cas d'usage :** une application de VTC (jeu de données `movr` fourni par CockroachDB) + des virements bancaires

> **Message clé :** le NewSQL réconcilie les deux mondes : **SQL standard, transactions ACID sérialisables**, et **scalabilité horizontale** façon NoSQL (données découpées en *ranges* répliquées par consensus **Raft**). Le prix : de la latence liée au consensus, et le choix **CP** du théorème CAP, à opposer à Cassandra (démo 3).

## Préparation

```bash
./demo up cockroach      # 3 nœuds, ~20 s
./demo load cockroach    # crée la base movr (utilisateurs, véhicules, courses)
./demo urls cockroach    # console d'administration (port 8080)
```

Optionnel, pour avoir de l'activité dans la console : dans un terminal dédié
```bash
docker exec roach1 cockroach workload run movr --duration=15m 'postgresql://root@roach1:26257?sslmode=disable'
```

Puis : `./demo shell cockroach`

> Licence : un cluster sans clé de licence peut afficher un avertissement et est bridé au bout de 7 jours. Faire `./demo reset` avant chaque session de formation pour repartir d'un cluster neuf.

---

## Étape 1 — « C'est du SQL » (4 min)

```sql
SHOW DATABASES;
USE movr;
SHOW TABLES;
SELECT city, count(*) AS courses, round(sum(revenue), 2) AS ca
  FROM rides GROUP BY city ORDER BY ca DESC;
SELECT u.name, count(*) AS nb
  FROM rides r JOIN users u ON u.id = r.rider_id AND u.city = r.city
 GROUP BY u.name ORDER BY nb DESC LIMIT 5;
```
👉 Jointures, agrégats, contraintes, index secondaires : le **protocole PostgreSQL** (pilotes et outils compatibles).

## Étape 2 — Sous le capot : ranges distribués (4 min)

```sql
SHOW RANGES FROM TABLE rides WITH DETAILS;
SHOW ZONE CONFIGURATION FROM RANGE default;
```
👉 La table est découpée en *ranges* (512 Mo max), chacune répliquée sur 3 nœuds (`num_replicas = 3`) avec un *leaseholder* qui sert les lectures. Montrer la console : **Overview** (3 nœuds vivants), **Databases**, **Metrics › SQL**.

## Étape 3 — Transactions ACID distribuées (4 min)

```sql
CREATE TABLE comptes (id INT PRIMARY KEY, titulaire STRING, solde DECIMAL CHECK (solde >= 0));
INSERT INTO comptes VALUES (1, 'Alice', 1000), (2, 'Bruno', 500);
SHOW TRANSACTION ISOLATION LEVEL;      -- serializable par défaut

BEGIN;
UPDATE comptes SET solde = solde - 300 WHERE id = 1;
UPDATE comptes SET solde = solde + 300 WHERE id = 2;
COMMIT;

BEGIN;
UPDATE comptes SET solde = solde - 5000 WHERE id = 1;   -- viole la contrainte CHECK
ROLLBACK;
SELECT *, (SELECT sum(solde) FROM comptes) AS total FROM comptes;   -- total toujours 1500
```
👉 Les deux comptes peuvent être sur des nœuds différents : la transaction reste atomique (protocole de commit distribué), ce que la plupart des bases NoSQL ne garantissent pas.

## Étape 4 — Tolérance aux pannes… et choix CP (8 min) ⭐

**Perte d'un nœud** — dans un terminal bash :
```bash
docker stop roach3
```
Dans le shell SQL (connecté à roach1) :
```sql
SELECT count(*) FROM movr.rides;
INSERT INTO comptes VALUES (3, 'Chloé', 200);
```
✅ Tout fonctionne : 2 répliques sur 3 = majorité Raft. La console affiche le nœud *suspect* puis *dead* et les ranges sous-répliquées ; au bout de 5 min, CockroachDB re-réplique ailleurs (impossible ici : il n'y a que 2 nœuds restants).

**Perte de la majorité** :
```bash
docker stop roach2
```
```sql
SET statement_timeout = '5s';
SELECT * FROM comptes;
```
❌ La requête **bloque** puis échoue : sans majorité, CockroachDB **refuse de répondre** plutôt que de risquer une réponse incohérente.

👉 Comparer avec Cassandra en `CONSISTENCY ONE`, qui répondait avec un seul nœud : **Cassandra choisit la disponibilité (AP), CockroachDB choisit la cohérence (CP).**

Remise en état :
```bash
docker start roach2 roach3
```

## Points de discussion

| Atout | Limite |
|---|---|
| SQL, ACID sérialisable, compatibilité PostgreSQL | Latence d'écriture plus élevée (consensus) |
| Scalabilité horizontale et auto-réparation | Indisponible si la majorité des répliques est perdue |
| Géo-partitionnement (données au plus près des utilisateurs, RGPD) | Licence : depuis fin 2024, plus de version open source (licence entreprise, gratuite sous conditions) |

Autres NewSQL : **YugabyteDB** (open source, compatible PostgreSQL), **TiDB** (compatible MySQL), Google **Spanner** (l'inspiration originale), Amazon Aurora DSQL.
