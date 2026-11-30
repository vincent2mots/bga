"""Démo Redis n°1 : le pattern « cache-aside ».

Une « requête SQL lente » (simulée par un sleep) est mise en cache dans Redis
avec un TTL. On compare le temps de réponse avec et sans cache.

    python3 demos/01-redis/cache_aside.py
"""
import json
import time

import redis

r = redis.Redis(host="localhost", port=6379, decode_responses=True)
TTL_SECONDES = 30


def requete_sql_lente(produit_id: int) -> dict:
    """Simule une requête coûteuse sur la base relationnelle (jointures, agrégats...)."""
    time.sleep(1.5)
    return {"id": produit_id, "nom": f"Produit {produit_id}", "prix": 19.90 + produit_id,
            "stock": 100 - produit_id, "note_moyenne": 4.3}


def get_produit(produit_id: int) -> tuple[dict, str]:
    cle = f"cache:produit:{produit_id}"
    en_cache = r.get(cle)
    if en_cache:                                   # 1. cache hit
        return json.loads(en_cache), "HIT "
    produit = requete_sql_lente(produit_id)        # 2. cache miss -> base
    r.set(cle, json.dumps(produit), ex=TTL_SECONDES)  # 3. on alimente le cache avec un TTL
    return produit, "MISS"


if __name__ == "__main__":
    r.delete(*[f"cache:produit:{i}" for i in (1, 2)])
    for produit_id in (1, 1, 1, 2, 2, 1):
        t0 = time.perf_counter()
        produit, statut = get_produit(produit_id)
        ms = (time.perf_counter() - t0) * 1000
        print(f"produit {produit_id} : {statut} en {ms:8.1f} ms -> {produit['nom']}")
    print(f"\nTTL restant sur cache:produit:1 : {r.ttl('cache:produit:1')} s")
    print("Relancer le script après 30 s : le cache a expiré, on repasse par la base.")
