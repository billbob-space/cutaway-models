# List format, version 1

*[Français](FORMAT.md)*

A single JSON file, in UTF-8. The official list and one you write yourself share the same format. Field names are in French. Complete example, with an invented model:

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

## The list
| Field | Content |
|---|---|
| `format` | `1` |
| `nom` | Name of the source, shown in the app |
| `date` | Date of the list, YYYY-MM-DD |
| `separations` | What the app offers, by identifier |
| `poids` | The models (weights) those separations use, by identifier |

An identifier has only unaccented lowercase letters, digits and `_` (64 characters at most). Keep it from one version to the next: the app uses it to recognise the model.

## A separation
| Field | Content |
|---|---|
| `nom` | Name shown in the menu |
| `recette` | Recipe. `seul`: one model, used directly. `moyenne`: the average of the results of at least two models. The app knows no other |
| `poids` | Identifiers of the models used |
| `usages` | For each instrument: `piste` (`guitares` guitars, `batterie` drums, `basse` bass, `voix` vocals or `autres` other) and `sorties`, the name or names the model's configuration gives to that instrument |

## A model (`poids`)
| Field | Content | Official list | Your list |
|---|---|---|---|
| `nom` | Name of the model | required | required |
| `auteurs` | Names of the authors | required | required |
| `famille` | Family: `bs_roformer`, `mel_band_roformer`, `scnet`, `mdx23c`, `bs_conformer` or `scnet_roformer` | one of these | another one is accepted, but the app will not use it |
| `statut` | `sur` (safe): the author wrote a licence for the weights. `gris` (grey): it is incomplete | required | optional |
| `licence` | See below | required | optional: the app says that the source gives no licence |
| `reserve` | What the licence lacks, in French (`fr`) and English (`en`) | required if `gris` | optional |
| `fichiers` | Files, see below | required | required |

### `licence`
| Field | Content |
|---|---|
| `nom` | `MIT`, `CC BY 4.0`… |
| `portee` | What the licence covers: `poids` (the weights), `modele_origine` (the model this one comes from) or `code`. `sur` requires `poids` |
| `ecrite_par` | Who wrote it. `sur` requires one of the `auteurs` |
| `preuve` | Proof: the address where it can be read |
| `relevee_le` | The day someone read it at that address, YYYY-MM-DD |
| `citation` | Optional: the author's exact words |

### `fichiers`
| Field | Content |
|---|---|
| `chemin` | Where the app stores the file, inside its own folder. It does not change when the address does. Types allowed: `.ckpt`, `.pth`, `.bin`, `.safetensors`, `.yaml` |
| `url` | `https` address of a public site, with no password or port |
| `sha256` | Checksum of the file, 64 lowercase hexadecimal digits (`shasum -a 256 file`) |
| `taille` | Exact number of bytes |

## Limits
At most 1 MiB for the list, 8 levels of objects and arrays, 500 separations, 500 models, 20 files per model, 600 characters per text.
An unknown field makes the list refused: a new field needs a new version of the format, in another file. Older versions of the app thus keep theirs.

The list holds data only. The app also refuses a model file that contains code.

## Refusals
| Code | What is wrong |
|---|---|
| `adresse` | Address not in `https`, or not leading to a public site |
| `champ_inconnu` | Field that does not exist in this format |
| `champ_manquant` | Required field missing |
| `chemin` | `chemin` absolute, containing `..`, or of a file type not allowed |
| `doublon` | Same identifier, file, address or checksum twice |
| `empreinte` | SHA-256 checksum missing or badly written |
| `famille_inconnue` | Family the app cannot run (official list) |
| `format_inconnu` | `format` is not `1` |
| `gris_nouveau` | New `gris` model, or `gris` model changed in anything but the address of its files (official list) |
| `illisible` | Not valid JSON in UTF-8 |
| `licence_absente` | No licence, or one without an author, proof or date (official list) |
| `licence_hors_poids` | `sur` model whose licence does not cover the weights (official list) |
| `licence_pas_de_l_auteur` | `sur` model whose licence was written by someone other than its authors (official list) |
| `poids_inconnu` | Separation using a model that is not described |
| `poids_inutile` | Model that no separation uses (official list) |
| `trop_grande` | List, or number of entries, beyond the limits |
| `trop_profonde` | Too many nested objects and arrays |
| `valeur` | Value of the wrong type, not among those allowed, or text with invisible characters |
