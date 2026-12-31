#!/usr/bin/env python3
"""Contrôle une proposition pour la liste officielle : `python3 controle.py liste.json [--avant liste_actuelle.json]`.

Sans dépendance ni accès au réseau. Rend 0 si la liste est acceptable, 1 sinon, avec une ligne par refus. `--avant` compare à la liste
en place : un poids « gris » ne peut plus entrer, ni changer en quoi que ce soit ; seule l'adresse de ses fichiers peut être corrigée."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from liste_modeles import ListeRefusee, Refus, lis


def gris_nouveaux(liste: dict, avant: dict) -> list[Refus]:
    def sans_adresse(p: dict) -> dict:
        return {**p, "fichiers": [{k: v for k, v in f.items() if k != "url"} for f in p["fichiers"]]}

    refus = []
    for ident, p in liste["poids"].items():
        ancien = avant["poids"].get(ident)
        if p["statut"] == "gris" and (ancien is None or ancien["statut"] != "gris" or sans_adresse(p) != sans_adresse(ancien)):
            refus.append(Refus("gris_nouveau", f"poids.{ident}",
                               "un nouveau modèle doit être « sur » : il faut une licence de l'auteur qui porte sur les poids"))
    return refus


def controle(octets: bytes, avant: bytes | None = None) -> list[Refus]:
    try:
        liste = lis(octets, officielle=True)
        return gris_nouveaux(liste, lis(avant, officielle=True)) if avant is not None else []
    except ListeRefusee as e:
        return e.refus


def main() -> int:
    a = argparse.ArgumentParser(description="Contrôle une liste de modèles.")
    a.add_argument("liste", type=Path)
    a.add_argument("--avant", type=Path, help="la liste en place, pour refuser un nouveau poids « gris »")
    args = a.parse_args()
    refus = controle(args.liste.read_bytes(), args.avant.read_bytes() if args.avant else None)
    for r in refus:
        print(r)
    print(f"{len(refus)} refus : voir FORMAT.md / see FORMAT.en.md" if refus else "Liste acceptable / list accepted")
    return 1 if refus else 0


if __name__ == "__main__":
    sys.exit(main())
