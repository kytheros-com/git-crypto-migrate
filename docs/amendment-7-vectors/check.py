"""Offline Amendment 7 fixture checks only. No subprocesses or input writes."""
from copy import deepcopy
from pathlib import Path
import hashlib
import json
import re

ROOT = Path(__file__).resolve().parent
OLD = ROOT.parent / "amendment-6-follow-up-vectors"
REV = ROOT / "revision"


def canonical(x):
    # These finite fixtures use ASCII keys and values.
    return json.dumps(x, sort_keys=True, separators=(",", ":")).encode()


def read(path):
    data = path.read_bytes()
    value = json.loads(data)
    assert data == canonical(value), path
    return value


def raw(data):
    return "sha512:" + hashlib.sha512(data).hexdigest()


def digest(kind, data):
    domain = kind.encode()
    return raw(len(domain).to_bytes(8, "big") + domain + data)


def identity(x):
    return dict(kind=x["kind"], schema_version=x["schema_version"],
                digest=digest(x["kind"], canonical(x)))


def check_graph():
    old = read(OLD / "digests.json")
    current = read(ROOT / "digests.json")
    assert set(old) == set(current) == {
        f.name for f in ROOT.iterdir() if f.is_file() and f.name not in {"check.py", "digests.json"}}
    policy = read(OLD / "policies.json")
    validation, = [p for p in policy if "checks" in p]
    validation.update(id="validation-a7", procedure={
        "id": "git-crypto-migrate/read-only-validation", "version": "1"})
    assert policy == read(ROOT / "policies.json")
    binding = dict(id="validation-a7", version="1", digest=raw(canonical(validation)))
    ids = {}
    replacements = {}
    registry = (ROOT.parent / "artifact-formats.md").read_text()
    versions = dict(re.findall(r"^\| ([\w-]+) \| (?:Artifact|Collection) \| (\d+) ", registry, re.M))

    def expect(file, data, key=None):
        assert data == (ROOT / file).read_bytes(), file
        if key:
            kind = "git-crypto-migrate/" + key + "/v" + versions[key]
            assert digest(kind, data) == current[file]
        else:
            assert raw(data) == current[file]

    expect("policies.json", canonical(policy))
    for f in current:
        if current[f] == old[f]:
            key = None
            if f.endswith(".jsonl"):
                key = "diagnostic" if f.endswith("-diagnostic.jsonl") else f[:-6]
            expect(f, (OLD / f).read_bytes(), key)
    assert sum(current[k] != old[k] for k in old) == 13

    def rebind(x):
        if isinstance(x, list):
            return [rebind(i) for i in x]
        if isinstance(x, dict):
            if x.get("id") == "validation-4-a6":
                return binding
            return {k: rebind(v) for k, v in x.items()}
        return replacements.get(x, x)

    def artifact(key):
        name = key + ".json"
        value = rebind(read(OLD / name))
        expect(name, canonical(value), key)
        ids[key] = identity(value)
        assert ids[key]["digest"] == current[name] and value["schema_version"] == versions[key]
        replacements[old[name]] = current[name]
        return value

    def mock(purpose, **fields):
        message = canonical(dict(purpose="git-crypto-migrate/" + purpose + "/v1", **fields))
        expect(purpose + "-message.json", message)
        signature = b"MOCK " + raw(message).encode()
        name = purpose + ".mock"
        expect(name, signature)
        replacements[old[name]] = raw(signature)
        return raw(signature)

    plan = artifact("plan")
    report = artifact("validation-report")
    approval = artifact("authorization")
    assert report["plan"] == approval["plan"] == ids["plan"]
    assert report["policies"] == plan["policies"]
    assert plan["policies"]["validation"] == binding
    assert approval["plan"] != read(OLD / "authorization.json")["plan"]
    assert sorted(validation["checks"]) == [r["id"] for r in report["results"]]
    assert len(report["results"]) == 12 and report["conclusion"] == "VALID"
    assert all(r["outcome"] == "PASS" for r in report["results"])
    a = mock("approve", authorization=ids["authorization"], plan=ids["plan"],
             snapshot=plan["source"]["snapshot"], inventory=plan["inventory"]["digest"],
             physical=plan["physical"]["digest"])
    manifest = artifact("manifest")
    m = mock("migrate", manifest=ids["manifest"], approval_signature=a,
             logical_digest=manifest["logical_digest"])
    v = artifact("verification-report")
    criteria = sorted(re.findall(r"^\| (VR-\d+-\d+) \| T ",
                                 (ROOT.parent / "verification-requirements.md").read_text(), re.M))
    assert len(criteria) == 26 and criteria == [r["id"] for r in v["results"]]
    for row in v["results"]:
        skip = row["id"] in {"VR-013-01", "VR-016-01"}
        assert row["outcome"] == ("NOT_APPLICABLE" if skip else "PASS")
    assert v["policies"]["validation"] == binding
    assert v["plan"] == manifest["plan"] == ids["plan"]
    assert v["conclusion"] == "VERIFIED" and v["objective"] == "construction"
    mock("attest", report=ids["verification-report"], approval_signature=a,
         migration_signature=m, approval_validated=True, migration_validated=True,
         objective="construction", conclusion="VERIFIED", logical_digest=manifest["logical_digest"])
    artifact("remediation-report")
    print("27 graph files, 12 validation checks, 26 T results and three AF-032 messages passed")


def check_revision():
    plan = read(ROOT / "plan.json")
    expected = deepcopy(plan)
    expected["recognition_policy"]["minimum_hex_digits"] = "8"
    submitted = read(REV / "submitted.json")
    assert submitted == expected
    streams = [v for v in submitted.values() if isinstance(v, dict) and "locator" in v]
    assert len(streams) == 6
    for ref in streams:
        data = (ROOT / ref["locator"]).read_bytes()
        assert ref["digest"] == digest(ref["kind"], data)
        assert ref["count"] == str(data.count(b"\n"))
    row = json.loads((ROOT / "recognition.jsonl").read_bytes())
    assert int(row["occurrence"]["range"]["length"]) == 7
    for field in ("recognition", "diagnostics"):
        ref = expected[field]
        ref.update(count="0", digest=digest(ref["kind"], b""))
    expected["recognition_coverage"][0]["scan"]["retained_blob"] = "0"
    revised = read(REV / "revised.json")
    assert revised == expected
    assert len({identity(x)["digest"] for x in (plan, submitted, revised)}) == 3
    assert read(ROOT / "authorization.json")["plan"] != identity(revised)
    valid = read(ROOT / "validation-report.json")
    assert valid["plan"] != identity(revised)
    valid.update(plan=identity(revised), recognition_coverage=revised["recognition_coverage"])
    resolution, = [r for r in valid["results"] if r["id"] == "resolution"]
    resolution["reason"] = "Three IDs, no retained occurrences"
    assert valid == read(REV / "resubmitted-report.json")
    diag_bytes = (REV / "rejection.jsonl").read_bytes()
    diag = json.loads(diag_bytes)
    assert canonical(diag) + b"\n" == diag_bytes
    assert diag["code"] == "STALE_RECOGNITION" and diag["status"] == "BLOCKING"
    assert diag["severity"] == "ERROR" and diag["occurrence"] == row["occurrence"]
    assert diag["source"]["object"] == row["occurrence"]["source"]
    assert diag["source"]["range"] == row["occurrence"]["range"]
    assert all(s in diag["message"] for s in ["AF-013", "record 0", "minimum 8", "PLAN"])
    invalid = deepcopy(valid)
    invalid.update(plan=identity(submitted), conclusion="INVALID")
    ref = invalid["diagnostics"]
    ref.update(locator="rejection.jsonl", count="1", digest=digest(ref["kind"], diag_bytes))
    recognition, = [r for r in invalid["results"] if r["id"] == "recognition"]
    recognition.update(outcome="FAIL", reason="Spurious short occurrence, stale diagnostic and coverage")
    assert invalid == read(REV / "rejection-report.json")
    print("Stale recognition, separate rejection, explicit revision and new VALID binding passed")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable Python assertions")
    check_graph()
    check_revision()
