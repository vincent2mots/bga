"""Appli « boutique » instrumentée pour Prometheus.

Elle simule son propre trafic (~20 requêtes/s) et expose ses métriques sur /metrics.
Panne à la demande :
    /chaos?erreurs=0.3        -> 30 % de réponses en erreur 500
    /chaos?latence=0.8        -> +0,8 s de latence sur le paiement
    /chaos?reset=1            -> retour à la normale
"""
import math
import random
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, Info, generate_latest

REQUETES = Counter("http_requests_total", "Requêtes HTTP traitées", ["route", "code"])
DUREE = Histogram("http_request_duration_seconds", "Durée de traitement des requêtes", ["route"],
                  buckets=(0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5))
PANIERS = Gauge("boutique_paniers_actifs", "Nombre de paniers ouverts en ce moment")
VENTES = Counter("boutique_ventes_euros_total", "Chiffre d'affaires cumulé en euros", ["moyen_paiement"])
Info("boutique_version", "Version de l'application").info({"version": "1.4.2", "equipe": "formation-nosql"})

ROUTES = {  # route: (poids dans le trafic, latence moyenne en s)
    "/api/produits": (60, 0.03),
    "/api/recherche": (20, 0.08),
    "/api/panier": (15, 0.05),
    "/api/paiement": (5, 0.20),
}
chaos = {"erreurs": 0.01, "latence": 0.0}
paniers = {"n": 0}
verrou = threading.Lock()


def traiter(route: str) -> int:
    _, latence = ROUTES[route]
    d = random.expovariate(1 / latence)
    if route == "/api/paiement":
        d += chaos["latence"]
    code = 500 if random.random() < chaos["erreurs"] else 200
    time.sleep(min(d, 3))
    DUREE.labels(route).observe(d)
    REQUETES.labels(route, str(code)).inc()
    if code == 200 and route in ("/api/panier", "/api/paiement"):
        with verrou:
            if route == "/api/panier":
                paniers["n"] += random.choice([-1, 1, 1])
            else:
                VENTES.labels(random.choice(["carte", "carte", "paypal", "virement"])).inc(round(random.uniform(15, 250), 2))
                paniers["n"] -= 1
            paniers["n"] = max(0, paniers["n"])
            PANIERS.set(paniers["n"])
    return code


def generateur_trafic():
    routes, poids = list(ROUTES), [p for p, _ in ROUTES.values()]
    while True:
        heure = time.time() / 60                      # trafic qui ondule sur ~10 min
        debit = 20 * (1 + 0.5 * math.sin(heure / 1.6))
        threading.Thread(target=traiter, args=(random.choices(routes, poids)[0],), daemon=True).start()
        time.sleep(1 / debit)


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlparse(self.path)
        if url.path == "/metrics":
            corps, ctype, code = generate_latest(), CONTENT_TYPE_LATEST, 200
        elif url.path == "/chaos":
            q = {k: v[0] for k, v in parse_qs(url.query).items()}
            if "reset" in q:
                chaos.update(erreurs=0.01, latence=0.0)
            if "erreurs" in q:
                chaos["erreurs"] = float(q["erreurs"])
            if "latence" in q:
                chaos["latence"] = float(q["latence"])
            corps, ctype, code = f"chaos = {chaos}\n".encode(), "text/plain", 200
        elif url.path in ROUTES:
            code = traiter(url.path)
            corps, ctype = b'{"ok": true}\n' if code == 200 else b'{"erreur": "interne"}\n', "application/json"
        else:
            corps, ctype, code = ("Boutique de démo : /metrics, /chaos, " + ", ".join(ROUTES) + "\n").encode(), "text/plain", 200
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.end_headers()
        self.wfile.write(corps)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    threading.Thread(target=generateur_trafic, daemon=True).start()
    print("Boutique démarrée sur :8000", flush=True)
    ThreadingHTTPServer(("0.0.0.0", 8000), Handler).serve_forever()
