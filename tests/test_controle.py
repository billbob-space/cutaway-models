"""Contrôle des propositions. `propositions/<code>.json` est une proposition fautive, une seule faute par fichier ; son nom est le code du
refus attendu. `bonne.json` est la même sans faute. Les modèles y sont inventés. Usage : python3 -m unittest discover -s tests"""
import copy
import json
import re
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))
import controle  # noqa: E402
import liste_modeles  # noqa: E402

PROPOSITIONS = RACINE / "tests" / "propositions"
BONNE = (PROPOSITIONS / "bonne.json").read_bytes()
SANS_FICHIER = {"trop_grande"}               # refus dont l'essai est fabriqué ici (un fichier de 1 Mo n'a rien à faire dans le dépôt)


def codes(octets, avant=BONNE):
    return {r.code for r in controle.controle(octets, avant)}


def variante(change, officielle=True):
    """Les codes de refus de la bonne proposition, une fois `change(liste, poids)` passé dessus."""
    d = json.loads(BONNE)
    change(d, d["poids"]["demo_basse"])
    try:
        liste_modeles.lis(json.dumps(d).encode(), officielle)
        return set()
    except liste_modeles.ListeRefusee as e:
        return {r.code for r in e.refus}


class Propositions(unittest.TestCase):
    def test_la_bonne_passe(self):
        self.assertEqual(codes(BONNE), set())

    def test_chaque_faute_est_refusee_pour_sa_raison(self):
        fautives = [p for p in sorted(PROPOSITIONS.glob("*.json")) if p.name != "bonne.json"]
        self.assertGreater(len(fautives), 10)
        for p in fautives:
            with self.subTest(p.stem):
                self.assertEqual(codes(p.read_bytes()), {p.stem})

    def test_trop_grande(self):
        self.assertEqual(codes(BONNE + b" " * liste_modeles.TAILLE_MAX), {"trop_grande"})

    def test_chaque_code_a_son_essai_et_son_explication(self):
        source = "".join((RACINE / f).read_text(encoding="utf-8") for f in ("liste_modeles.py", "controle.py"))
        connus = set(re.findall(r'(?:self\.non|_refuse|Refus)\(\s*"([a-z_]+)"', source)) | {"licence_absente"}
        essayes = {p.stem for p in PROPOSITIONS.glob("*.json")} - {"bonne"} | SANS_FICHIER
        self.assertEqual(connus, essayes)
        for doc in ("FORMAT.md", "FORMAT.en.md"):
            texte = (RACINE / doc).read_text(encoding="utf-8")
            self.assertEqual({c for c in connus if f"`{c}`" not in texte}, set(), doc)

    def test_la_commande_dit_la_raison_et_rend_1(self):
        def lance(nom):
            return subprocess.run([sys.executable, "controle.py", str(PROPOSITIONS / nom)], cwd=RACINE, capture_output=True, text=True)
        refusee = lance("licence_absente.json")
        self.assertEqual(refusee.returncode, 1)
        self.assertIn("[licence_absente] poids.demo_basse : aucune licence écrite par l'auteur", refusee.stdout)
        self.assertEqual(lance("bonne.json").returncode, 0)


    def test_une_separation_fautive_ne_cause_pas_un_second_refus(self):
        self.assertEqual(variante(lambda d, p: d["separations"]["demo_basse"].pop("nom")), {"champ_manquant"})


class Documentation(unittest.TestCase):
    def test_l_exemple_passe_et_les_valeurs_permises_y_sont(self):
        m = liste_modeles
        mots = {*m.PISTES, *m.RECETTES, *m.FAMILLES, *m.STATUTS, *m.PORTEES, *m.SUFFIXES}
        for groupe in [v for n, v in vars(m).items() if n.startswith("CHAMPS_")]:
            mots |= groupe[0] | groupe[1]
        for doc in ("FORMAT.md", "FORMAT.en.md"):
            texte = (RACINE / doc).read_text(encoding="utf-8")
            exemple = re.search(r"```json\n(.*?)```", texte, re.S)
            m.lis(exemple[1].encode(), officielle=True)
            self.assertEqual({x for x in mots if f"`{x}`" not in texte}, set(), doc)
            for limite in (m.TAILLE_MAX >> 20, m.PROFONDEUR_MAX, m.ENTREES_MAX, m.TEXTE_MAX):
                self.assertRegex(texte, rf"\b{limite}\b", doc)


class Gris(unittest.TestCase):
    GRIS = (PROPOSITIONS / "gris_nouveau.json").read_bytes()

    def test_un_gris_en_place_peut_changer_d_adresse_seulement(self):
        d = json.loads(self.GRIS)
        fichier = d["poids"]["demo_basse"]["fichiers"][1]
        fichier["url"] = "https://example.org/nouvelle/demo.ckpt"
        self.assertEqual(codes(json.dumps(d).encode(), self.GRIS), set())
        fichier["taille"] += 1                       # faux, il ferait échouer le téléchargement chez tout le monde
        self.assertEqual(codes(json.dumps(d).encode(), self.GRIS), {"gris_nouveau"})
        fichier["taille"] -= 1
        fichier["sha256"] = "d" * 64
        self.assertEqual(codes(json.dumps(d).encode(), self.GRIS), {"gris_nouveau"})


class Lecture(unittest.TestCase):
    def test_adresses_refusees(self):
        for url in ("http://example.org/a", "https://moi:secret@example.org/a", "https://127.0.0.1/a", "https://[::1]/a", "https://localhost/a",
                    "https://imprimante.local/a", "https://example.org:8443/a", "https://example.org/a b", "https://example.org:x/a",
                    "file:///etc/hosts", "https://2130706433/a", "https://0x7f.0.0.1/a", "https://example.org\\@autre.org/a", "", None, 3):
            with self.subTest(url):
                self.assertEqual(variante(lambda d, p, u=url: p["fichiers"][1].update(url=u)), {"adresse"})

    def test_chemins_refuses(self):
        for chemin in ("/etc/demo.ckpt", "a/../demo.ckpt", "a\\demo.ckpt", ".cache.ckpt", "a//demo.ckpt", "demo.ckpt\n", "demo.py", "demo.ckpt/", 3):
            with self.subTest(chemin):
                self.assertEqual(variante(lambda d, p, c=chemin: p["fichiers"][1].update(chemin=c)), {"chemin"})

    def test_vrai_n_est_pas_un_nombre(self):
        self.assertEqual(variante(lambda d, p: p["fichiers"][1].update(taille=True)), {"valeur"})
        self.assertEqual(variante(lambda d, p: d.update(format=True)), {"format_inconnu"})

    def test_texte_qui_trompe_l_oeil(self):
        self.assertEqual(variante(lambda d, p: p.update(nom="basse\u202egpj")), {"valeur"})

    def test_cle_ecrite_deux_fois(self):
        self.assertEqual(codes(BONNE.replace(b'"format": 1,', b'"format": 1, "format": 1,')), {"doublon"})

    def test_json_piege(self):
        for octets in (b"", b"\xff", b"[]", b"null", b'{"format": NaN}', b'{"format": ' + b"9" * 5000 + b"}"):
            with self.subTest(octets[:20]):
                self.assertEqual(codes(octets), {"illisible"})
        self.assertEqual(codes(b"[" * 200_000), {"trop_profonde"})

    def test_une_liste_piegee_ne_bloque_pas(self):
        debut = time.monotonic()
        codes(b'"' + b'\\"' * (liste_modeles.TAILLE_MAX // 2 - 1))
        self.assertLess(time.monotonic() - debut, 5)

    def test_crochets_dans_un_texte(self):
        self.assertEqual(variante(lambda d, p: p.update(nom="[[[[[[[[[[[[ \" {{{{{{{{{{")), set())

    def test_un_refus_tient_sur_une_ligne(self):
        d = json.loads(BONNE)
        d["a\n::error::piege\ud800"] = 1
        refus = controle.controle(json.dumps(d).encode())
        self.assertEqual([r.code for r in refus], ["champ_inconnu"])
        self.assertNotIn("\n", str(refus[0]))
        str(refus[0]).encode("utf-8")

    def test_n_importe_quelle_valeur_ne_fait_que_des_refus(self):
        """Chaque valeur de la liste remplacée tour à tour par une valeur d'un autre type : un refus, jamais une panne."""
        def endroits(x, chemin=()):
            for cle, v in (x.items() if isinstance(x, dict) else enumerate(x) if isinstance(x, list) else ()):
                yield (*chemin, cle)
                yield from endroits(v, (*chemin, cle))
        bonne = json.loads(BONNE)
        for chemin in endroits(bonne):
            for valeur in (None, True, -1, 1.5, "", [], {}, [[]], [{}], {"a": []}):
                d = copy.deepcopy(bonne)
                cible = d
                for c in chemin[:-1]:
                    cible = cible[c]
                cible[chemin[-1]] = valeur
                with self.subTest(chemin=chemin, valeur=valeur), self.assertRaises(liste_modeles.ListeRefusee):
                    liste_modeles.lis(json.dumps(d).encode(), officielle=True)


class SourceTierce(unittest.TestCase):
    """E17 : la même forme, sans les règles de la liste officielle."""

    def test_licence_et_statut_facultatifs(self):
        self.assertEqual(variante(lambda d, p: (p.pop("licence"), p.pop("statut")), officielle=False), set())

    def test_famille_inconnue_acceptee_mais_inutilisable(self):
        d = json.loads(BONNE)
        self.assertEqual(liste_modeles.utilisables(liste_modeles.lis(json.dumps(d).encode())), ["demo_basse"])
        d["poids"]["demo_basse"]["famille"] = "famille_a_moi"
        self.assertEqual(liste_modeles.utilisables(liste_modeles.lis(json.dumps(d).encode())), [])

    def test_adresse_empreinte_et_champs_restent_exiges(self):
        self.assertEqual(variante(lambda d, p: p["fichiers"][1].update(url="http://example.org/a"), False), {"adresse"})
        self.assertEqual(variante(lambda d, p: p["fichiers"][1].pop("sha256"), False), {"empreinte"})
        self.assertEqual(variante(lambda d, p: p.update(script="x"), False), {"champ_inconnu"})


if __name__ == "__main__":
    unittest.main()
