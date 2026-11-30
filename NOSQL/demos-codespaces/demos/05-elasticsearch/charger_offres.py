"""Génère 3 000 offres d'emploi fictives et les indexe dans Elasticsearch.

    python3 demos/05-elasticsearch/charger_offres.py
"""
import json
import random
from datetime import date, timedelta
from pathlib import Path

import requests

ES = "http://localhost:9200"
INDEX = "offres"
random.seed(7)
ici = Path(__file__).parent

VILLES = {  # ville: (lat, lon)
    "Paris": (48.8566, 2.3522), "Lyon": (45.7640, 4.8357), "Villeurbanne": (45.7719, 4.8902),
    "Grenoble": (45.1885, 5.7245), "Saint-Étienne": (45.4397, 4.3872), "Marseille": (43.2965, 5.3698),
    "Toulouse": (43.6047, 1.4442), "Bordeaux": (44.8378, -0.5792), "Nantes": (47.2184, -1.5536),
    "Rennes": (48.1173, -1.6778), "Lille": (50.6292, 3.0573), "Strasbourg": (48.5734, 7.7521),
    "Montpellier": (43.6108, 3.8767), "Nice": (43.7102, 7.2620),
}
ENTREPRISES = ["Datavista", "NéoBanque", "AgriTech Solutions", "Mutuelle Horizon", "LogiFrance",
               "Énergie Verte", "RetailOne", "SantéConnect", "Transports Rapides", "CloudNation",
               "InsurPlus", "Médiathèque Numérique", "AéroSystèmes", "Studio Pixel"]
METIERS = [
    # (titre, compétences, fourchette salaire k€, phrases spécifiques)
    ("Développeur Python", ["Python", "Django", "FastAPI", "PostgreSQL", "Docker"], (38, 60),
     ["Vous concevrez des API REST performantes en Python.", "Vous participerez aux revues de code et à l'industrialisation des déploiements."]),
    ("Développeuse Java / Spring", ["Java", "Spring Boot", "Kafka", "Kubernetes"], (40, 62),
     ["Vous développerez des microservices Java sur une architecture événementielle.", "La connaissance de Kafka est un vrai plus."]),
    ("Développeur JavaScript full stack", ["JavaScript", "TypeScript", "React", "Node.js", "MongoDB"], (36, 58),
     ["Vous réaliserez des interfaces React et des services Node.js.", "Vous travaillerez avec une base MongoDB."]),
    ("Data Engineer", ["Python", "Spark", "Airflow", "Kafka", "Snowflake", "Cassandra"], (45, 70),
     ["Vous construirez des pipelines de données batch et temps réel avec Spark et Kafka.", "Vous alimenterez le data lake et les bases NoSQL de l'entreprise."]),
    ("Data Scientist", ["Python", "scikit-learn", "SQL", "Machine Learning"], (42, 68),
     ["Vous développerez des modèles de machine learning pour prédire l'attrition des clients.", "Vous présenterez vos analyses aux équipes métier."]),
    ("Ingénieur en intelligence artificielle", ["Python", "PyTorch", "LLM", "Elasticsearch"], (50, 80),
     ["Vous mettrez en production des applications d'IA générative basées sur des LLM.", "Vous mettrez en place la recherche sémantique sur nos documents."]),
    ("Administrateur de bases de données", ["PostgreSQL", "Oracle", "MongoDB", "Redis"], (42, 62),
     ["Vous assurerez l'exploitation, la sauvegarde et la haute disponibilité des bases de données.", "Vous optimiserez les requêtes et les index."]),
    ("Ingénieur DevOps / SRE", ["Kubernetes", "Terraform", "Prometheus", "Grafana", "AWS"], (48, 72),
     ["Vous automatiserez l'infrastructure avec Terraform et Kubernetes.", "Vous mettrez en place la supervision avec Prometheus et Grafana."]),
    ("Architecte cloud", ["AWS", "Azure", "Kubernetes", "Sécurité"], (60, 90),
     ["Vous définirez l'architecture cible et la stratégie de migration vers le cloud.", "Vous accompagnerez les équipes dans le choix des services managés."]),
    ("Chef de projet data", ["Agile", "Gouvernance des données", "SQL", "Power BI"], (45, 65),
     ["Vous piloterez des projets data de bout en bout, du cadrage à la mise en production.", "Vous animerez les comités de pilotage."]),
    ("Consultante Elasticsearch", ["Elasticsearch", "Kibana", "Logstash", "Observabilité"], (45, 65),
     ["Vous déploierez des plateformes de recherche et d'observabilité ELK chez nos clients.", "Vous optimiserez le mapping et la pertinence des résultats."]),
    ("Analyste BI", ["SQL", "Power BI", "Tableau", "Excel"], (35, 50),
     ["Vous concevrez des tableaux de bord pour les directions métier.", "Vous fiabiliserez les indicateurs de performance."]),
]
COMMUNES = ["Rejoignez une équipe passionnée et bienveillante.", "Vous évoluerez dans un environnement agile.",
            "Nous proposons un parcours de formation et de certification.", "Les locaux sont accessibles en transports en commun.",
            "Une prime d'intéressement et une mutuelle avantageuse complètent le package.", "Débutants acceptés si vous êtes motivés.",
            "Une expérience dans le secteur bancaire serait appréciée.", "Vous serez accompagné par un mentor."]


def offre(i: int) -> dict:
    titre, competences, (smin, smax), phrases = random.choice(METIERS)
    ville = random.choice(list(VILLES))
    lat, lon = VILLES[ville]
    teletravail = random.choice(["aucun", "partiel", "partiel", "complet"])
    exp = random.choice([0, 1, 2, 3, 5, 8])
    bas = random.randint(smin, smax - 5) + exp
    desc = " ".join(phrases + random.sample(COMMUNES, 3)
                    + [f"Télétravail : {teletravail}.", f"Expérience souhaitée : {exp} an(s) minimum."])
    return {
        "titre": ("Senior " if exp >= 5 else "") + titre,
        "titre_suggest": ("Senior " if exp >= 5 else "") + titre,
        "entreprise": random.choice(ENTREPRISES),
        "description": desc,
        "competences": random.sample(competences, k=min(len(competences), random.randint(2, 4))),
        "ville": ville,
        "localisation": {"lat": round(lat + random.uniform(-0.05, 0.05), 4), "lon": round(lon + random.uniform(-0.05, 0.05), 4)},
        "contrat": random.choices(["CDI", "CDD", "Freelance", "Alternance", "Stage"], weights=[60, 12, 15, 8, 5])[0],
        "teletravail": teletravail,
        "experience_ans": exp,
        "salaire_min": bas * 1000,
        "salaire_max": (bas + random.randint(4, 12)) * 1000,
        "date_publication": (date.today() - timedelta(days=random.randint(0, 90))).isoformat(),
    }


if __name__ == "__main__":
    mapping = json.loads((ici / "mapping.json").read_text())
    requests.delete(f"{ES}/{INDEX}")
    r = requests.put(f"{ES}/{INDEX}", json=mapping)
    r.raise_for_status()
    lignes = []
    for i in range(1, 3001):
        lignes += [json.dumps({"index": {"_id": i}}), json.dumps(offre(i), ensure_ascii=False)]
    r = requests.post(f"{ES}/{INDEX}/_bulk?refresh=true", data=("\n".join(lignes) + "\n").encode("utf-8"),
                      headers={"Content-Type": "application/x-ndjson"})
    r.raise_for_status()
    print(f"Indexation : erreurs={r.json()['errors']}, "
          f"{requests.get(f'{ES}/{INDEX}/_count').json()['count']} offres dans l'index '{INDEX}'")
