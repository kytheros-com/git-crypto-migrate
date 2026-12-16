"""Record-level controls. No repository reads or subprocesses."""
import base64
import copy
import json
import unittest
import zlib
from pathlib import Path

import audit_acceleration as audit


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
