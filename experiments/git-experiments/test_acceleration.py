"""Record-level controls. No repository reads or subprocesses."""
import base64
import copy
import json
import unittest
import zlib
from pathlib import Path
from unittest.mock import patch

import audit_acceleration as audit
import cruft


ARCHIVE = Path(__file__).with_name("results")/"ubuntu-24.04.5-dev-vm-x86_64-git-2.43.0-acceleration.json"


class Exclusion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(ARCHIVE.read_bytes())

    def test_archive(self):
        self.assertEqual(audit.audit(ARCHIVE)[1], 228)

    def mutate(self, change, reason):
        record = copy.deepcopy(self.data)
        case = record["cases"]["sha1-ordinary"]
        change(record, case, record["commands"][case["views"]["clean"]])
        with self.assertRaisesRegex(ValueError, reason):
            audit.replay(record)

    def test_channels(self):
        def shorten(i):
            def change(r, case, first):
                row = r["commands"][case["views"]["clean"]+i]
                raw = zlib.decompress(base64.b64decode(r["streams"][row["stdout"]]))
                new = raw[raw.index(b"\n")+1:] if i == 1 else raw[:-1]
                key = audit.old.sha(new)
                r["streams"][key] = base64.b64encode(zlib.compress(new)).decode()
                row.update(stdout=key, stdout_sha512=key, stdout_length=len(new))
                r["bytes"] -= len(raw)-len(new)
            return change
        for i in (1, 2, 5):
            self.mutate(shorten(i), "stream stdout")
        self.mutate(lambda r, c, row: r["commands"][c["views"]["clean"]+2].update(observed_status=1),
                    "failed command")
        self.mutate(lambda r, c, row: row["environment"].update(GIT_CONFIG_GLOBAL="/unexpected"),
                    "environment")

    def test_copies(self):
        def redirect(r, case, first):
            groups = case["sources"]["mono"]["state"]["occurrences"]
            entries = [e for copies in groups.values() for e in copies if e["representation"] == "REF_DELTA"]
            entries[1]["base_offset"] = entries[0]["base_offset"]
        self.mutate(redirect, "census")

        def leak(r, case, first):
            src = case["sources"]["mono"]["before"]
            key = next(p for p in src if p.endswith(".bitmap"))
            first["before"][key] = src[key]
        self.mutate(leak, "view mismatch")

        def exclude_more(r, case, first):
            first["before"].pop(next(p for p in first["before"] if p.endswith(".idx")))
        self.mutate(exclude_more, "view mismatch")

    def test_stale(self):
        def change(r, case, first):
            source = case["sources"]["mono"]
            k = next(p for p in source["after"] if p.endswith(".rev"))
            source["after"][k][1] = source["after"][".git/config"][1]
        self.mutate(change, "frozen")

    def test_digest(self):
        def corrupt(r, c, row):
            r["streams"][row["stdout"]] = r["streams"][row["stderr"]]
        self.mutate(corrupt, "digest")


class CorrectedEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.archive = ARCHIVE.with_name(ARCHIVE.stem+"-v2.json")
        cls.data = json.loads(cls.archive.read_bytes())
        cls.streams = {key: zlib.decompress(base64.b64decode(value))
                       for key, value in cls.data["streams"].items()}

    def test_corrected_archive(self):
        self.assertEqual(audit.audit(self.archive)[1], 252)

    def test_own_baselines_and_truncation(self):
        for label, case in self.data["cases"].items():
            fmt, layout = label.split("-")
            bare = layout == "bare"
            args = (fmt, bare, *audit.oracle(fmt))
            for name in ("mono", "split"):
                data = audit.tree(case["sources"][name]["before"], self.streams, bare)
                audit.verify_inventory(data, data.copy(), *args)
                if name == "split":
                    layer = next(p for p in data if p.endswith(".graph"))
                    corrupt = {**data, layer: audit.truncate_layer(data[layer])}
                    self.assertEqual(corrupt[layer], data[layer][:4])
                    self.assertGreater(len(data[layer]), len(corrupt[layer]))
                    with self.assertRaisesRegex(ValueError, "^commitment$"):
                        audit.verify_inventory(data, corrupt, *args)
            self.assertEqual(case["controls"]["layer-truncation"], "commitment")

    def test_noop_cannot_pass(self):
        with patch.object(audit, "truncate_layer", lambda raw: raw):
            for archive in (ARCHIVE, self.archive):
                with self.assertRaisesRegex(ValueError, "^false success layer-truncation$"):
                    audit.audit(archive)

    def test_unrelated_failure_cannot_pass(self):
        original = audit.verify_inventory

        def unrelated(baseline, changed, *args):
            if any(k.endswith(".graph") and len(v) == 4 for k, v in changed.items()):
                raise ValueError("other")
            original(baseline, changed, *args)

        with patch.object(audit, "verify_inventory", unrelated):
            with self.assertRaisesRegex(ValueError, "^layer-truncation unexpected rejection: other$"):
                audit.replay(self.data)

    def test_index_order(self):
        for name, case in self.data["cases"].items():
            fmt, layout = name.split("-")
            files = audit.tree(case["cruft"]["before"], self.streams, layout == "bare")
            findings = case["cruft"]["findings"]
            self.assertEqual(len(findings["controls"]), 21)
            self.assertEqual(findings["controls"]["wrong pack"], "pack association")
            self.assertEqual(findings["controls"]["unreachable"], "L")
            self.assertEqual(findings["controls"]["omit redundant pack"], "commitment")
            self.assertEqual(len(findings["resolutions"]), 3)
            for oid, variants in findings["resolutions"].items():
                self.assertEqual(variants[oid], [oid])
                self.assertIn(oid, variants[oid[:4]])
            for path in findings["tables"]:
                table = cruft.validate(fmt, files, path)
                order = sorted(table["timestamps"])
                values = [table["timestamps"][oid] for oid in order]
                if len(order) == 2:
                    self.assertEqual(values, [0, 2**32-1])
                    offsets = [next(e["offset"] for e in findings["state"]["occurrences"][oid]
                                    if e["path"] == path[:-7]+".pack") for oid in order]
                    self.assertGreater(*offsets)
                else:
                    self.assertEqual(values, [2000000101, 2000000000, 2000000057])

    def test_archive_substitution(self):
        changed = copy.deepcopy(self.data)
        case = changed["cases"]["sha256-bare"]
        table = next(iter(case["cruft"]["findings"]["tables"].values()))
        table["timestamps"][next(iter(table["timestamps"]))] = 123
        with self.assertRaisesRegex(ValueError, "^cruft evidence$"):
            audit.replay(changed)
