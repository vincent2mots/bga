"""Génère les mesures de 100 capteurs IoT (toutes les 5 min, sur 3 jours) + les alertes.

    python3 demos/03-cassandra/generer_mesures.py
"""
import csv
import math
import random
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

random.seed(42)
ici = Path(__file__).parent
SITES = ["Rennes", "Lyon", "Toulouse"]
capteurs = {f"C{n:03d}": SITES[n % 3] for n in range(1, 101)}
jours = [date.today() - timedelta(days=d) for d in (2, 1, 0)]

nb_mesures = nb_alertes = 0
with open(ici / "mesures.csv", "w", newline="") as fm, open(ici / "alertes.csv", "w", newline="") as fa:
    m, a = csv.writer(fm), csv.writer(fa)
    m.writerow(["capteur_id", "jour", "ts", "site", "temperature", "humidite"])
    a.writerow(["site", "jour", "ts", "capteur_id", "temperature"])
    for cid, site in capteurs.items():
        derive = random.uniform(-2, 2)
        for jour in jours:
            debut = datetime.combine(jour, time(0, 0), tzinfo=timezone.utc)
            for k in range(288):                      # 288 mesures de 5 min par jour
                ts = debut + timedelta(minutes=5 * k)
                heure = ts.hour + ts.minute / 60
                temp = 20 + derive + 6 * math.sin((heure - 9) / 24 * 2 * math.pi) + random.gauss(0, 0.8)
                if cid == "C042" and 14 <= ts.hour < 16:   # un capteur en surchauffe
                    temp += 12
                hum = 55 - (temp - 20) * 1.5 + random.gauss(0, 2)
                ts_txt = ts.strftime("%Y-%m-%d %H:%M:%S+0000")
                m.writerow([cid, jour.isoformat(), ts_txt, site, f"{temp:.2f}", f"{hum:.1f}"])
                nb_mesures += 1
                if temp > 30:
                    a.writerow([site, jour.isoformat(), ts_txt, cid, f"{temp:.2f}"])
                    nb_alertes += 1

print(f"{nb_mesures} mesures et {nb_alertes} alertes générées dans {ici}")
