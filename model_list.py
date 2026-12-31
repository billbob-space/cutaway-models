"""Reads and verifies a list of separation models (format: FORMAT.md). Standard library only.

Two levels, one code path:
- `read(data)`: the shape, for any list, including a third party's. The license and the status may be missing, and an unknown family
  is allowed (`usable` tells which separations the app can run).
- `read(data, official=True)`: the shape, plus the rules of the official list (license written by the author with its evidence, known family).

A list holds data only: nothing in it is executed, and no address is opened here. Any refusal raises `ListRefused`, whose `refusals` give
every reason: a stable code (explained in FORMAT.md) and a sentence saying where the fault is."""
from __future__ import annotations

import ipaddress
import json
import re
import unicodedata
from datetime import date
from typing import NamedTuple
from urllib.parse import urlsplit

FORMAT = 1
MAX_BYTES = 1 << 20               # the whole list: the app stops receiving beyond this
MAX_DEPTH = 8                     # the official list uses 6
MAX_ENTRIES = 500                 # weights, or separations
MAX_FILE = 20 * 10**9             # bytes of one model file
MAX_TEXT = 600

STEMS = ("guitars", "drums", "bass", "vocals", "other")
RECIPES = ("single", "average")
FAMILIES = ("bs_roformer", "mel_band_roformer", "scnet", "mdx23c", "bs_conformer", "scnet_roformer")
STATUSES = ("safe", "gray")
SCOPES = ("weights", "original_model", "code")

IDENTIFIER = re.compile(r"[a-z0-9][a-z0-9_]{0,63}")
SHA256 = re.compile(r"[0-9a-f]{64}")
SEGMENT = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}")
WEIGHT_SUFFIXES = (".ckpt", ".pth", ".bin", ".safetensors")
SUFFIXES = (*WEIGHT_SUFFIXES, ".yaml")

# fields of each object: (required, optional)
FIELDS_LIST = ({"format", "name", "date", "separations", "weights"}, set())
FIELDS_SEPARATION = ({"name", "recipe", "weights", "uses"}, set())
FIELDS_USE = ({"stem", "outputs"}, set())
FIELDS_WEIGHTS = ({"name", "authors", "family", "files"}, {"status", "license", "caveat"})
FIELDS_LICENSE = ({"name", "scope", "written_by", "evidence", "checked_on"}, {"quote"})
FIELDS_CAVEAT = ({"fr", "en"}, set())
FIELDS_FILE = ({"path", "url", "sha256", "size"}, set())


class Refusal(NamedTuple):
    code: str
    where: str
    message: str

    def __str__(self) -> str:
        return f"[{self.code}] {self.where}: {self.message}"


class ListRefused(ValueError):
    def __init__(self, refusals: list[Refusal]):
        super().__init__("\n".join(map(str, refusals)))
        self.refusals = refusals


def read(data: bytes, official: bool = False) -> dict:
    """The verified list, or `ListRefused`."""
    models = decode(data)
    refusals = _Verification(official).check_list(models)
    if refusals:
        raise ListRefused(refusals)
    return models


def usable(models: dict) -> list[str]:
    """Identifiers of the separations of a verified list for which the app knows the family of every model."""
    return [i for i, s in models["separations"].items() if all(models["weights"][w]["family"] in FAMILIES for w in s["weights"])]


def decode(data: bytes) -> dict:
    """From the received text to a dictionary, without verifying its content. Size, then depth, are looked at before parsing."""
    if len(data) > MAX_BYTES:
        raise _refuse("too_large", f"the list is over {MAX_BYTES} bytes")
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        raise _refuse("unreadable", "the list is not UTF-8 text") from None
    if _depth(text) > MAX_DEPTH:
        raise _refuse("too_deep", f"more than {MAX_DEPTH} levels of objects and arrays")
    try:
        raw = json.loads(text, object_pairs_hook=_no_duplicate, parse_constant=_constant)
    except ListRefused:
        raise
    except ValueError as e:                   # JSONDecodeError, and an integer with thousands of digits
        raise _refuse("unreadable", f"this is not valid JSON ({e})") from None
    if not isinstance(raw, dict):
        raise _refuse("unreadable", "the list must be a JSON object")
    return raw


def _refuse(code: str, message: str) -> ListRefused:
    return ListRefused([Refusal(code, "list", _printable(message))])


def _printable(text: str) -> str:
    """A refusal quotes the list: without its control characters, it stays on one line and cannot drive a log."""
    return "".join("?" if unicodedata.category(c)[0] == "C" else c for c in text)


def _depth(text: str) -> int:
    """The largest number of brackets and braces open at once, outside strings."""
    level = deepest = 0
    in_string = False
    for sign in re.findall(r'\\.|["\[\]{}]', text, flags=re.S):       # a single pass: a hostile list does not slow it down
        if sign == '"':
            in_string = not in_string
        elif in_string:
            continue
        elif sign in "[{":
            level += 1
            deepest = max(deepest, level)
        elif sign in "]}":
            level -= 1
    return deepest


def _no_duplicate(pairs: list[tuple[str, object]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise _refuse("duplicate", f"\"{key[:80]}\" is written twice in the same object")
        result[key] = value
    return result


def _constant(name: str):
    raise _refuse("unreadable", f"{name} is not an allowed number")


class _Verification:
    """Walks the list and keeps every refusal, so that a proposal can be fixed in one go."""

    def __init__(self, official: bool):
        self.official = official
        self.refusals: list[Refusal] = []

    def no(self, code: str, where: str, message: str) -> None:
        self.refusals.append(Refusal(code, _printable(where), _printable(message)))

    # --- the list

    def check_list(self, d: dict) -> list[Refusal]:
        if type(d.get("format")) is not int or d["format"] != FORMAT:
            # a later version may have other fields: say nothing about the rest
            self.no("unknown_format", "list", f"\"format\" must be {FORMAT}")
            return self.refusals
        if self.fields(d, FIELDS_LIST, "list"):
            self.text(d["name"], "list.name")
            self.day(d["date"], "list.date")
            weights = self.entries(d["weights"], "weights", self.weights)
            separations = self.entries(d["separations"], "separations", self.separation)
            self.links(separations, d)
            self.duplicate_files(weights)
        return self.refusals

    def entries(self, d, where: str, verify) -> dict:
        """Verifies each entry; returns those whose fields are in order, for the cross-checks."""
        if not isinstance(d, dict) or not d:
            self.no("bad_value", where, "an object with at least one entry is expected")
            return {}
        if len(d) > MAX_ENTRIES:
            self.no("too_large", where, f"more than {MAX_ENTRIES} entries")
            return {}
        sound = {}
        for ident, entry in d.items():
            here = f"{where}.{ident[:64]}"
            if not IDENTIFIER.fullmatch(ident):
                self.no("bad_value", here, "an identifier has only unaccented lowercase letters, digits and \"_\"")
            if verify(entry, here):
                sound[ident] = entry
        return sound

    # --- a separation

    def separation(self, s, where: str) -> bool:
        if not self.fields(s, FIELDS_SEPARATION, where):
            return False
        self.text(s["name"], f"{where}.name")
        self.choice(s["recipe"], RECIPES, f"{where}.recipe")
        if not self.texts(s["weights"], f"{where}.weights"):
            return False
        if s["recipe"] == "single" and len(s["weights"]) != 1:
            self.no("bad_value", f"{where}.weights", "the \"single\" recipe uses exactly one model")
        if s["recipe"] == "average" and len(s["weights"]) < 2:
            self.no("bad_value", f"{where}.weights", "the \"average\" recipe uses at least two models")
        if not isinstance(s["uses"], list) or not s["uses"]:
            self.no("bad_value", f"{where}.uses", "at least one use is expected")
            return True
        stems = []
        for n, u in enumerate(s["uses"]):
            here = f"{where}.uses[{n}]"
            if not self.fields(u, FIELDS_USE, here):
                continue
            if self.choice(u["stem"], STEMS, f"{here}.stem"):
                if u["stem"] in stems:
                    self.no("duplicate", here, f"the stem \"{u['stem']}\" is already given")
                stems.append(u["stem"])
            self.texts(u["outputs"], f"{here}.outputs")
        return True

    def links(self, separations: dict, d: dict) -> None:
        """Weights are looked up in the raw list: a badly written entry already has its refusal and does not cause a second one elsewhere."""
        weights = d["weights"] if isinstance(d["weights"], dict) else {}
        for ident, s in separations.items():
            for w in s["weights"]:
                if w not in weights:
                    self.no("unknown_weights", f"separations.{ident}", f"\"{w}\" is not described in \"weights\"")
        if self.official and isinstance(d["separations"], dict) and len(separations) == len(d["separations"]):
            for w in sorted(weights.keys() - {w for s in separations.values() for w in s["weights"]}):
                self.no("unused_weights", f"weights.{w}", "no separation uses it: say what it is for in \"separations\"")

    # --- a model

    def weights(self, p, where: str) -> bool:
        if not self.fields(p, FIELDS_WEIGHTS, where):
            return False
        self.text(p["name"], f"{where}.name")
        authors = p["authors"] if self.texts(p["authors"], f"{where}.authors") else []
        self.text(p["family"], f"{where}.family")
        if self.official and p["family"] not in FAMILIES:
            self.no("unknown_family", f"{where}.family", f"families the app can run: {', '.join(FAMILIES)}")
        if "status" in p:
            self.choice(p["status"], STATUSES, f"{where}.status")
        elif self.official:
            self.no("missing_field", where, "\"status\" is missing (\"safe\" or \"gray\")")
        if "license" in p:
            self.license(p["license"], p.get("status"), authors, f"{where}.license")
        elif self.official:
            self.no("missing_license", where, "no license written by the author: the proposal cannot be accepted")
        if "caveat" in p:
            if self.fields(p["caveat"], FIELDS_CAVEAT, f"{where}.caveat"):
                self.text(p["caveat"]["fr"], f"{where}.caveat.fr")
                self.text(p["caveat"]["en"], f"{where}.caveat.en")
        elif self.official and p.get("status") == "gray":
            self.no("missing_field", where, "a \"gray\" model says why in \"caveat\"")
        return self.files(p["files"], f"{where}.files")

    def license(self, lic, status, authors: list, where: str) -> None:
        if not self.fields(lic, FIELDS_LICENSE, where, missing="missing_license" if self.official else "missing_field"):
            return
        self.text(lic["name"], f"{where}.name")
        self.text(lic["written_by"], f"{where}.written_by")
        self.day(lic["checked_on"], f"{where}.checked_on")
        self.address(lic["evidence"], f"{where}.evidence")
        if "quote" in lic:
            self.text(lic["quote"], f"{where}.quote")
        self.choice(lic["scope"], SCOPES, f"{where}.scope")
        if self.official and status == "safe":
            if lic["scope"] != "weights":
                self.no("license_not_for_weights", where, "\"safe\" requires a license that covers the weights, not only the code")
            if lic["written_by"] not in authors:
                self.no("license_not_by_author", where, "\"written_by\" must be one of the model's \"authors\"")

    def files(self, files, where: str) -> bool:
        if not isinstance(files, list) or not 1 <= len(files) <= 20:
            self.no("bad_value", where, "1 to 20 files are expected")
            return False
        sound = [self.file(f, f"{where}[{n}]") for n, f in enumerate(files)]
        if all(sound) and not any(f["path"].endswith(WEIGHT_SUFFIXES) for f in files):
            self.no("bad_value", where, f"no weights file ({', '.join(WEIGHT_SUFFIXES)})")
        return all(sound)

    def file(self, f, where: str) -> bool:
        before = len(self.refusals)
        if isinstance(f, dict) and "sha256" not in f:
            self.no("bad_checksum", where, "the SHA-256 checksum is missing")
            f = {**f, "sha256": "0" * 64}         # the rest of the file is verified all the same
        if not self.fields(f, FIELDS_FILE, where):
            return False
        path = f["path"]
        if not isinstance(path, str) or not all(SEGMENT.fullmatch(s) for s in path.split("/")) or path.count("/") > 3:
            self.no("bad_path", f"{where}.path", "a simple relative path is expected, without \"..\", spaces or accents")
        elif not path.endswith(SUFFIXES):
            self.no("bad_path", f"{where}.path", f"allowed file types: {', '.join(SUFFIXES)}")
        self.address(f["url"], f"{where}.url")
        if not isinstance(f["sha256"], str) or not SHA256.fullmatch(f["sha256"]):
            self.no("bad_checksum", f"{where}.sha256", "64 lowercase hexadecimal digits are expected")
        if type(f["size"]) is not int or not 0 < f["size"] <= MAX_FILE:
            self.no("bad_value", f"{where}.size", f"a whole number of bytes is expected, from 1 to {MAX_FILE}")
        return len(self.refusals) == before

    def duplicate_files(self, weights: dict) -> None:
        seen: dict[tuple[str, str], str] = {}
        for ident, p in weights.items():
            for f in p["files"]:
                keys = [("path", f["path"].lower())]            # a Mac disk does not tell upper case from lower case
                if f["path"].endswith(WEIGHT_SUFFIXES):         # two models may share the same configuration
                    keys += [("url", f["url"]), ("sha256", f["sha256"])]
                for key in keys:
                    if key in seen:
                        self.no("duplicate", f"weights.{ident}", f"same \"{key[0]}\" as in \"{seen[key]}\": {key[1][:120]}")
                    seen.setdefault(key, ident)

    # --- plain values

    def fields(self, d, expected: tuple[set, set], where: str, missing: str = "missing_field") -> bool:
        required, optional = expected
        if not isinstance(d, dict):
            self.no("bad_value", where, "an object is expected")
            return False
        for c in sorted(d.keys() - required - optional):
            self.no("unknown_field", where, f"\"{c[:80]}\" does not exist in this format")
        absent = sorted(required - d.keys())
        for c in absent:
            self.no(missing, where, f"\"{c}\" is missing")
        return not absent

    def text(self, v, where: str) -> bool:
        # C* categories: control characters, and invisible marks that flip or hide text on screen
        good = isinstance(v, str) and v.strip() and len(v) <= MAX_TEXT and not any(unicodedata.category(c)[0] == "C" for c in v)
        if not good:
            self.no("bad_value", where, f"a one-line text is expected, from 1 to {MAX_TEXT} characters")
        return bool(good)

    def texts(self, v, where: str) -> bool:
        if not isinstance(v, list) or not 1 <= len(v) <= 60:
            self.no("bad_value", where, "a list of 1 to 60 texts is expected")
            return False
        if not all([self.text(x, f"{where}[{n}]") for n, x in enumerate(v)]):
            return False
        if len(set(v)) != len(v):
            self.no("duplicate", where, "the same value is there twice")
        return True

    def choice(self, v, allowed: tuple, where: str) -> bool:
        if not isinstance(v, str) or v not in allowed:
            self.no("bad_value", where, f"allowed values: {', '.join(allowed)}")
            return False
        return True

    def day(self, v, where: str) -> None:
        try:
            good = isinstance(v, str) and date.fromisoformat(v).isoformat() == v
        except ValueError:
            good = False
        if not good:
            self.no("bad_value", where, "a YYYY-MM-DD date is expected")

    def address(self, v, where: str) -> None:
        reason = _address_fault(v)
        if reason:
            self.no("bad_url", where, reason)


def _address_fault(v) -> str | None:
    """Why this address is refused, None if it is good. A public name only: a list cannot make the app query the Mac itself, nor the
    home network."""
    if not isinstance(v, str) or len(v) > 2000 or not re.fullmatch(r"[!-~]+", v) or re.search(r'[\\"<>]', v):
        return "an address without spaces or accents is expected"
    try:
        u = urlsplit(v)
        host, port = u.hostname or "", u.port
    except ValueError:
        return "this address is badly written"
    if u.scheme != "https":
        return "the address must start with https://"
    if u.username is not None or port not in (None, 443):
        return "no user name, password or port in an address"
    try:
        ipaddress.ip_address(host)
        return "a site name is expected, not an IP address"
    except ValueError:
        pass
    if not re.fullmatch(r"([a-z0-9]([a-z0-9-]*[a-z0-9])?\.)+[a-z][a-z0-9-]*[a-z0-9]", host) or host.endswith((".local", ".localhost", ".internal")):
        return "the name of a public site is expected"
    return None
