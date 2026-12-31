"""Lit et vérifie une liste de modèles de séparation (format : FORMAT.md, FORMAT.en.md). Bibliothèque standard seulement.

Deux niveaux, un seul code :
- `lis(octets)` : la forme, pour toute liste, celle d'un tiers comprise. La licence et le statut peuvent y manquer, et une famille inconnue
  y est permise (`utilisables` dit ce que l'app sait faire tourner).
- `lis(octets, officielle=True)` : la forme, plus les règles de la liste officielle (licence écrite par l'auteur et sa preuve, famille connue).

Une liste ne contient que des données : rien n'y est exécuté, et aucune adresse n'est ouverte ici. Tout refus lève `ListeRefusee`, dont
`refus` donne chaque raison : un code stable (expliqué dans FORMAT.md) et une phrase qui dit où est la faute."""
from __future__ import annotations

import ipaddress
import json
import re
import unicodedata
from datetime import date
from typing import NamedTuple
from urllib.parse import urlsplit

FORMAT = 1
TAILLE_MAX = 1 << 20              # octets de la liste entière : l'app arrête de recevoir au-delà
PROFONDEUR_MAX = 8                # la liste officielle en emploie 6
ENTREES_MAX = 500                 # poids, ou séparations
FICHIER_MAX = 20 * 10**9          # octets d'un fichier de modèle
TEXTE_MAX = 600

PISTES = ("guitares", "batterie", "basse", "voix", "autres")
RECETTES = ("seul", "moyenne")
FAMILLES = ("bs_roformer", "mel_band_roformer", "scnet", "mdx23c", "bs_conformer", "scnet_roformer")
STATUTS = ("sur", "gris")
PORTEES = ("poids", "modele_origine", "code")

IDENTIFIANT = re.compile(r"[a-z0-9][a-z0-9_]{0,63}")
SHA256 = re.compile(r"[0-9a-f]{64}")
SEGMENT = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}")
SUFFIXES_POIDS = (".ckpt", ".pth", ".bin", ".safetensors")
SUFFIXES = (*SUFFIXES_POIDS, ".yaml")

# champs de chaque objet : (obligatoires, facultatifs)
CHAMPS_LISTE = ({"format", "nom", "date", "separations", "poids"}, set())
CHAMPS_SEPARATION = ({"nom", "recette", "poids", "usages"}, set())
CHAMPS_USAGE = ({"piste", "sorties"}, set())
CHAMPS_POIDS = ({"nom", "auteurs", "famille", "fichiers"}, {"statut", "licence", "reserve"})
CHAMPS_LICENCE = ({"nom", "portee", "ecrite_par", "preuve", "relevee_le"}, {"citation"})
CHAMPS_RESERVE = ({"fr", "en"}, set())
CHAMPS_FICHIER = ({"chemin", "url", "sha256", "taille"}, set())


class Refus(NamedTuple):
    code: str
    ou: str
    message: str

    def __str__(self) -> str:
        return f"[{self.code}] {self.ou} : {self.message}"


class ListeRefusee(ValueError):
    def __init__(self, refus: list[Refus]):
        super().__init__("\n".join(map(str, refus)))
        self.refus = refus


def lis(octets: bytes, officielle: bool = False) -> dict:
    """La liste vérifiée, ou `ListeRefusee`."""
    liste = decode(octets)
    refus = _Verification(officielle).liste(liste)
    if refus:
        raise ListeRefusee(refus)
    return liste


def utilisables(liste: dict) -> list[str]:
    """Identifiants des séparations d'une liste vérifiée dont l'app connaît la famille de chaque poids."""
    return [i for i, s in liste["separations"].items() if all(liste["poids"][p]["famille"] in FAMILLES for p in s["poids"])]


def decode(octets: bytes) -> dict:
    """Du texte reçu au dictionnaire, sans rien vérifier du contenu. La taille puis la profondeur sont vues avant l'analyse."""
    if len(octets) > TAILLE_MAX:
        raise _refuse("trop_grande", f"la liste dépasse {TAILLE_MAX} octets")
    try:
        texte = octets.decode("utf-8")
    except UnicodeDecodeError:
        raise _refuse("illisible", "la liste n'est pas du texte UTF-8") from None
    if _profondeur(texte) > PROFONDEUR_MAX:
        raise _refuse("trop_profonde", f"plus de {PROFONDEUR_MAX} niveaux d'objets et de tableaux")
    try:
        brut = json.loads(texte, object_pairs_hook=_sans_doublon, parse_constant=_constante)
    except ListeRefusee:
        raise
    except ValueError as e:                   # JSONDecodeError, et un entier de plusieurs milliers de chiffres
        raise _refuse("illisible", f"ce n'est pas du JSON valide ({e})") from None
    if not isinstance(brut, dict):
        raise _refuse("illisible", "la liste doit être un objet JSON")
    return brut


def _refuse(code: str, message: str) -> ListeRefusee:
    return ListeRefusee([Refus(code, "liste", _lisible(message))])


def _lisible(texte: str) -> str:
    """Un refus cite la liste : sans ses caractères de contrôle, il tient sur une ligne et ne peut rien commander à un journal."""
    return "".join("?" if unicodedata.category(c)[0] == "C" else c for c in texte)


def _profondeur(texte: str) -> int:
    """Le plus grand nombre de crochets et d'accolades ouverts à la fois, hors des chaînes."""
    niveau = plus_profond = 0
    dans_chaine = False
    for signe in re.findall(r'\\.|["\[\]{}]', texte, flags=re.S):     # une seule lecture : une liste piégée ne la ralentit pas
        if signe == '"':
            dans_chaine = not dans_chaine
        elif dans_chaine:
            continue
        elif signe in "[{":
            niveau += 1
            plus_profond = max(plus_profond, niveau)
        elif signe in "]}":
            niveau -= 1
    return plus_profond


def _sans_doublon(paires: list[tuple[str, object]]) -> dict:
    objet = {}
    for cle, valeur in paires:
        if cle in objet:
            raise _refuse("doublon", f"« {cle[:80]} » est écrit deux fois dans le même objet")
        objet[cle] = valeur
    return objet


def _constante(nom: str):
    raise _refuse("illisible", f"{nom} n'est pas un nombre permis")


class _Verification:
    """Parcourt la liste et garde tous les refus, pour qu'une proposition se corrige en une fois."""

    def __init__(self, officielle: bool):
        self.officielle = officielle
        self.refus: list[Refus] = []

    def non(self, code: str, ou: str, message: str) -> None:
        self.refus.append(Refus(code, _lisible(ou), _lisible(message)))

    # --- la liste

    def liste(self, d: dict) -> list[Refus]:
        if type(d.get("format")) is not int or d["format"] != FORMAT:
            # une version suivante peut avoir d'autres champs : ne rien dire du reste
            self.non("format_inconnu", "liste", f"« format » doit valoir {FORMAT}")
            return self.refus
        if self.champs(d, CHAMPS_LISTE, "liste"):
            self.texte(d["nom"], "liste.nom")
            self.jour(d["date"], "liste.date")
            poids = self.entrees(d["poids"], "poids", self.poids)
            separations = self.entrees(d["separations"], "separations", self.separation)
            self.liens(separations, d)
            self.fichiers_en_double(poids)
        return self.refus

    def entrees(self, d, ou: str, verifie) -> dict:
        """Vérifie chaque entrée ; rend celles dont les champs sont en ordre, pour les vérifications croisées."""
        if not isinstance(d, dict) or not d:
            self.non("valeur", ou, "un objet avec au moins une entrée est attendu")
            return {}
        if len(d) > ENTREES_MAX:
            self.non("trop_grande", ou, f"plus de {ENTREES_MAX} entrées")
            return {}
        saines = {}
        for ident, entree in d.items():
            la = f"{ou}.{ident[:64]}"
            if not IDENTIFIANT.fullmatch(ident):
                self.non("valeur", la, "un identifiant n'a que des minuscules sans accent, des chiffres et « _ »")
            if verifie(entree, la):
                saines[ident] = entree
        return saines

    # --- une séparation

    def separation(self, s, ou: str) -> bool:
        if not self.champs(s, CHAMPS_SEPARATION, ou):
            return False
        self.texte(s["nom"], f"{ou}.nom")
        self.choix(s["recette"], RECETTES, f"{ou}.recette")
        if not self.textes(s["poids"], f"{ou}.poids"):
            return False
        if s["recette"] == "seul" and len(s["poids"]) != 1:
            self.non("valeur", f"{ou}.poids", "la recette « seul » emploie un seul poids")
        if s["recette"] == "moyenne" and len(s["poids"]) < 2:
            self.non("valeur", f"{ou}.poids", "la recette « moyenne » emploie au moins deux poids")
        if not isinstance(s["usages"], list) or not s["usages"]:
            self.non("valeur", f"{ou}.usages", "au moins un usage est attendu")
            return True
        pistes = []
        for n, u in enumerate(s["usages"]):
            la = f"{ou}.usages[{n}]"
            if not self.champs(u, CHAMPS_USAGE, la):
                continue
            if self.choix(u["piste"], PISTES, f"{la}.piste"):
                if u["piste"] in pistes:
                    self.non("doublon", la, f"la piste « {u['piste']} » est déjà donnée")
                pistes.append(u["piste"])
            self.textes(u["sorties"], f"{la}.sorties")
        return True

    def liens(self, separations: dict, d: dict) -> None:
        """Les poids sont cherchés dans la liste brute : une entrée mal écrite a déjà son refus, sans en causer un second ailleurs."""
        poids = d["poids"] if isinstance(d["poids"], dict) else {}
        for ident, s in separations.items():
            for p in s["poids"]:
                if p not in poids:
                    self.non("poids_inconnu", f"separations.{ident}", f"le poids « {p} » n'est pas décrit dans « poids »")
        if self.officielle and isinstance(d["separations"], dict) and len(separations) == len(d["separations"]):
            for p in sorted(poids.keys() - {p for s in separations.values() for p in s["poids"]}):
                self.non("poids_inutile", f"poids.{p}", "aucune séparation ne l'emploie : dis à quoi il sert dans « separations »")

    # --- un poids

    def poids(self, p, ou: str) -> bool:
        if not self.champs(p, CHAMPS_POIDS, ou):
            return False
        self.texte(p["nom"], f"{ou}.nom")
        auteurs = p["auteurs"] if self.textes(p["auteurs"], f"{ou}.auteurs") else []
        self.texte(p["famille"], f"{ou}.famille")
        if self.officielle and p["famille"] not in FAMILLES:
            self.non("famille_inconnue", f"{ou}.famille", f"familles que l'app sait faire tourner : {', '.join(FAMILLES)}")
        if "statut" in p:
            self.choix(p["statut"], STATUTS, f"{ou}.statut")
        elif self.officielle:
            self.non("champ_manquant", ou, "« statut » manque (« sur » ou « gris »)")
        if "licence" in p:
            self.licence(p["licence"], p.get("statut"), auteurs, f"{ou}.licence")
        elif self.officielle:
            self.non("licence_absente", ou, "aucune licence écrite par l'auteur : la proposition ne peut pas être acceptée")
        if "reserve" in p:
            if self.champs(p["reserve"], CHAMPS_RESERVE, f"{ou}.reserve"):
                self.texte(p["reserve"]["fr"], f"{ou}.reserve.fr")
                self.texte(p["reserve"]["en"], f"{ou}.reserve.en")
        elif self.officielle and p.get("statut") == "gris":
            self.non("champ_manquant", ou, "un poids « gris » dit pourquoi dans « reserve »")
        return self.fichiers(p["fichiers"], f"{ou}.fichiers")

    def licence(self, lic, statut, auteurs: list, ou: str) -> None:
        if not self.champs(lic, CHAMPS_LICENCE, ou, manque="licence_absente" if self.officielle else "champ_manquant"):
            return
        self.texte(lic["nom"], f"{ou}.nom")
        self.texte(lic["ecrite_par"], f"{ou}.ecrite_par")
        self.jour(lic["relevee_le"], f"{ou}.relevee_le")
        self.adresse(lic["preuve"], f"{ou}.preuve")
        if "citation" in lic:
            self.texte(lic["citation"], f"{ou}.citation")
        self.choix(lic["portee"], PORTEES, f"{ou}.portee")
        if self.officielle and statut == "sur":
            if lic["portee"] != "poids":
                self.non("licence_hors_poids", ou, "« sur » demande une licence qui porte sur les poids, pas seulement sur le code")
            if lic["ecrite_par"] not in auteurs:
                self.non("licence_pas_de_l_auteur", ou, "« ecrite_par » doit être l'un des « auteurs » du modèle")

    def fichiers(self, fichiers, ou: str) -> bool:
        if not isinstance(fichiers, list) or not 1 <= len(fichiers) <= 20:
            self.non("valeur", ou, "de 1 à 20 fichiers sont attendus")
            return False
        sains = [self.fichier(f, f"{ou}[{n}]") for n, f in enumerate(fichiers)]
        if all(sains) and not any(f["chemin"].endswith(SUFFIXES_POIDS) for f in fichiers):
            self.non("valeur", ou, f"aucun fichier de poids ({', '.join(SUFFIXES_POIDS)})")
        return all(sains)

    def fichier(self, f, ou: str) -> bool:
        avant = len(self.refus)
        if isinstance(f, dict) and "sha256" not in f:
            self.non("empreinte", ou, "l'empreinte SHA-256 manque")
            f = {**f, "sha256": "0" * 64}         # le reste du fichier se vérifie quand même
        if not self.champs(f, CHAMPS_FICHIER, ou):
            return False
        chemin = f["chemin"]
        if not isinstance(chemin, str) or not all(SEGMENT.fullmatch(s) for s in chemin.split("/")) or chemin.count("/") > 3:
            self.non("chemin", f"{ou}.chemin", "un chemin relatif simple est attendu, sans « .. », ni espace, ni accent")
        elif not chemin.endswith(SUFFIXES):
            self.non("chemin", f"{ou}.chemin", f"types de fichier permis : {', '.join(SUFFIXES)}")
        self.adresse(f["url"], f"{ou}.url")
        if not isinstance(f["sha256"], str) or not SHA256.fullmatch(f["sha256"]):
            self.non("empreinte", f"{ou}.sha256", "64 chiffres hexadécimaux en minuscules sont attendus")
        if type(f["taille"]) is not int or not 0 < f["taille"] <= FICHIER_MAX:
            self.non("valeur", f"{ou}.taille", f"un nombre entier d'octets est attendu, de 1 à {FICHIER_MAX}")
        return len(self.refus) == avant

    def fichiers_en_double(self, poids: dict) -> None:
        vus: dict[tuple[str, str], str] = {}
        for ident, p in poids.items():
            for f in p["fichiers"]:
                cles = [("chemin", f["chemin"].lower())]          # le disque du Mac ne distingue pas les majuscules
                if f["chemin"].endswith(SUFFIXES_POIDS):          # deux modèles peuvent partager la même configuration
                    cles += [("url", f["url"]), ("sha256", f["sha256"])]
                for cle in cles:
                    if cle in vus:
                        self.non("doublon", f"poids.{ident}", f"même « {cle[0]} » que dans « {vus[cle]} » : {cle[1][:120]}")
                    vus.setdefault(cle, ident)

    # --- les valeurs simples

    def champs(self, d, attendus: tuple[set, set], ou: str, manque: str = "champ_manquant") -> bool:
        obligatoires, facultatifs = attendus
        if not isinstance(d, dict):
            self.non("valeur", ou, "un objet est attendu")
            return False
        for c in sorted(d.keys() - obligatoires - facultatifs):
            self.non("champ_inconnu", ou, f"« {c[:80]} » n'existe pas dans ce format")
        manquants = sorted(obligatoires - d.keys())
        for c in manquants:
            self.non(manque, ou, f"« {c} » manque")
        return not manquants

    def texte(self, v, ou: str) -> bool:
        # catégories C* : caractères de contrôle, et marques invisibles qui retournent ou masquent un texte à l'écran
        bon = isinstance(v, str) and v.strip() and len(v) <= TEXTE_MAX and not any(unicodedata.category(c)[0] == "C" for c in v)
        if not bon:
            self.non("valeur", ou, f"un texte d'une ligne est attendu, de 1 à {TEXTE_MAX} caractères")
        return bool(bon)

    def textes(self, v, ou: str) -> bool:
        if not isinstance(v, list) or not 1 <= len(v) <= 60:
            self.non("valeur", ou, "une liste de 1 à 60 textes est attendue")
            return False
        if not all([self.texte(x, f"{ou}[{n}]") for n, x in enumerate(v)]):
            return False
        if len(set(v)) != len(v):
            self.non("doublon", ou, "la même valeur y est deux fois")
        return True

    def choix(self, v, permis: tuple, ou: str) -> bool:
        if not isinstance(v, str) or v not in permis:
            self.non("valeur", ou, f"valeurs permises : {', '.join(permis)}")
            return False
        return True

    def jour(self, v, ou: str) -> None:
        try:
            bon = isinstance(v, str) and date.fromisoformat(v).isoformat() == v
        except ValueError:
            bon = False
        if not bon:
            self.non("valeur", ou, "une date AAAA-MM-JJ est attendue")

    def adresse(self, v, ou: str) -> None:
        raison = _faute_adresse(v)
        if raison:
            self.non("adresse", ou, raison)


def _faute_adresse(v) -> str | None:
    """Pourquoi cette adresse est refusée, None si elle est bonne. Un nom public seulement : une liste ne fait pas interroger
    le Mac lui-même, ni le réseau de la maison."""
    if not isinstance(v, str) or len(v) > 2000 or not re.fullmatch(r"[!-~]+", v) or re.search(r'[\\"<>]', v):
        return "une adresse sans espace ni accent est attendue"
    try:
        u = urlsplit(v)
        hote, port = u.hostname or "", u.port
    except ValueError:
        return "cette adresse est mal écrite"
    if u.scheme != "https":
        return "l'adresse doit commencer par https://"
    if u.username is not None or port not in (None, 443):
        return "ni nom d'utilisateur, ni mot de passe, ni port dans une adresse"
    try:
        ipaddress.ip_address(hote)
        return "un nom de site est attendu, pas une adresse IP"
    except ValueError:
        pass
    if not re.fullmatch(r"([a-z0-9]([a-z0-9-]*[a-z0-9])?\.)+[a-z][a-z0-9-]*[a-z0-9]", hote) or hote.endswith((".local", ".localhost", ".internal")):
        return "un nom de site public est attendu"
    return None
