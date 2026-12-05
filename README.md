<div align="center">

# 🗄️ Bases de données NoSQL, enjeux et solutions

**Travaux pratiques et démonstrations de la formation ORSYS NSQ**

![Durée](https://img.shields.io/badge/durée-2%20jours-blue)
![Familles](https://img.shields.io/badge/familles%20NoSQL-6-orange)
![Démos](https://img.shields.io/badge/démos-9-green)
![Installation](https://img.shields.io/badge/installation-aucune-brightgreen)

[![Ouvrir dans GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/vincent2mots/bga?devcontainer_path=.devcontainer/nosql-demos/devcontainer.json)

</div>

---

Clé-valeur, documents, colonnes, graphes, moteurs de recherche, séries temporelles, NewSQL : ce dépôt réunit tout ce qu'il faut pour **manipuler chaque famille NoSQL** pendant la formation, plutôt que d'en parler seulement.

> 💡 **Aucune installation sur votre poste.** Les TP se font dans des bacs à sable en ligne, les démonstrations tournent dans GitHub Codespaces. Un navigateur suffit.

## 🧭 Sommaire

- [Les travaux pratiques](#-les-travaux-pratiques-stagiaires)
- [Les démonstrations](#-les-démonstrations-formateur)
- [Déroulé sur les 2 jours](#-déroulé-sur-les-2-jours)
- [Autres ressources du dépôt](#-autres-ressources-du-dépôt)

## 🧪 Les travaux pratiques (stagiaires)

Des exercices guidés, avec solutions dépliables, à faire directement dans un bac à sable en ligne.

| # | Famille | Moteur | Vous allez… | Environnement |
|:-:|---|---|---|---|
| 1 | 🔑 **Clé-valeur** | Redis | écrire, lire, renommer des clés et leur donner une date d'expiration | [Redis sandbox](https://try.redis.io/) |
| 2 | 📄 **Documents** | MongoDB | interroger une collection de films, insérer et modifier des documents | [Playground MongoDB](https://www.humongous.io/app/playground/mongodb/new) |
| 3 | 🧱 **Colonnes** | Cassandra | créer des tables et des index, importer un jeu de restaurants | [Astra DB](https://www.datastax.com/fr/pricing/astra-db) (compte gratuit) |
| 4 | 🕸️ **Graphes** | Neo4j | parcourir le graphe des films en Cypher, trouver chemins et recommandations | [Neo4j Sandbox](https://sandbox.neo4j.com/) |
| 5 | 🔎 **Recherche** | OpenSearch / Elasticsearch | recherche plein texte, pertinence, requêtes `match` et `bool` | instance fournie par le formateur |

👉 Énoncés : [`01 - Clé-Valeur`](NOSQL/01%20-%20Cl%C3%A9-Valeur) · [`02 - Documents`](NOSQL/02%20-%20Documents) · [`03 - Colonnes`](NOSQL/03%20-%20Colonnes) · [`04 - Graphes`](NOSQL/04%20-%20Graphes) · [`05 - Recherche`](NOSQL/05%20-%20Recherche)

## 🎬 Les démonstrations (formateur)

Neuf démos prêtes à l'emploi, **une par technologie**, pilotées par un seul script `./demo` dans GitHub Codespaces.

| | Techno | Famille | Ce que la démo prouve |
|:-:|---|---|---|
| 1 | Redis | Clé-valeur, mémoire | cache ×1 000, classements et compteurs atomiques, pub/sub |
| 2 | MongoDB | Documents | schéma souple, pipeline d'agrégation, bascule du replica set |
| 3 | Cassandra | Colonnes distribuées | anneau sans maître, **cohérence réglable**, panne de nœud en direct |
| 4 | Neo4j | Graphes | anneaux de fraude, recommandation, **PageRank** |
| 5 | Elasticsearch | Recherche | analyse du français, fautes de frappe, facettes, géo |
| 6 | Prometheus | Séries temporelles | PromQL, Grafana, **alerte déclenchée devant la salle** |
| 7 | CockroachDB | NewSQL | SQL + ACID distribué, **choix CP** face à Cassandra |
| 8 | PostgreSQL | Relationnel multi-modèle | JSONB, SQL/JSON, pgvector : faut-il vraiment du NoSQL ? |
| 9 | Spark + Parquet | Big data | stockage colonne ÷6, DAG, MapReduce |

```bash
./demo up cassandra     # démarre la techno (et arrête les autres)
./demo load cassandra   # charge le jeu de données
./demo shell cassandra  # ouvre cqlsh
./demo urls             # liens vers Kibana, Grafana, Neo4j Browser…
```

📘 Mise en place, astuces et dépannage : [README des démos](NOSQL/demos-codespaces/README.md)

> ⚡ **Le moment fort** : démos 3 et 7 côte à côte. On arrête des nœuds en direct : Cassandra continue de répondre (AP), CockroachDB refuse sans majorité (CP). Le théorème CAP devient concret.

## 📅 Déroulé sur les 2 jours

| | Matin | Après-midi |
|---|---|---|
| **Jour 1** | Introduction · Relationnel et NoSQL<br>*PostgreSQL, CockroachDB* | Clé-valeur et documents<br>*TP 1 et 2 · Redis, MongoDB* |
| **Jour 2** | Colonnes, graphes, recherche, séries temporelles<br>*TP 3, 4 et 5 · Cassandra, Neo4j, Elasticsearch, Prometheus* | Choisir son moteur · NoSQL et big data<br>*PostgreSQL multi-modèle, Spark + Parquet* |

**Fil rouge** : chaque famille se termine par son tableau atouts / limites, reporté dans une grille commune (modèle, cohérence, scalabilité, requêtes, cas d'usage). Cette grille sert de base à la question finale : *quel moteur retenir selon le contexte ?*

## 📂 Autres ressources du dépôt

Ce dépôt sert aussi à d'autres formations Big Data :

- [`Hadoop`](Hadoop) : découverte de Hadoop et Hive via HUE
- [`Modern On Premise Data Lakehouse`](Modern%20On%20Premise%20Data%20Lakehouse) : MinIO, Spark, Iceberg et compagnie

---

<div align="center">
<sub>Supports réalisés par Vincent Le Roux pour la formation ORSYS NSQ. Environnements de démonstration uniquement : ne pas réutiliser les mots de passe en production.</sub>
</div>
