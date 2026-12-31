#!/usr/bin/env python3
"""Les adresses de la liste répondent-elles encore ?   python3 adresses.py liste.json

Une requête d'en-tête par adresse : le code et la taille annoncée, jamais le fichier. L'empreinte, elle, est vérifiée par l'app à chaque
téléchargement. Sortie 1 s'il y a une adresse morte ou une taille différente. Lancé chaque jour par `.github/workflows/adresses.yml`."""
from __future__ import annotations

import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

DELAI_S = 30
ESSAIS, ATTENTE_S = 3, 20
AGENT = "controle-adresses/1"


def faute(url: str, taille: int, ouvre=urllib.request.urlopen) -> str | None:
    """Ce qui ne va pas à cette adresse, ou None."""
    try:
        with ouvre(urllib.request.Request(url, method="HEAD", headers={"User-Agent": AGENT}), timeout=DELAI_S) as r:
            annoncee = r.headers.get("Content-Length")
    except urllib.error.HTTPError as e:
        return f"réponse {e.code}"
    except OSError as e:                    # URLError, délai
        return f"injoignable ({e})"
    return None if annoncee == str(taille) else f"taille annoncée {annoncee}, attendue {taille}"


def faute_tenace(url: str, taille: int, ouvre=urllib.request.urlopen, dort=time.sleep) -> str | None:
    """Comme `faute`, mais une panne passagère ne compte pas : seule une faute vue à chaque essai est rendue."""
    for essai in range(ESSAIS):
        if essai:
            dort(ATTENTE_S)
        if not (f := faute(url, taille, ouvre)):
            return None
    return f


def adresses(liste: Path) -> dict[str, tuple[str, int]]:
    """{adresse: (poids, taille attendue)} ; une adresse commune n'est demandée qu'une fois."""
    poids = json.loads(liste.read_text(encoding="utf-8"))["poids"]
    return {f["url"]: (i, f["taille"]) for i, p in poids.items() for f in p["fichiers"]}


def rapporte(toutes: dict[str, tuple[str, int]]) -> int:
    fautes = 0
    for url, (ident, taille) in toutes.items():
        if f := faute_tenace(url, taille):
            fautes += 1
            print(f"{ident} : {f} : {url}")
    print(f"{len(toutes)} adresses, {fautes} à corriger")
    return 1 if fautes else 0


if __name__ == "__main__":
    sys.exit(rapporte(adresses(Path(sys.argv[1]))))
