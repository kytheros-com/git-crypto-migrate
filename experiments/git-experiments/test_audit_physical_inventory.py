"""Offline regression controls for the committed RCT-015 report. Run without -O."""
import base64
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import tempfile
import unittest
import zlib

import audit_physical_inventory as audit

ARCHIVE = (Path(__file__).parent / "results" /
           "ubuntu-24.04.5-dev-vm-x86_64-git-2.43.0-physical-inventory.json")


class PackEvidence(unittest.TestCase):
    def test_original(self):
        with redirect_stdout(io.StringIO()):
            audit.audit(ARCHIVE)

    def check_mutation(self, fmt, style, field, change, reason):
        with self.subTest(format=fmt, fixture=style, field=field):
            report = json.loads(ARCHIVE.read_bytes())
            run = report["formats"][fmt]["runs"][style]
            entries, = run["inspection"]["packs"].values()
            oid = next(k for k, v in entries.items() if v["depth"] == 2)
            change(report, run, entries, oid)
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp)/"mutated.json"
                path.write_bytes(audit.encode(report))
                with self.assertRaisesRegex(AssertionError, reason), redirect_stdout(io.StringIO()):
                    audit.audit(path)

    def test_inspection(self):
        for fmt, width in (("sha1", 40), ("sha256", 64)):
            for style in ("ref", "ofs"):
                changes = dict(base="0"*width, depth=1, representation="blob", stored_size=4,
                               offset=12, span=1, header_hex="00", kind="tree", length=6,
                               payload_sha512="0"*128)
                changes["base_id" if style == "ref" else "base_offset"] = "0"*width if style == "ref" else 12
                for field, value in changes.items():
                    def alter(report, run, entries, oid):
                        entries[oid][field] = value
                    self.check_mutation(fmt, style, field, alter, "physical inspection mismatch")

                def earlier_base(report, run, entries, oid):
                    earlier = entries[entries[oid]["base"]]
                    if style == "ref":
                        earlier["base_id"] = "0"*width
                    else:
                        earlier["base_offset"] = 0

                def redirected(report, run, entries, oid):
                    # Both possible bases share the copied prefix. Payload equality
                    # alone cannot establish which base the pack actually used.
                    entry = entries[oid]
                    base = entries[entry["base"]]["base"]
                    entry.update(base=base, depth=1)
                    if style == "ref":
                        entry.update(base_id=base, header_hex="76"+base)
                    else:
                        distance = entry["offset"]-entries[base]["offset"]
                        entry.update(base_offset=entries[base]["offset"], header_hex=f"66{distance:02x}")
                    run["copies"][oid][0]["base"]["offset"] = str(entries[base]["offset"])

                def ancestor(report, run, entries, oid):
                    entries[entries[oid]["base"]]["depth"] = True  # Python True == 1

                def whole(report, run, entries, oid):
                    next(v for v in entries.values() if v["depth"] == 0)["header_hex"] = "ff"

                def identity(report, run, entries, oid):
                    entries["0"*width] = entries.pop(oid)

                for change in (earlier_base, redirected, ancestor, whole, identity):
                    self.check_mutation(fmt, style, change.__name__, change, "physical inspection mismatch")

    def test_copy(self):
        for fmt in ("sha1", "sha256"):
            for style in ("ref", "ofs"):
                for field, value in (("base", None), ("encoding", "WHOLE"), ("offset", "0"),
                                     ("length", "0"), ("path", ""), ("base.path", ""),
                                     ("base.offset", "12")):
                    def alter(report, run, entries, oid):
                        copy, = run["copies"][oid]
                        if value is None:
                            del copy[field]
                        elif field.startswith("base."):
                            copy["base"][field[5:]] = value
                        else:
                            copy[field] = value
                    self.check_mutation(fmt, style, field, alter, "physical Copy mismatch")

                def inventory(report, run, entries, oid):
                    # Change only the collection's Copy. Refresh the stream key so
                    # the record comparison itself must catch the incorrect base.
                    bound = run["result"]["commitments"]["physical"]
                    raw = zlib.decompress(base64.b64decode(report["streams"][bound["stream"]]))
                    rows = [json.loads(line) for line in raw.splitlines()]
                    row = next(r for r in rows if r.get("object") == fmt+":"+oid)
                    row["copies"][0]["base"]["offset"] = "12"
                    raw = b"".join(audit.encode(r)+b"\n" for r in rows)
                    bound["stream"] = audit.sha(raw)
                    report["streams"][bound["stream"]] = base64.b64encode(zlib.compress(raw)).decode()
                self.check_mutation(fmt, style, "collection base", inventory, "inventory OBJECT mismatch")


if __name__ == "__main__":
    unittest.main()
