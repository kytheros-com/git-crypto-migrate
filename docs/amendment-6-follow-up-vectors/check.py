"""Finite follow-up specification oracles. Run with python3 -B."""
import csv
import importlib.util
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent / "amendment-6-vectors"
spec = importlib.util.spec_from_file_location("a6", BASE / "check.py")
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)


def bindings():
    base.ROOT = ROOT
    base.graph()
    policies = base.read(ROOT / "policies.json")
    old = base.read(BASE / "policies.json")
    execution, = [x for x in old if x["id"].endswith("/semantic-execution")]
    execution.update(version="2", review="DR-011/SHA_PROXIMITY")
    assert policies == old
    plan = base.read(BASE / "plan.json")
    plan["recognition_policy"]["execution"].update(
        version="2", digest=base.digest(base.canonical(execution)))
    assert plan == base.read(ROOT / "plan.json")
    previous = base.read(BASE / "digests.json")
    current = base.read(ROOT / "digests.json")
    assert current.keys() == previous.keys()
    assert {k for k in previous if current[k] != previous[k]} == {
        "policies.json", "plan.json", "authorization.json", "validation-report.json",
        "manifest.json", "verification-report.json", "remediation-report.json",
        *(p + suffix for p in ("approve", "migrate", "attest")
          for suffix in ("-message.json", ".mock"))}


def reasons(pair, region, i, j, qualified, blob=False):
    token = region[i:j].decode().lower()
    candidates = [x for x in pair["inventory"] if x.split(":")[1].startswith(token)]
    scope = sorted(set(pair["scope"]).intersection(candidates))
    if not scope:
        return "NONE", None
    if blob:
        return "BLOB", None
    flags = "A" if len(candidates) > 1 else ""
    if not qualified:
        if token.isdigit() and len(token) < len(pair["source"].split(":")[1]):
            flags += "D"
        # Whole-region oracle independent of the clipped window check.
        hits = list(re.finditer(b"sha", region.lower()))
        near = any(0 <= i-h.end() <= 7 or 0 <= h.start()-j <= 7 for h in hits)
        # Check every split of this fixture, including inside the identifier.
        for split in range(len(region)+1):
            chunks = (region[:split], region[split:])
            left = right = b""
            pos = 0
            for data in chunks:
                left = (left + data[:max(0, i-pos)])[-10:]
                right = (right + data[max(0, j-pos):])[:10]
                pos += len(data)
            assert near == (b"sha" in left.lower() or b"sha" in right.lower())
        if near:
            flags += "P"
    return flags or "AUTO", scope[-1]


def case(pair, row):
    name, text, expected, final = row
    alg, dest = pair["name"].split("-")
    other = "sha256" if alg == "sha1" else "sha1"
    raw = text.replace("@", alg.upper()).replace("!", other).encode()
    raw = raw.replace(rb"\xff", b"\xff").replace(rb"\r\n", b"\r\n")
    cuts = [list(h.span()) for h in re.finditer(rb"\||\{[^}]*\}", raw)]
    blob = name == "blob"
    hits = base.lexical(dict(name=name, bytes=base.encode(raw), minimum=7, algorithm=alg,
                             protected=cuts, field="content" if blob else "message"))
    result = "NONE"
    if hits:
        expr, = hits
        prefix, colon, digits = expr.rpartition(":")
        region, = [r for r in re.split(rb"\||\{[^}]*\}", raw) if expr.encode() in r]
        i = region.index(digits.encode())
        result, target = reasons(pair, region, i, i+len(digits), bool(colon), blob)
    assert expected == result, (name, pair["name"], result)
    if result in ("NONE", "BLOB"):
        assert final == "-"
        return
    assert final in ("PRESERVE", "TRANSLATE")
    mapped = pair["mapping"][target]
    assert mapped.startswith(dest + ":")
    replacement = mapped if prefix else mapped.split(":")[1]
    output = raw.replace(expr.encode(), replacement.encode()) if final == "TRANSLATE" else raw
    if name == "space":
        assert output == b"SHA1: " + pair["mapping"][target].split(":")[1].encode()
    if name == "dash":
        assert output == b"sha-1:a12b34c"


def main():
    bindings()
    with (ROOT / "review/cases.tsv").open(encoding="utf8", newline="") as stream:
        rows = list(csv.reader(stream, delimiter="\t"))[1:]
    assert len({r[0] for r in rows}) == len(rows) == 33
    pairs = base.read(BASE / "semantic/pairs.json")
    assert {p["name"] for p in pairs} == {"sha1-sha1", "sha1-sha256", "sha256-sha256"}
    for pair in pairs:
        for row in rows:
            case(pair, row)
        message = pair["message"].encode()
        flags = {}
        for n, r in enumerate(base.read(BASE / "semantic" / (pair["name"]+"-recognition.jsonl"))):
            span = r["occurrence"]["range"]
            i = int(span["offset"])
            why, _ = reasons(pair, message, i, i+int(span["length"]), "qualification" in r)
            if why != "AUTO":
                flags[n] = why
        assert flags == {0: "P", 3: "DP", 6: "A", 7: "A"}, flags
    print(len(rows), "review cases per pair,", len(pairs), "updated proposal sets passed")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    main()
