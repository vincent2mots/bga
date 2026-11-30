# Démo 6 — Prometheus : base de séries temporelles

**Chapitre du cours :** 3 · Familles NoSQL › Séries temporelles — et chapitre 4 (outils de supervision)
**Durée :** 20 à 25 min
**Cas d'usage :** superviser une boutique en ligne (trafic, erreurs, latence, chiffre d'affaires) et déclencher une alerte

> **Message clé :** une base de séries temporelles est optimisée pour **un seul motif** : des valeurs numériques horodatées, écrites en continu, lues par fenêtres de temps et agrégées. Prometheus y ajoute un modèle **pull**, des **étiquettes** (labels) comme dimensions, et un langage, PromQL, pensé pour les taux et les centiles.

## Préparation

```bash
./demo up prometheus      # construit l'appli « boutique » (~30 s la première fois)
./demo urls prometheus
```

L'appli génère seule ~20 requêtes/s. Laisser tourner **2 à 3 minutes** avant la démo pour avoir de l'historique.

---

## Étape 1 — Ce qu'expose une application instrumentée (3 min)

Ouvrir l'URL de l'appli + `/metrics` (port 8000) :
```
http_requests_total{code="200",route="/api/produits"} 1234.0
http_request_duration_seconds_bucket{le="0.1",route="/api/produits"} 1100.0
boutique_paniers_actifs 12.0
```
👉 Un format texte simple : **nom + étiquettes + valeur**. Chaque combinaison d'étiquettes = **une série**. Trois types principaux : *counter* (ne fait que croître), *gauge* (monte et descend), *histogram* (répartition en seaux).

Dans Prometheus › **Status › Targets** : les 3 cibles sont `UP`. C'est Prometheus qui vient chercher les métriques (pull) toutes les 5 s.

## Étape 2 — PromQL (8 min)

Dans l'onglet **Graph** de Prometheus, exécuter une par une :

```promql
http_requests_total
```
Brut : un compteur cumulatif, peu lisible.

```promql
rate(http_requests_total[1m])
```
👉 Requêtes par seconde, lissées sur 1 min. `rate()` gère les remises à zéro des compteurs.

```promql
sum by (route) (rate(http_requests_total[1m]))
```
👉 Agrégation par dimension, l'équivalent d'un `GROUP BY`.

```promql
sum(rate(http_requests_total{code=~"5.."}[1m])) / sum(rate(http_requests_total[1m]))
```
👉 Taux d'erreur, ~1 % en temps normal.

```promql
histogram_quantile(0.95, sum by (le, route) (rate(http_request_duration_seconds_bucket[1m])))
```
👉 95e centile de latence par route : **la** métrique d'un SLO.

```promql
sum(increase(boutique_ventes_euros_total[5m]))
```
👉 Chiffre d'affaires des 5 dernières minutes : une métrique **métier**, pas seulement technique.

```promql
predict_linear(node_filesystem_avail_bytes{mountpoint="/"}[10m], 3600 * 24)
```
👉 Espace disque prévu dans 24 h (régression linéaire intégrée).

## Étape 3 — Tableau de bord Grafana (3 min)

Ouvrir Grafana (port 3000, sans authentification) › **Dashboards › Formation NoSQL › Boutique - supervision**.
👉 Grafana ne stocke rien : il interroge Prometheus en PromQL à chaque rafraîchissement.

## Étape 4 — Incident en direct et alerte (6 min) ⭐

Dans un terminal :
```bash
curl "localhost:8000/chaos?erreurs=0.3"
curl "localhost:8000/chaos?latence=0.8"
```
- Sur Grafana : le taux d'erreur et le p95 du paiement s'envolent en quelques secondes.
- Dans Prometheus › **Alerts** : `TauxErreurEleve` et `PaiementLent` passent de *inactive* à **pending**, puis **firing** au bout de 30 s (règles dans [`alertes.yml`](alertes.yml)).

Simuler une panne totale :
```bash
docker stop boutique      # alerte CibleInjoignable (up == 0) après 15 s
docker start boutique
curl "localhost:8000/chaos?reset=1"
```
👉 En production, Prometheus transmet les alertes à **Alertmanager** (regroupement, routage vers e-mail, Slack, PagerDuty).

## Étape 5 — Sous le capot : le stockage (3 min)

Dans Prometheus › **Status › TSDB Status** et en PromQL :
```promql
prometheus_tsdb_head_series
count by (__name__) ({job="boutique"})
```
👉 Points à faire passer :
- stockage par blocs de 2 h, **compression delta-of-delta / XOR** (~1,3 octet par point au lieu de 16) ;
- **cardinalité** : ajouter une étiquette `user_id` créerait une série par utilisateur → explosion mémoire. Les étiquettes doivent avoir peu de valeurs ;
- rétention locale courte (ici 1 jour) ; pour le long terme : Thanos, Mimir, VictoriaMetrics.

## Points de discussion

| Atout | Limite |
|---|---|
| Ingestion massive, stockage très compact | Uniquement du numérique, pas d'événements ni de logs |
| PromQL : taux, centiles, prédictions | Pas de haute disponibilité native (doubler les instances) |
| Standard de fait (Kubernetes, CNCF) | Rétention longue et clustering via des outils tiers |

Autres bases de séries temporelles du cours : **InfluxDB** (modèle push, SQL depuis la v3), **KDB+** (finance, très haute fréquence), TimescaleDB (extension PostgreSQL). Managés : Amazon Managed Service for Prometheus, Grafana Cloud, Azure Monitor managed Prometheus.
