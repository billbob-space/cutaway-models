"""Tests of the check. `proposals/<code>.json` is a faulty proposal, one fault per file; its name is the code of the expected refusal.
`valid.json` is the same one without the fault. The models are invented. Usage: python3 -m unittest discover -s tests"""
import copy
import json
import re
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
import check  # noqa: E402
import model_list  # noqa: E402

PROPOSALS = ROOT / "tests" / "proposals"
VALID = (PROPOSALS / "valid.json").read_bytes()
MADE_HERE = {"too_large"}               # refusal whose test is made here (a 1 MB file does not belong in the repository)


def codes(data, before=VALID):
    return {r.code for r in check.check(data, before)}


def variant(change, official=True):
    """Refusal codes of the valid proposal, once `change(list, model)` has been applied."""
    d = json.loads(VALID)
    change(d, d["weights"]["demo_bass"])
    try:
        model_list.read(json.dumps(d).encode(), official)
        return set()
    except model_list.ListRefused as e:
        return {r.code for r in e.refusals}


class Proposals(unittest.TestCase):
    def test_the_valid_one_passes(self):
        self.assertEqual(codes(VALID), set())

    def test_each_fault_is_refused_for_its_reason(self):
        faulty = [p for p in sorted(PROPOSALS.glob("*.json")) if p.name != "valid.json"]
        self.assertGreater(len(faulty), 10)
        for p in faulty:
            with self.subTest(p.stem):
                self.assertEqual(codes(p.read_bytes()), {p.stem})

    def test_too_large(self):
        self.assertEqual(codes(VALID + b" " * model_list.MAX_BYTES), {"too_large"})

    def test_each_code_has_its_test_and_its_explanation(self):
        source = "".join((ROOT / f).read_text(encoding="utf-8") for f in ("model_list.py", "check.py"))
        known = set(re.findall(r'(?:self\.no|_refuse|Refusal)\(\s*"([a-z_]+)"', source)) | {"missing_license"}
        tested = {p.stem for p in PROPOSALS.glob("*.json")} - {"valid"} | MADE_HERE
        self.assertEqual(known, tested)
        text = (ROOT / "FORMAT.md").read_text(encoding="utf-8")
        self.assertEqual({c for c in known if f"`{c}`" not in text}, set())

    def test_the_command_says_why_and_returns_1(self):
        def run(name):
            return subprocess.run([sys.executable, "check.py", str(PROPOSALS / name)], cwd=ROOT, capture_output=True, text=True)
        refused = run("missing_license.json")
        self.assertEqual(refused.returncode, 1)
        self.assertIn("[missing_license] weights.demo_bass: no license written by the author", refused.stdout)
        self.assertEqual(run("valid.json").returncode, 0)


    def test_a_faulty_separation_does_not_cause_a_second_refusal(self):
        self.assertEqual(variant(lambda d, p: d["separations"]["demo_bass"].pop("name")), {"missing_field"})


class Documentation(unittest.TestCase):
    def test_the_example_passes_and_allowed_values_are_listed(self):
        m = model_list
        words = {*m.STEMS, *m.RECIPES, *m.FAMILIES, *m.STATUSES, *m.SCOPES, *m.SUFFIXES}
        for group in [v for n, v in vars(m).items() if n.startswith("FIELDS_")]:
            words |= group[0] | group[1]
        text = (ROOT / "FORMAT.md").read_text(encoding="utf-8")
        m.read(re.search(r"```json\n(.*?)```", text, re.S)[1].encode(), official=True)
        self.assertEqual({x for x in words if f"`{x}`" not in text}, set())
        for limit in (m.MAX_BYTES >> 20, m.MAX_DEPTH, m.MAX_ENTRIES, m.MAX_TEXT):
            self.assertRegex(text, rf"\b{limit}\b")


class Gray(unittest.TestCase):
    GRAY = (PROPOSALS / "new_gray.json").read_bytes()

    def test_a_gray_model_in_place_can_only_change_address(self):
        d = json.loads(self.GRAY)
        file = d["weights"]["demo_bass"]["files"][1]
        file["url"] = "https://example.org/new/demo.ckpt"
        self.assertEqual(codes(json.dumps(d).encode(), self.GRAY), set())
        file["size"] += 1                       # wrong, it would break the download for everyone
        self.assertEqual(codes(json.dumps(d).encode(), self.GRAY), {"new_gray"})
        file["size"] -= 1
        file["sha256"] = "d" * 64
        self.assertEqual(codes(json.dumps(d).encode(), self.GRAY), {"new_gray"})


class Reading(unittest.TestCase):
    def test_refused_addresses(self):
        for url in ("http://example.org/a", "https://me:secret@example.org/a", "https://127.0.0.1/a", "https://[::1]/a", "https://localhost/a",
                    "https://printer.local/a", "https://example.org:8443/a", "https://example.org/a b", "https://example.org:x/a",
                    "file:///etc/hosts", "https://2130706433/a", "https://0x7f.0.0.1/a", "https://example.org\\@other.org/a", "", None, 3):
            with self.subTest(url):
                self.assertEqual(variant(lambda d, p, u=url: p["files"][1].update(url=u)), {"bad_url"})

    def test_refused_paths(self):
        for path in ("/etc/demo.ckpt", "a/../demo.ckpt", "a\\demo.ckpt", ".cache.ckpt", "a//demo.ckpt", "demo.ckpt\n", "demo.py", "demo.ckpt/", 3):
            with self.subTest(path):
                self.assertEqual(variant(lambda d, p, c=path: p["files"][1].update(path=c)), {"bad_path"})

    def test_true_is_not_a_number(self):
        self.assertEqual(variant(lambda d, p: p["files"][1].update(size=True)), {"bad_value"})
        self.assertEqual(variant(lambda d, p: d.update(format=True)), {"unknown_format"})

    def test_text_that_deceives_the_eye(self):
        self.assertEqual(variant(lambda d, p: p.update(name="bass\u202egpj")), {"bad_value"})

    def test_key_written_twice(self):
        self.assertEqual(codes(VALID.replace(b'"format": 1,', b'"format": 1, "format": 1,')), {"duplicate"})

    def test_hostile_json(self):
        for data in (b"", b"\xff", b"[]", b"null", b'{"format": NaN}', b'{"format": ' + b"9" * 5000 + b"}"):
            with self.subTest(data[:20]):
                self.assertEqual(codes(data), {"unreadable"})
        self.assertEqual(codes(b"[" * 200_000), {"too_deep"})

    def test_a_hostile_list_does_not_block(self):
        start = time.monotonic()
        codes(b'"' + b'\\"' * (model_list.MAX_BYTES // 2 - 1))
        self.assertLess(time.monotonic() - start, 5)

    def test_brackets_inside_a_text(self):
        self.assertEqual(variant(lambda d, p: p.update(name="[[[[[[[[[[[[ \" {{{{{{{{{{")), set())

    def test_a_refusal_stays_on_one_line(self):
        d = json.loads(VALID)
        d["a\n::error::trap\ud800"] = 1
        refusals = check.check(json.dumps(d).encode())
        self.assertEqual([r.code for r in refusals], ["unknown_field"])
        self.assertNotIn("\n", str(refusals[0]))
        str(refusals[0]).encode("utf-8")

    def test_any_value_only_causes_refusals(self):
        """Each value of the list replaced in turn by one of another type: a refusal, never a crash."""
        def places(x, path=()):
            for key, v in (x.items() if isinstance(x, dict) else enumerate(x) if isinstance(x, list) else ()):
                yield (*path, key)
                yield from places(v, (*path, key))
        valid = json.loads(VALID)
        for path in places(valid):
            for value in (None, True, -1, 1.5, "", [], {}, [[]], [{}], {"a": []}):
                d = copy.deepcopy(valid)
                target = d
                for c in path[:-1]:
                    target = target[c]
                target[path[-1]] = value
                with self.subTest(path=path, value=value), self.assertRaises(model_list.ListRefused):
                    model_list.read(json.dumps(d).encode(), official=True)


class ThirdPartySource(unittest.TestCase):
    """The same shape, without the rules of the official list."""

    def test_license_and_status_are_optional(self):
        self.assertEqual(variant(lambda d, p: (p.pop("license"), p.pop("status")), official=False), set())

    def test_unknown_family_accepted_but_not_usable(self):
        d = json.loads(VALID)
        self.assertEqual(model_list.usable(model_list.read(json.dumps(d).encode())), ["demo_bass"])
        d["weights"]["demo_bass"]["family"] = "my_family"
        self.assertEqual(model_list.usable(model_list.read(json.dumps(d).encode())), [])

    def test_address_checksum_and_fields_stay_required(self):
        self.assertEqual(variant(lambda d, p: p["files"][1].update(url="http://example.org/a"), False), {"bad_url"})
        self.assertEqual(variant(lambda d, p: p["files"][1].pop("sha256"), False), {"bad_checksum"})
        self.assertEqual(variant(lambda d, p: p.update(script="x"), False), {"unknown_field"})


if __name__ == "__main__":
    unittest.main()
