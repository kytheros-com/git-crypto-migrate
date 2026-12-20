"""Offline oracles for these finite ASCII fixtures only. No Git or signing calls."""
import base64
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
import zlib

ROOT = Path(__file__).resolve().parent
SEM = ROOT / "semantic"
NS = "git-crypto-migrate/"
REGISTRY = dict(re.findall(r"^\| ([\w-]+) \| (?:Artifact|Collection) \| (\d+) ",
                           (ROOT.parent / "artifact-formats.md").read_text(), re.M))


def canonical(value):
    # All fixture property names and strings are ASCII. No JSON numbers in artifacts.
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


def digest(data):
    return "sha512:" + hashlib.sha512(data).hexdigest()


def frame(data):
    return len(data).to_bytes(8, "big") + data


def encode(data):
    return base64.b64encode(data).decode()


def decode(text):
    data = base64.b64decode(text, validate=True)
    assert encode(data) == text
    return data


def read(path):
    data = path.read_bytes()
    if path.suffix == ".jsonl":
        rows = list(map(json.loads, data.splitlines()))
        assert data == b"".join(canonical(row) + b"\n" for row in rows), path
        return rows
    value = json.loads(data)
    assert canonical(value) == data, path
    return value


def identity(name, data, locator=None):
    version = REGISTRY[name]
    kind = NS + name + "/v" + version
    result = dict(kind=kind, schema_version=version,
                  digest=digest(frame(kind.encode()) + data))
    if locator:
        result.update(locator=locator, count=str(data.count(b"\n")))
    return result


def graph():
    index = read(ROOT / "digests.json")
    assert set(index) == {p.name for p in ROOT.iterdir() if p.is_file()} - {"digests.json", "check.py"}
    documents, ids = {}, {}
    for file, expected in index.items():
        path = ROOT / file
        data = path.read_bytes()
        if path.suffix != ".mock":
            documents[path.stem] = read(path)
        if path.suffix == ".jsonl":
            name = "diagnostic" if path.stem.endswith("-diagnostic") else path.stem
            ids[path.stem] = identity(name, data, file)
        elif path.stem in REGISTRY:
            ids[path.stem] = identity(path.stem, data)
            for key in ("kind", "schema_version"):
                assert documents[path.stem][key] == ids[path.stem][key]
        assert expected == (ids[path.stem]["digest"] if path.stem in ids else digest(data)), file

    policies = {(x["id"], x["version"]): x for x in documents["policies"]}
    assert len(policies) == len(documents["policies"])

    def joins(x):
        if isinstance(x, list):
            for item in x:
                joins(item)
        if not isinstance(x, dict):
            return
        if "digest" in x and "id" in x:
            key = x["id"], x["version"]
            leaf = dict(id=key[0], version=key[1], dependencies=[])
            assert digest(canonical(policies.get(key, leaf))) == x["digest"], key
        if "digest" in x and "kind" in x:
            name = Path(x["locator"]).stem if "locator" in x else x["kind"].split("/")[1]
            assert x == ids[name], name
        for value in x.values():
            joins(value)

    joins(documents)
    p, m, v, validation = [documents[k] for k in
                            ("plan", "manifest", "verification-report", "validation-report")]
    state = v["verified_state"]
    assert p["crypto"] == m["crypto"] and p["source"] == m["source"]
    assert p["policies"] == validation["policies"]
    assert p["policies"].items() <= v["policies"].items()
    assert p["codec_profile"] == m["profiles"]["objects"] == state["codec_profile"]
    assert p["recognition_policy"]["profile"] == dict(id=NS+"semantic-reference", version="1")
    assert p["recognition_policy"]["minimum_hex_digits"] == "7"
    assert p["recognition_policy"]["execution"]["id"] == NS+"semantic-execution"
    assert m["destination"] == state["destination"] == documents["store"]["destination"]
    assert v["specification"] == dict(id=NS+"transformation-verification/v12", version="12")
    assert v["specification"]["id"] == policies[("verification-chain-a6", "1")]["specification"]
    assert validation["conclusion"] == "VALID" and v["conclusion"] == "VERIFIED"
    checks = policies[("validation-4-a6", "1")]["checks"]
    assert len(checks) == 12 and all(x["outcome"] == "PASS" for x in validation["results"])
    assert [x["id"] for x in validation["results"]] == sorted(checks)
    vr = (ROOT.parent / "verification-requirements.md").read_text()
    criteria = sorted(re.findall(r"^\| (VR-\d+-\d+) \| T ", vr, re.M))
    assert len(criteria) == 26 and [x["id"] for x in v["results"]] == criteria
    for row in v["results"]:
        na = row["id"] in ("VR-013-01", "VR-016-01")
        assert row["outcome"] == ("NOT_APPLICABLE" if na else "PASS")

    files = {k: decode(b) for k, b in documents["files"].items()}
    objects = {}
    for path, data in files.items():
        if path.startswith("objects/"):
            z = zlib.decompressobj()
            raw = z.decompress(data)
            assert z.eof and not z.unused_data
            key = hashlib.sha1(raw).digest()
            assert path == "objects/" + key.hex()[:2] + "/" + key.hex()[2:]
            header, payload = raw.split(b"\0", 1)
            kind, size = header.split(b" ")
            assert size == str(len(payload)).encode()
            objects[key] = kind, payload, raw, path
    x, tree, empty = sorted(objects)
    assert objects[x][1] == b"e69de29\n" and objects[empty][1] == b""
    assert objects[tree][1] == b"100644 x\0" + x
    tag, branch = b"refs/tags/release", b"refs/heads/main"
    assert files[tag.decode()] == tree.hex().encode()+b"\n"
    assert files["HEAD"] == b"ref: " + branch + b"\n"
    oid = lambda k: "sha1:" + k.hex()
    inventory = [dict(object=oid(k), type=objects[k][0].decode()) for k in sorted(objects)]
    assert inventory == documents["resolution-inventory"] == state["objects"]
    assert documents["object-mapping"] == [
        dict(source=i["object"], destination=i["object"], type=i["type"]) for i in inventory]
    for records in (documents["physical-inventory"], documents["store"]["records"]):
        for item, path in zip(records[1:7], sorted(files), strict=True):
            data = files[path]
            assert decode(item["path"]).decode() == path and item["digest"] == digest(data)
            assert item["length"] == str(len(data))
            if "contents" in item:
                assert decode(item["contents"]) == data
        for item, key in zip(records[7:], sorted(objects), strict=True):
            kind, payload, raw, path = objects[key]
            assert item["object"] == oid(key) and item["type"] == kind.decode()
            assert item["frame_digest"] == digest(raw) and item["length"] == str(len(payload))
            assert item["copies"] == [dict(path=encode(path.encode()), offset="0",
                                           length=str(len(files[path])), encoding="LOOSE")]
            assert item["enumerated"] and item["lookup"] == "FOUND" and item["reachable"]
    ref = dict(kind="direct", name=encode(tag), resolution="RESOLVED", resolved=oid(tree))
    assert documents["named-reference-mapping"] == [dict(source=ref, destination=ref)]
    one = (1).to_bytes(8, "big")
    body = (frame(b"sha1") + one + frame(empty) + one + frame(tag) + frame(b"direct")
            + frame(tree) + frame(b"") + len(objects).to_bytes(8, "big"))
    for key in sorted(objects):
        body += frame(key) + frame(objects[key][0]) + frame(objects[key][1])
    body += frame(b"HEAD") + frame(b"symbolic") + frame(b"") + frame(branch)
    snap = digest(frame(b"git-crypto-migrate/snapshot/v2") + body)
    logical = digest(frame(b"git-crypto-migrate/logical-destination/v1") + body)
    assert logical == m["logical_digest"] == state["logical_digest"]
    for side in (p["source"], m["destination"]):
        assert side["snapshot"] == snap and side["scope"] == dict(roots=[oid(empty)], refs=[ref])
    for report in (validation, v):
        assert report["source_snapshot"] == snap
        for field in ("inventory", "physical"):
            assert report[field+"_digest"] == p[field]["digest"] == m[field]["digest"]
    assert v["destination_snapshot"] == documents["remediation-report"]["destination_snapshot"] == snap

    def mock(purpose, **fields):
        data = canonical(dict(purpose=NS+purpose+"/v1", **fields))
        assert data == (ROOT / (purpose+"-message.json")).read_bytes()
        content = b"MOCK " + digest(data).encode()
        assert content == (ROOT / (purpose+".mock")).read_bytes()
        return digest(content)

    a = mock("approve", authorization=ids["authorization"], plan=ids["plan"], snapshot=snap,
             inventory=ids["resolution-inventory"]["digest"], physical=ids["physical-inventory"]["digest"])
    assert m["approval_signature"] == a
    mig = mock("migrate", manifest=ids["manifest"], approval_signature=a, logical_digest=logical)
    census = digest(frame(b"store") + frame((ROOT / "store.json").read_bytes()))
    assert v["supplemental_inputs"] == [
        dict(role="approval-signature", digest=a), dict(role="construction-census", digest=census),
        dict(role="manifest-signature", digest=mig)]
    assert state["approval_validated"] and state["migration_validated"] and v["objective"] == "construction"
    mock("attest", report=ids["verification-report"], approval_signature=a, migration_signature=mig,
         approval_validated=True, migration_validated=True, objective="construction",
         conclusion="VERIFIED", logical_digest=logical)

    occurrence = dict(source=oid(x), field="content", range=dict(offset="0", length="7"))
    assert documents["recognition"] == [
        dict(occurrence=occurrence, token=encode(b"e69de29"), replacement_range=occurrence["range"],
             repository_candidates=[oid(empty)], scope_candidates=[oid(empty)])]
    assert not documents["transformation-decision"] and not documents["applied-substitution"]
    coverage = p["recognition_coverage"]
    assert coverage == validation["recognition_coverage"] and len(coverage) == 1
    assert coverage[0]["scan"] == dict(blobs="2", eligible="2", excluded="0", messages="0",
                                      protected_blocks="0", external_pointers="0", scanned_bytes="8",
                                      retained_blob="1", retained_metadata="0")
    for artifact in (m, v, documents["remediation-report"]):
        assert [c for c in artifact["coverage"] if c["check"] == "recognition"] == coverage
    for name in ("plan-diagnostic", "manifest-diagnostic", "remediation-finding"):
        row, = documents[name]
        assert row["occurrence"] == occurrence and row["code"] == "BLOB_REFERENCE"
        assert row["original_ids"] == [oid(empty)] and "context" not in row
        assert row["source"] == dict(object=oid(x), field="content", paths=[], range=occurrence["range"])
        assert row["mapped_ids"] == ([] if name == "plan-diagnostic" else [oid(empty)])
    print(len(index), "graph files, 12 validation checks, 26 T results and three mock bindings passed")


def lexical(case):
    # Match an entire expression before testing its boundaries. This oracle
    # takes fixture-provided cuts, not a Git message or object parser.
    data = decode(case["bytes"])
    minimum, algorithm = case["minimum"], case["algorithm"]
    width = {"sha1": 40, "sha256": 64}[algorithm]
    if not 7 <= minimum <= width:
        return "invalid"
    cuts = list(case["protected"])
    if case["name"].endswith("-block"):
        block = (b"-- BEGIN REPOSITORY MIGRATION\n-- source " + algorithm.encode() + b":"
                 + b"a12b34c" + b"0" * (width - 7) + b"\n-- migrator A <a>\n"
                 b"-- date 2000-01-01T00:00:00Z\n-- END REPOSITORY MIGRATION\n")
        assert data == block + b"a12B34c" and cuts == [[0, len(block)]]
    if case["field"] == "content":
        try:
            data.decode("utf8")
        except UnicodeDecodeError:
            return "excluded"
        if b"\x00" in data:
            return "excluded"
        pointer = re.fullmatch(rb"version https://git-lfs\.github\.com/spec/v1\n"
                               rb"oid (sha256:[a-f0-9]{64})\nsize (?:0|[1-9][0-9]*)\n", data)
        if pointer and len(data) < 1024:
            cuts.append(pointer.span(1))
    start, found = 0, []
    for end, after in cuts + [(len(data), len(data))]:
        assert start <= end <= after <= len(data)
        region = data[start:end]
        for hit in re.finditer(rb"(?:(sha1|sha256):)?([0-9a-f]+)", region, re.I):
            left, right = hit.span()
            if left and re.match(rb"\w", region[left-1:left]):
                continue
            if re.match(rb"\w", region[right:]):
                continue
            if hit[1] and hit[1].lower().decode() != algorithm:
                continue
            if minimum <= len(hit[2]) <= width:
                found.append(hit[0].decode())
        start = after
    return found


def expected(pair):
    # Exact positions follow from the finite messages' literal separators.
    msg, source = pair["message"], pair["source"]
    scope = set(pair["scope"])
    inventory = pair["inventory"]
    assert inventory == sorted(set(inventory)) and pair["scope"] == sorted(scope)
    assert source in scope
    assert scope <= set(inventory) and set(pair["mapping"]) == scope
    assert len(set(pair["mapping"].values())) == len(scope)
    records, decisions, substitutions, review = [], [], [], []
    chunks = []
    cursor = 0
    for n, expression in enumerate(msg.split(" / ")):
        prefix, sep, token = expression.rpartition(":")
        digits = cursor + len(prefix + sep)
        candidates = sorted(k for k in inventory if k.split(":")[1].startswith(token.lower()))
        targets = sorted(scope.intersection(candidates))
        whole = dict(offset=str(cursor), length=str(len(expression)))
        cursor += len(expression) + 3
        if not targets:
            chunks.append(expression)
            continue
        key = dict(source=source, field="message", range=dict(offset=str(digits), length=str(len(token))))
        record = dict(occurrence=key, token=encode(token.encode()), replacement_range=whole,
                      repository_candidates=candidates, scope_candidates=targets)
        if prefix:
            record["qualification"] = encode((prefix + sep).encode())
        records.append(record)
        if len(candidates) > 1 or (not prefix and token.isdecimal() and len(token) < len(source.split(":")[1])):
            review.append(n)
        if n in (2, 9):
            decisions.append(dict(occurrence=key, action="PRESERVE"))
            chunks.append(expression)
            continue
        selected = targets[-1]
        decisions.append(dict(occurrence=key, action="TRANSLATE", target=selected))
        mapped = pair["mapping"][selected]
        chunk = mapped if prefix else mapped.split(":")[1]
        substitutions.append(dict(occurrence=key, token=record["token"], source_target=selected,
                                  destination_object=pair["mapping"][source], destination_target=mapped,
                                  replacement=encode(chunk.encode())))
        chunks.append(chunk)
    assert review == pair["unresolved"] == [3, 6, 7]
    assert " / ".join(chunks) == pair["expected"]
    return records, decisions, substitutions


def mismatch(actual, reference):
    # Compare against the independently derived occurrence streams before
    # hashing so a stale checksum cannot mask an incorrect semantic result.
    for name, rows, wanted in zip(("recognition", "decision", "substitution"),
                                  actual, reference, strict=True):
        if [r["occurrence"] for r in rows] != [r["occurrence"] for r in wanted]:
            return name + ".keys"
        for row, target in zip(rows, wanted, strict=True):
            for field in sorted(set(row) | set(target)):
                if field not in row or field not in target or row[field] != target[field]:
                    return name + "." + field


def controls(files, reference):
    assert mismatch(files, reference) is None
    excluded = files[0][6]["repository_candidates"][-1]
    assert excluded not in files[0][6]["scope_candidates"]
    for stream, index, field, value, reason in [
        (0, 1, "replacement_range", files[0][1]["occurrence"]["range"], "recognition.replacement_range"),
        (0, 1, "replacement_range", dict(offset="0", length="22"), "recognition.replacement_range"),
        (0, 1, "replacement_range", dict(offset=str(2**64-1), length="7"), "recognition.replacement_range"),
        (0, 1, "qualification", encode(b"sha1:"), "recognition.qualification"),
        (0, 6, "repository_candidates", files[0][6]["scope_candidates"], "recognition.repository_candidates"),
        (0, 6, "scope_candidates", [excluded], "recognition.scope_candidates"),
        (1, 6, "target", excluded, "decision.target"),
        (1, 3, "action", "UNRESOLVED", "decision.action"),
        (2, 1, "replacement", files[2][0]["replacement"], "substitution.replacement"),
    ]:
        changed = deepcopy(files)
        changed[stream][index][field] = value
        assert mismatch(changed, reference) == reason
    for stream, name in enumerate(("recognition", "decision", "substitution")):
        for extra in (False, True):
            changed = deepcopy(files)
            if extra:
                changed[stream].append(changed[stream][-1])
            else:
                changed[stream].pop()
            assert mismatch(changed, reference) == name + ".keys"


def semantic():
    index = read(SEM / "index.json")
    assert set(index) == {p.name for p in SEM.iterdir()} - {"index.json"}
    for name, answer in index.items():
        data = (SEM / name).read_bytes()
        if name.endswith(".jsonl"):
            assert identity(name.split("-", 2)[2][:-6], data, name) == answer
        else:
            assert digest(data) == answer
    cases = read(SEM / "lexical.json")
    for case in cases:
        assert lexical(case) == case["expected"], case["name"]
    pairs = read(SEM / "pairs.json")
    assert {p["name"] for p in pairs} == {"sha1-sha1", "sha1-sha256", "sha256-sha256"}
    for pair in pairs:
        kinds = ["recognition", "transformation-decision", "applied-substitution"]
        files = [read(SEM / (pair["name"]+"-"+kind+".jsonl")) for kind in kinds]
        controls(files, expected(pair))
        # Apply the recorded original-coordinate replacements from right to left.
        source = pair["message"].encode()
        edits = iter(files[2])
        ranges = []
        for row, action in zip(files[0], files[1], strict=True):
            if action["action"] == "TRANSLATE":
                edit = next(edits)
                span = row["replacement_range"]
                start = int(span["offset"])
                ranges.append((start, start+int(span["length"]), decode(edit["replacement"])))
        for start, end, replacement in reversed(ranges):
            source = source[:start] + replacement + source[end:]
        assert source.decode() == pair["expected"]
    graphs = read(SEM / "graphs.json")
    for g in graphs:
        # Transitive closure on three abstract vertices, without reflexive seed.
        reach = set(g["native"]) | {t[:2] for t in g["translations"]}
        for via in "ABC":
            reach.update(a+b for a in "ABC" for b in "ABC" if a+via in reach and via+b in reach)
        cycles = {"".join(b for b in "ABC" if a+b in reach and b+a in reach)
                  for a in "ABC" if a+a in reach}
        assert sorted(cycles) == g["cycles"], g["name"]
    print(len(cases), "lexical cases,", len(pairs), "format pairs with 15 mutations each and", len(graphs), "graphs passed")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable Python assertions")
    graph()
    semantic()
