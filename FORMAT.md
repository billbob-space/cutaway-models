# List format, version 1

A single JSON file, in UTF-8. The official list and one you write yourself share the same format. Complete example, with an invented model:

```json
{
  "format": 1,
  "name": "Test list",
  "date": "2026-12-30",
  "separations": {
    "demo_bass": {
      "name": "Demo · bass",
      "recipe": "single",
      "weights": [
        "demo_bass"
      ],
      "uses": [
        {
          "stem": "bass",
          "outputs": [
            "bass"
          ]
        }
      ]
    }
  },
  "weights": {
    "demo_bass": {
      "name": "Demo · bass",
      "authors": [
        "Example Author"
      ],
      "family": "scnet",
      "status": "safe",
      "license": {
        "name": "MIT",
        "scope": "weights",
        "written_by": "Example Author",
        "evidence": "https://example.org/demo/licence",
        "checked_on": "2026-12-30"
      },
      "files": [
        {
          "path": "demo/demo.yaml",
          "url": "https://example.org/demo/demo.yaml",
          "sha256": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
          "size": 1500
        },
        {
          "path": "demo/demo.ckpt",
          "url": "https://example.org/demo/demo.ckpt",
          "sha256": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
          "size": 42000000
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
| `name` | Name of the source, shown in the app |
| `date` | Date of the list, YYYY-MM-DD |
| `separations` | What the app offers, by identifier |
| `weights` | The models (weights) those separations use, by identifier |

An identifier has only unaccented lowercase letters, digits and `_` (64 characters at most). Keep it from one version to the next: the app uses it to recognize the model.

## A separation
| Field | Content |
|---|---|
| `name` | Name shown in the menu |
| `recipe` | Recipe. `single`: one model, used directly. `average`: the average of the results of at least two models. The app knows no other |
| `weights` | Identifiers of the models used |
| `uses` | For each instrument: `stem` (`guitars`, `drums`, `bass`, `vocals` or `other`) and `outputs`, the name or names the model's configuration gives to that instrument |

## A model (`weights`)
| Field | Content | Official list | Your list |
|---|---|---|---|
| `name` | Name of the model | required | required |
| `authors` | Names of the authors | required | required |
| `family` | Family: `bs_roformer`, `mel_band_roformer`, `scnet`, `mdx23c`, `bs_conformer` or `scnet_roformer` | one of these | another one is accepted, but the app will not use it |
| `status` | `safe`: the author wrote a license for the weights. `gray`: it is incomplete | required | optional |
| `license` | See below | required | optional: the app says that the source gives no license |
| `caveat` | What the license lacks, in French (`fr`) and English (`en`) | required if `gray` | optional |
| `files` | Files, see below | required | required |

### `license`
| Field | Content |
|---|---|
| `name` | `MIT`, `CC BY 4.0`… |
| `scope` | What the license covers: `weights`, `original_model` (the model this one comes from) or `code`. `safe` requires `weights` |
| `written_by` | Who wrote it. `safe` requires one of the `authors` |
| `evidence` | Proof: the address where it can be read |
| `checked_on` | The day someone read it at that address, YYYY-MM-DD |
| `quote` | Optional: the author's exact words |

### `files`
| Field | Content |
|---|---|
| `path` | Where the app stores the file, inside its own folder. It does not change when the address does. Types allowed: `.ckpt`, `.pth`, `.bin`, `.safetensors`, `.yaml` |
| `url` | `https` address of a public site, with no password or port |
| `sha256` | Checksum of the file, 64 lowercase hexadecimal digits (`shasum -a 256 file`) |
| `size` | Exact number of bytes |

## Limits
At most 1 MiB for the list, 8 levels of objects and arrays, 500 separations, 500 models, 20 files per model, 600 characters per text.
An unknown field makes the list refused: a new field needs a new version of the format, in another file. Older versions of the app thus keep theirs.

The list holds data only. The app also refuses a model file that contains code.

## Refusals
| Code | What is wrong |
|---|---|
| `bad_url` | Address not in `https`, or not leading to a public site |
| `unknown_field` | Field that does not exist in this format |
| `missing_field` | Required field missing |
| `bad_path` | `path` absolute, containing `..`, or of a file type not allowed |
| `duplicate` | Same identifier, file, address or checksum twice |
| `bad_checksum` | SHA-256 checksum missing or badly written |
| `unknown_family` | Family the app cannot run (official list) |
| `unknown_format` | `format` is not `1` |
| `new_gray` | New `gray` model, or `gray` model changed in anything but the address of its files (official list) |
| `unreadable` | Not valid JSON in UTF-8 |
| `missing_license` | No license, or one without an author, proof or date (official list) |
| `license_not_for_weights` | `safe` model whose license does not cover the weights (official list) |
| `license_not_by_author` | `safe` model whose license was written by someone other than its authors (official list) |
| `unknown_weights` | Separation using a model that is not described |
| `unused_weights` | Model that no separation uses (official list) |
| `too_large` | List, or number of entries, beyond the limits |
| `too_deep` | Too many nested objects and arrays |
| `bad_value` | Value of the wrong type, not among those allowed, or text with invisible characters |
