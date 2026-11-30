"""Démo Redis n°2 : limiteur de débit (rate limiting) d'API.

Règle : 5 appels maximum par utilisateur et par fenêtre de 10 secondes.
INCR est atomique : même avec 50 serveurs d'API en parallèle, le compteur reste juste.

    python3 demos/01-redis/rate_limit.py
"""
import time

import redis

r = redis.Redis(host="localhost", port=6379, decode_responses=True)
LIMITE, FENETRE = 5, 10


def autorise(user: str) -> tuple[bool, int]:
    cle = f"ratelimit:{user}:{int(time.time() // FENETRE)}"
    pipe = r.pipeline()            # une seule aller-retour réseau
    pipe.incr(cle)
    pipe.expire(cle, FENETRE)
    nb, _ = pipe.execute()
    return nb <= LIMITE, nb


if __name__ == "__main__":
    for i in range(1, 9):
        ok, nb = autorise("alice")
        print(f"appel {i} : {'200 OK          ' if ok else '429 Too Many Req'} (compteur = {nb})")
        time.sleep(0.3)
