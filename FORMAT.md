# Format de la liste, version 1

*[English](FORMAT.en.md)*

Un seul fichier JSON, en UTF-8. La liste officielle et celle que tu écris toi-même ont le même format. Exemple complet, avec un modèle inventé :

```json
{
  "format": 1,
  "nom": "Liste d'essai",
  "date": "2026-12-30",
  "separations": {
    "demo_basse": {
      "nom": "Démo · basse",
      "recette": "seul",
      "poids": [
        "demo_basse"
      ],
      "usages": [
        {
          "piste": "basse",
          "sorties": [
            "bass"
          ]
        }
      ]
    }
  },
  "poids": {
    "demo_basse": {
      "nom": "Démo · basse",
      "auteurs": [
        "Autrice Exemple"
      ],
      "famille": "scnet",
      "statut": "sur",
      "licence": {
        "nom": "MIT",
        "portee": "poids",
        "ecrite_par": "Autrice Exemple",
        "preuve": "https://example.org/demo/licence",
        "relevee_le": "2026-12-30"
      },
      "fichiers": [
        {
          "chemin": "demo/demo.yaml",
          "url": "https://example.org/demo/demo.yaml",
          "sha256": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
          "taille": 1500
        },
        {
          "chemin": "demo/demo.ckpt",
          "url": "https://example.org/demo/demo.ckpt",
          "sha256": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
          "taille": 42000000
        }
      ]
    }
  }
}
```

## La liste
| Champ | Contenu |
|---|---|
| `format` | `1` |
| `nom` | Le nom de la source, montré dans l'app |
| `date` | Date de la liste, AAAA-MM-JJ |
| `separations` | Ce que l'app propose, par identifiant |
| `poids` | Les modèles que ces séparations emploient, par identifiant |

Un identifiant n'a que des minuscules sans accent, des chiffres et `_` (64 signes au plus). Garde-le d'une version à l'autre : l'app s'en sert pour reconnaître le modèle.

## Une séparation
| Champ | Contenu |
|---|---|
| `nom` | Le nom montré dans le menu |
| `recette` | `seul` : un poids, employé directement. `moyenne` : la moyenne du résultat d'au moins deux poids. L'app n'en connaît pas d'autre |
| `poids` | Identifiants des poids employés |
| `usages` | Pour chaque instrument : `piste` (`guitares`, `batterie`, `basse`, `voix` ou `autres`) et `sorties`, le ou les noms que la configuration du modèle donne à cet instrument |

## Un poids
| Champ | Contenu | Liste officielle | Ta liste |
|---|---|---|---|
| `nom` | Nom du modèle | exigé | exigé |
| `auteurs` | Les noms des auteurs | exigé | exigé |
| `famille` | `bs_roformer`, `mel_band_roformer`, `scnet`, `mdx23c`, `bs_conformer` ou `scnet_roformer` | l'une de celles-ci | une autre est acceptée, mais l'app ne s'en servira pas |
| `statut` | `sur` : l'auteur a écrit une licence pour les poids. `gris` : elle est incomplète | exigé | facultatif |
| `licence` | Voir plus bas | exigé | facultatif : l'app écrit « Licence non précisée par la source » |
| `reserve` | Ce qui manque à la licence, en français (`fr`) et en anglais (`en`) | exigé si `gris` | facultatif |
| `fichiers` | Voir plus bas | exigé | exigé |

### `licence`
| Champ | Contenu |
|---|---|
| `nom` | `MIT`, `CC BY 4.0`… |
| `portee` | Ce que la licence couvre : `poids`, `modele_origine` (le modèle dont celui-ci est tiré) ou `code`. `sur` exige `poids` |
| `ecrite_par` | Qui l'a écrite. `sur` exige l'un des `auteurs` |
| `preuve` | L'adresse où on peut la lire |
| `relevee_le` | Le jour où quelqu'un l'a lue à cette adresse, AAAA-MM-JJ |
| `citation` | Facultatif : les mots exacts de l'auteur |

### `fichiers`
| Champ | Contenu |
|---|---|
| `chemin` | Où l'app range le fichier, dans son propre dossier. Il ne change pas quand l'adresse change. Types permis : `.ckpt`, `.pth`, `.bin`, `.safetensors`, `.yaml` |
| `url` | Adresse `https` d'un site public, sans mot de passe ni port |
| `sha256` | Empreinte du fichier, 64 chiffres hexadécimaux en minuscules (`shasum -a 256 fichier`) |
| `taille` | Nombre exact d'octets |

## Limites
Au plus 1 Mio pour la liste, 8 niveaux d'objets et de tableaux, 500 séparations, 500 poids, 20 fichiers par poids, 600 caractères par texte.
Un champ inconnu fait refuser la liste : un nouveau champ demande une nouvelle version du format, dans un autre fichier. Les anciennes versions de l'app gardent ainsi le leur.

La liste ne contient que des données. L'app refuse aussi un fichier de modèle qui contient du code.

## Refus
| Code | Ce qui ne va pas |
|---|---|
| `adresse` | Adresse qui n'est pas en `https`, ou qui ne mène pas à un site public |
| `champ_inconnu` | Champ qui n'existe pas dans ce format |
| `champ_manquant` | Champ exigé et absent |
| `chemin` | `chemin` absolu, avec `..`, ou d'un type de fichier non permis |
| `doublon` | Même identifiant, même fichier, même adresse ou même empreinte deux fois |
| `empreinte` | Empreinte SHA-256 absente ou mal écrite |
| `famille_inconnue` | Famille que l'app ne sait pas faire tourner (liste officielle) |
| `format_inconnu` | `format` n'est pas `1` |
| `gris_nouveau` | Nouveau modèle `gris`, ou modèle `gris` changé autrement que par l'adresse de ses fichiers (liste officielle) |
| `illisible` | Pas du JSON valide en UTF-8 |
| `licence_absente` | Pas de licence, ou licence sans auteur, sans preuve ou sans date (liste officielle) |
| `licence_hors_poids` | Modèle `sur` dont la licence ne couvre pas les poids (liste officielle) |
| `licence_pas_de_l_auteur` | Modèle `sur` dont la licence est écrite par quelqu'un d'autre que ses auteurs (liste officielle) |
| `poids_inconnu` | Séparation qui emploie un poids non décrit |
| `poids_inutile` | Poids qu'aucune séparation n'emploie (liste officielle) |
| `trop_grande` | Liste, ou nombre d'entrées, au-delà des limites |
| `trop_profonde` | Trop d'objets et de tableaux imbriqués |
| `valeur` | Valeur d'un mauvais type, hors des valeurs permises, ou texte avec des signes invisibles |
