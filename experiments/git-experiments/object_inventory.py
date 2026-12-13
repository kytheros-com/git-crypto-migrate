"""Explore complete Git inventory and physical representations (RCT-005)."""

import argparse
import base64
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import resource
import selectors
import shutil
import subprocess
import sys
import tempfile
import time
import zlib


TIMEOUT = 10
LIMIT = 512 * 1024
FILE_LIMIT = 4 * LIMIT
STAGE = 180
TEMP_ENTRIES = 512
TEMP_LIMIT = 8 * 1024**2
ADDRESS_LIMIT = 512 * 1024**2 if sys.platform == "linux" else None
WIDTH = {"sha1": 40, "sha256": 64}
VECTORS = {
    "sha1": ("e69de29bb2d1d6434b8b29ae775ad8c2e48c5391",
             "00822ce7dfc6f27759b94e2c7dfd26f25afbac9d"),
    "sha256": ("473a0f4c3be8a93681a267e3b1e9a7dcda1185436fe141f7749120a303721813",
               "c91e299ceb108a892b1bc9df9571128d27f635aa72356ce213c715189460e2ea"),
}
ENV = {
    "HOME": "<root>", "TMPDIR": "<root>", "GIT_CEILING_DIRECTORIES": "<root>",
    "LC_ALL": "C", "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_NO_REPLACE_OBJECTS": "1", "GIT_TERMINAL_PROMPT": "0",
    "GIT_ALLOW_PROTOCOL": "", "GIT_ATTR_NOSYSTEM": "1",
}


def now():
    return datetime.now(timezone.utc).isoformat()


def digest(data):
    return hashlib.sha512(data).hexdigest()


def file_digest(path):
    with path.open("rb") as stream:
        h = hashlib.sha512()
        for block in iter(lambda: stream.read(65536), b""):
            h.update(block)
        return h.hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def invoke(row, git, cwd, args, data=b""):
    """Feed fixed input from a file so only the two output pipes can block."""
    argv = [str(git), *args]
    require(len(data) <= LIMIT, "input limit")
    row.update(argv=argv, stdin=retain(data), observed_status=None)
    env = {k: str(cwd.parent) if v == "<root>" else v for k, v in ENV.items()}
    if cwd.name in WIDTH:
        env["GIT_DIR"] = "."
    with tempfile.TemporaryFile(dir=cwd.parent) as source, selectors.DefaultSelector() as sel:
        source.write(data)
        source.seek(0)
        end = min(deadline, time.monotonic() + TIMEOUT)
        require(time.monotonic() < end, "stage deadline")
        with subprocess.Popen(argv, cwd=cwd, env=env, shell=False, start_new_session=True,
                              preexec_fn=bound_child, stdin=source,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE) as proc:
            out, err = bytearray(), bytearray()
            try:
                sel.register(proc.stdout, selectors.EVENT_READ, out)
                sel.register(proc.stderr, selectors.EVENT_READ, err)
                while sel.get_map():
                    ready = sel.select(end - time.monotonic())
                    if not ready or time.monotonic() >= end:
                        raise TimeoutError("Git output timed out")
                    for key, _ in ready:
                        chunk = os.read(key.fd, LIMIT + 1 - len(key.data))
                        if not chunk:
                            sel.unregister(key.fd)
                        key.data.extend(chunk)
                        require(len(key.data) <= LIMIT, "Git output exceeds stream limit")
                proc.wait(timeout=max(0, end - time.monotonic()))
            except subprocess.TimeoutExpired as exc:
                raise TimeoutError("Git exit timed out") from exc
            finally:
                if proc.returncode is None:
                    try:
                        os.killpg(proc.pid, 9)
                    except ProcessLookupError:
                        pass
                    proc.wait(timeout=2)
                row.update(observed_status=proc.returncode, stdout_length=len(out),
                           stdout_sha512=digest(out), stderr_length=len(err))
                row.update(stdout=retain(out), stderr=retain(err), stderr_sha512=digest(err))
    check_storage(cwd.parent, row)
    require(not re.search(rb"out of memory|No space left on device|Permission denied|"
                          rb"Input/output error|Too many open files|unable to fork", err, re.I),
            "Git resource or operating system error")
    require(proc.returncode >= 0, f"Git terminated by signal {-proc.returncode}")
    if args != ["version", "--build-options"]:
        require(proc.returncode not in (126, 127, 129), "command unavailable or usage error")
    return proc.returncode, bytes(out), bytes(err)


def check_storage(root, row):
    total = 0
    for count, path in enumerate(root.rglob("*"), 1):
        require(count <= TEMP_ENTRIES, "temporary entry limit")
        total += path.lstat().st_size
        require(total <= TEMP_LIMIT, "temporary storage limit")
    row["temporary_bytes"] = total


def bound_child():
    if ADDRESS_LIMIT:
        resource.setrlimit(resource.RLIMIT_AS, (ADDRESS_LIMIT, ADDRESS_LIMIT))
    resource.setrlimit(resource.RLIMIT_FSIZE, (FILE_LIMIT, FILE_LIMIT))


def retain(data):
    key = digest(data)
    if key not in streams:
        streams[key] = base64.b64encode(zlib.compress(data, 9)).decode()
    return key


def frame(kind, payload):
    return f"{kind} {len(payload)}".encode() + b"\0" + payload


def closure(objects, roots):
    seen, todo = set(), list(roots)
    while todo:
        oid = todo.pop()
        if oid not in seen:
            seen.add(oid)
            todo.extend(objects[oid]["edges"])
    return seen


HISTORY = ("T01", "T05", "C01", "C02", "A01")


def catalog(fmt):
    objects, ids = {}, {}

    def add(label, kind, data, *edges):
        oid = hashlib.new(fmt, frame(kind, data)).hexdigest()
        require(oid not in objects and label not in ids, "fixture collision")
        ids[label] = oid
        objects[oid] = dict(label=label, kind=kind, length=len(data),
                            payload_sha512=retain(data), edges=list(edges))
        return oid

    empty = add("empty", "blob", b"")
    binary = add("binary", "blob", b"\0\xff\r\n")
    require((empty, binary) == VECTORS[fmt], "OCV-001 mismatch")
    seed = hashlib.shake_256(b"RCT-005").digest(16384)
    similar = []
    for i in range(6):
        data = bytearray(seed)
        data[1024*i:1024*i+64] = bytes([i])*64
        similar.append(add(f"variant{i}", "blob", bytes(data)))

    def tree(label, *targets):
        return add(label, "tree", b"".join(
            f"100644 {i}".encode() + b"\0" + bytes.fromhex(t)
            for i, t in enumerate(targets)), *targets)

    identity = ("author Example <a@example.invalid> 1700000000 +0000\n"
                "committer Example <c@example.invalid> 1700000000 +0000\n")
    tagger = "tagger Example <t@example.invalid> 1700000000 +0000\n"

    def commit(label, root, parents=(), who=identity, message=None):
        lines = f"tree {root}\n" + "".join(f"parent {p}\n" for p in parents)
        return add(label, "commit", (lines + who + "\n" + (message or label) + "\n").encode(),
                   root, *parents)

    def tag(label, target, name, who=tagger, message=None):
        return add(label, "tag", (f"object {target}\ntype {objects[target]['kind']}\n"
                                  f"tag {name}\n{who}\n{message or name}\n").encode(), target)

    first = commit("first", tree("old", empty, binary))
    tip = commit("tip", tree("new", *similar[:3]), [first])
    outer = tag("outer", tag("release", first, "release"), "outer")
    commit("detached", tree("private", similar[3]))
    tag("unused", commit("other", tree("side", similar[4])), "unused")
    roots = {"refs/heads/main": tip, "refs/tags/outer": outer}
    main = set(objects)

    # Exact RCT-004 prerequisites and selected historical payloads.
    x = bytes.fromhex(add("X", "blob", b"X\n"))
    y = bytes.fromhex(add("Y", "blob", b"Y"))
    e = tree("E")
    p, q = commit("P", e), commit("Q", e)
    inner = tag("I", p, "inner")
    add("T01", "tree", b"0100644 a\0" + x, x.hex())
    add("T05", "tree", b"100644 a\0" + x + b"100644 a\0" + y, x.hex(), y.hex())
    commit("C01", e, [p, q, p], message="fixture")
    commit("C02", e, who=identity.split("\n", 1)[1], message="fixture")
    tag("A01", inner, "outer", "", "fixture")
    reachable = closure(objects, roots.values())
    for oid, obj in objects.items():
        obj["reachable"] = oid in reachable
    return dict(objects=objects, roots=roots, canonical=sorted(main),
                reachable=sorted(reachable), ocv001="PASS"), ids


def lines(ids):
    return "".join(x + "\n" for x in ids).encode()


def inventory(raw, objects, result):
    order = result["order"] = []
    require(raw.endswith(b"\n"), "missing final LF")
    width = len(next(iter(objects)))
    pattern = rb"([0-9a-f]{%d}) (blob|tree|commit|tag) (0|[1-9][0-9]{0,8})" % width
    for line in raw[:-1].split(b"\n"):
        match = re.fullmatch(pattern, line)
        require(match, "malformed inventory")
        oid, kind, size = match.groups()
        oid = oid.decode()
        require(oid in objects, "unexpected " + oid)
        require(oid not in order, "duplicate " + oid)
        order.append(oid)
        require(kind.decode() == objects[oid]["kind"], "type mismatch " + oid)
        require(int(size) == objects[oid]["length"], "length mismatch " + oid)
    require(set(objects) == set(order), "missing " + str(set(objects)-set(order)))
    require(order == sorted(order), "hash order mismatch")
    result["inventory"] = "agreement"


def payload(obj):
    return zlib.decompress(base64.b64decode(streams[obj["payload_sha512"]]))


def batch(fmt, objects, requests, raw, row):
    pos = 0
    checked = row["verified_ids"] = []
    for oid in requests:
        obj = objects[oid]
        header = f"{oid} {obj['kind']} {obj['length']}\n".encode()
        require(raw.startswith(header, pos), "batch header " + oid)
        pos += len(header)
        body = raw[pos:pos+obj["length"]]
        pos += len(body)
        require(body == payload(obj) and raw[pos:pos+1] == b"\n", "batch payload " + oid)
        require(hashlib.new(fmt, frame(obj["kind"], body)).hexdigest() == oid, "rehash " + oid)
        checked.append(oid)
        pos += 1
    require(pos == len(raw), "trailing batch data")


def inspect_entry(data, start, end, width):
    require(12 <= start < end <= len(data)-width, "entry bounds")
    pos = start

    def byte():
        nonlocal pos
        require(pos < end, "truncated header")
        pos += 1
        return data[pos-1]

    b = byte()
    code = (b >> 4) & 7
    size, shift = b & 15, 4
    while b & 128:
        require(shift < 32, "oversized entry header")
        b = byte()
        size |= (b & 127) << shift
        shift += 7
    require(size <= LIMIT and code in (1, 2, 3, 4, 6, 7), "invalid entry")
    kind = ("", "commit", "tree", "blob", "tag", "", "OFS_DELTA", "REF_DELTA")[code]
    entry = dict(representation=kind, stored_size=size)
    if code == 6:
        b = byte()
        distance = b & 127
        while b & 128:
            require(pos-start < 12 and distance < start, "offset overflow")
            b = byte()
            distance = ((distance+1) << 7) | (b & 127)
        require(0 < distance <= start-12, "invalid distance")
        entry["base_offset"] = start-distance
    elif code == 7:
        require(pos+width < end, "short base")
        entry["base_id"] = data[pos:pos+width].hex()
        pos += width
    require(pos < end, "no compressed content")
    entry["header_hex"] = data[start:pos].hex()
    return entry


def bounded(path):
    require(path.is_file() and not path.is_symlink(), "unsafe fixture file")
    with path.open("rb") as f:
        data = f.read(FILE_LIMIT+1)
    require(len(data) <= FILE_LIMIT, "file limit")
    return data


def verify(fmt, cwd, name, expected, raw, row):
    width = WIDTH[fmt]//2
    data = bounded(cwd / (name+".pack"))
    index = bounded(cwd / (name+".idx"))
    require(len(data) >= 12+width and data[:4] == b"PACK", "signature")
    version = int.from_bytes(data[4:8], "big")
    count = int.from_bytes(data[8:12], "big")
    trailer = data[-width:]
    row.update(pack_sha512=digest(data), index_sha512=digest(index), signature="PACK",
               version=version, count=count, trailer=trailer.hex())
    require(version in (2, 3) and count == len(expected), "pack header")
    require(hashlib.new(fmt, data[:-width]).digest() == trailer and name.endswith(trailer.hex()),
            "pack checksum")
    require(index[-2*width:-width] == trailer and
            hashlib.new(fmt, index[:-width]).digest() == index[-width:], "index checksum")
    records = raw.decode("ascii").split("\n")
    entries = row["entries"] = {}
    offsets = {}
    for line in records[:count]:
        fields = line.split()
        require(len(fields) in (5, 7), "verify record")
        oid, kind, size, span, offset = fields[:5]
        require(oid in expected and oid not in entries and kind == expected[oid]["kind"],
                "pack membership/type")
        delta = len(fields) == 7
        offset = int(offset)
        require(offset not in offsets, "duplicate offset")
        offsets[offset] = oid
        entries[oid] = dict(offset=offset, span=int(span), reported_size=int(size),
                            depth=int(fields[5]) if delta else 0, base=fields[6] if delta else None)
    require(set(entries) == set(expected), "incomplete pack")
    require(records[-2:] == [name+".pack: ok", ""] and all(
        re.fullmatch(r"(non delta|chain length = \d+): \d+ objects?", s)
        for s in records[count:-2]), "verify summary")
    cursor = 12
    for offset, oid in sorted(offsets.items()):
        item = entries[oid]
        require(offset == cursor, "entry gap or overlap")
        cursor += item["span"]
        item.update(inspect_entry(data, offset, cursor, width))
        require(item["stored_size"] == item["reported_size"], "entry size")
        base = item["base"]
        if base is None:
            require(item["representation"] == expected[oid]["kind"] and
                    item["stored_size"] == expected[oid]["length"], "whole object")
        else:
            require(base in entries and expected[base]["kind"] == expected[oid]["kind"]
                    and item["depth"] == entries[base]["depth"]+1 and 0 < item["depth"] < count,
                    "delta chain")
            require(item.get("base_id") == base or offsets.get(item.get("base_offset")) == base,
                    "delta base mismatch")
    require(cursor == len(data)-width, "pack extent")


def scenarios(section, ids):
    main = set(section["canonical"])
    shared = {ids["variant0"], ids["variant5"]}
    yield "S01", main, []
    yield "S02", set(), [main]
    yield "S03", shared, [main-shared]
    yield "S04", set(), [main]
    yield "S05", set(), [main]
    yield "S06", shared, [main]
    yield "S07", shared, [main-{ids["empty"]}, main-{ids["binary"]}]
    for label in HISTORY:
        yield "S08-"+label, set(), [main | closure(section["objects"], [ids[label]])]


def exercise(git, cwd, fmt, section, key, loose, packs, result):
    commands = result["commands"] = {}

    def call(label, args, data=b"", refusal=False):
        row = commands[label] = {}
        status, out, err = invoke(row, git, cwd, args, data)
        if refusal and status == 128 and not out and err.startswith(b"fatal:") and any(
                word in err.lower() for word in (b"bad object", b"invalid object", b"corrupt object")):
            return None
        require((status, err) == (0, b""), label+" failed or emitted diagnostics")
        return out

    intended = Counter(x for group in [loose, *packs] for x in group)
    ids = sorted(intended)
    objects = {x: section["objects"][x] for x in ids}
    reachable = set(section["reachable"])
    require(set(section["canonical"]) <= set(ids) and set(ids)-reachable, "fixture scope")
    result.update(expected_loose=sorted(loose), expected_packs=[sorted(p) for p in packs],
                  expected_count=len(ids), expected_multiplicity=dict(intended), packs=[])
    require(not call("init", ["init", "-q", "--bare", "--template=", "--initial-branch=main",
                              "--object-format="+fmt]), "init response")
    require(call("format", ["rev-parse", "--show-object-format"]) == lines([fmt]), "format")
    db = cwd / "objects"
    paths = {}
    for oid, obj in objects.items():
        path = db / oid[:2] / oid[2:]
        path.parent.mkdir(exist_ok=True)
        with path.open("xb") as f:
            f.write(zlib.compress(frame(obj["kind"], payload(obj))))
        paths[oid] = path
    for ref, oid in section["roots"].items():
        require(not call(ref, ["update-ref", ref, oid]), "ref output")
    files = set()
    actual = Counter()
    for i, members in enumerate(packs):
        label = f"pack{i}"
        args = ["-c", "pack.writeReverseIndex=false", "pack-objects",
                "--no-reuse-delta", "--threads=1", "--depth=10",
                "--window=12" if key in ("S04", "S05") else "--window=0"]
        if key in ("S02", "S04"):
            args.append("--delta-base-offset")
        prefix = "objects/pack/pack"
        out = call(label, args+[prefix], lines(sorted(members)), key.startswith("S08"))
        if out is None:
            result.update(acceptance="rejected", candidate="unestablished", execution="PASS")
            return
        require(re.fullmatch(rb"[0-9a-f]{%d}\n" % WIDTH[fmt], out), "pack response")
        name = prefix+"-"+out[:-1].decode()
        require(name+".pack" not in files, "reused pack")
        files.update([name+".pack", name+".idx"])
        pack = dict(name=name)
        result["packs"].append(pack)
        raw = call(label+"/verify", ["verify-pack", "-v", name+".idx"])
        verify(fmt, cwd, name, {x: objects[x] for x in members}, raw, pack)
        actual.update(pack["entries"].keys())
    if key.startswith("S08"):
        result["acceptance"] = "accepted"
    require({str(p.relative_to(cwd)) for p in (db/"pack").iterdir()} == files, "pack files")
    for oid, path in paths.items():
        require(path.resolve() == path and path.parent.parent == db, "unsafe loose path")
        expected = frame(objects[oid]["kind"], payload(objects[oid]))
        require(bounded(path) == zlib.compress(expected), "loose content")
        if oid not in loose:
            require(actual[oid], "no verified pack copy")
            path.unlink()
    require(not list((db/"info").iterdir()), "unexpected object metadata")
    require(all(p.is_dir() and not p.is_symlink() and
                (p.name in ("info", "pack") or re.fullmatch("[0-9a-f]{2}", p.name))
                for p in db.iterdir()), "unexpected object directory")
    observed = sorted(p.parent.name+p.name for p in db.glob("??/*"))
    require(observed == sorted(loose), "loose membership")
    actual.update(observed)
    result.update(loose=observed, multiplicity=dict(actual))
    require(actual == intended, "physical multiplicity")
    result["physical"] = "verified"
    if key in ("S04", "S05"):
        pack = result["packs"][0]
        want = "OFS_DELTA" if key == "S04" else "REF_DELTA"
        hits = [x for x, e in pack["entries"].items() if e["representation"] == want
                and objects[x]["label"].startswith("variant")]
        result.update(requested=want, verified_variants=hits,
                      delta="established" if hits else "unestablished")
    result["representations"] = dict(Counter(
        entry["representation"] for p in result["packs"] for entry in p["entries"].values()))
    inventory(call("inventory", ["cat-file", "--batch-all-objects", "--batch-check"]),
              objects, result)
    for label, order in [("ordered", ids), ("reverse", ids[::-1]), ("repeat", ids+ids)]:
        raw = call(label, ["cat-file", "--batch"], lines(order))
        batch(fmt, objects, order, raw, commands[label])
    result["retrieval"] = "agreement"
    raw = call("walk", ["rev-list", "--objects", "--no-object-names", "--all"])
    walked = raw.decode("ascii").split("\n")
    require(walked.pop() == "" and sorted(walked) == sorted(reachable), "reachable set")
    result.update(walked=walked, reachability="agreement", execution="PASS",
                  candidate="unestablished" if result.get("delta") == "unestablished"
                  else "agreement")


def negative_checks():
    passed = []

    def reject(label, func, *args):
        try:
            func(*args)
        except ValueError:
            passed.append(label)
        else:
            raise AssertionError("accepted " + label)

    for fmt, (a, b) in VECTORS.items():
        objects = {a: dict(kind="blob", length=0, payload_sha512=retain(b"")),
                   b: dict(kind="blob", length=4, payload_sha512=retain(b"\0\xff\r\n"))}
        first, second = f"{b} blob 4\n".encode(), f"{a} blob 0\n".encode()
        good = b"".join(sorted([first, second]))
        inventory(good, objects, {})
        for label, raw in {
            "missing": first, "duplicate": good+second, "order": b"".join(sorted([first, second], reverse=True)),
            "unexpected": good.replace(a.encode(), b"0"*len(a)),
            "width": good[1:], "type": good.replace(b"blob", b"tree"),
            "length": good.replace(b" 4", b" 5"), "padding": good.replace(b" 4", b" 04"),
            "delimiter": good[:-1], "extra": good+b"\n", "malformed": good+b"?\n",
        }.items():
            reject(fmt+"/"+label, inventory, raw, objects, {})
        exact = first+b"\0\xff\r\n\n"
        batch(fmt, objects, [b], exact, {})
        for label, raw in [("header", exact[1:]), ("payload", exact.replace(b"\xff", b"x")),
                           ("truncated", exact[:-1]), ("trailing", exact+b"x")]:
            reject(fmt+"/batch/"+label, batch, fmt, objects, [b], raw, {})
        width = len(a)//2
        for label, header in [("reserved", b"\x50"), ("size", b"\x90"*8),
                              ("distance", b"\x60\x00"), ("continued", b"\x60\x80"),
                              ("short-ref", b"\x70"+bytes(width-1))]:
            reject(fmt+"/entry/"+label, inspect_entry, bytes(12)+header+bytes(width),
                   12, 12+len(header), width)
    return passed


def collect(report, executable):
    global streams, deadline
    deadline = time.monotonic()+STAGE
    streams = report["streams"] = {}
    report["negative_checks"] = negative_checks()
    plans = {fmt: catalog(fmt) for fmt in WIDTH}
    for fmt, (section, _) in plans.items():
        report["formats"][fmt] = section
    path = shutil.which(executable)
    require(path, "Git unavailable")
    git = Path(path).resolve(strict=True)
    report.update(git=str(git), git_sha512=file_digest(git))
    try:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            meta = root / "metadata"
            meta.mkdir()
            report["commands"] = {}
            for key, args in [("version", ["--version"]), ("build", ["version", "--build-options"])]:
                row = report["commands"][key] = {}
                status, out, err = invoke(row, git, meta, args)
                if key == "build" and (status or out.count(b"\n") < 2):
                    report[key] = "UNAVAILABLE"
                    continue
                require(not status and not err and out.startswith(b"git version "), "version")
                report[key] = out.decode("ascii")
            for fmt, (section, ids) in plans.items():
                results = section["scenarios"] = {}
                for key, loose, packs in scenarios(section, ids):
                    result = results[key] = dict(execution="FAIL", candidate="unavailable")
                    try:
                        with tempfile.TemporaryDirectory(dir=root) as directory:
                            cwd = Path(directory) / fmt
                            cwd.mkdir()
                            exercise(git, cwd, fmt, section, key, loose, packs, result)
                    except Exception as exc:
                        result.update(execution="FAIL", diagnostic=repr(exc))
                        print(fmt, key, exc, file=sys.stderr)
                section["execution"] = ("PASS" if all(r["execution"] == "PASS"
                                                     for r in results.values()) else "FAIL")
    finally:
        report["git_final_sha512"] = file_digest(git)
        require(report["git_final_sha512"] == report["git_sha512"], "Git digest changed")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--git", default="git", help="Git executable")
    cli.add_argument("--output", type=Path, required=True, help="new JSON file")
    args = cli.parse_args()
    docs = ["git-"+n for n in ("init", "config", "cat-file", "pack-objects", "verify-pack",
                                "rev-list", "rev-parse", "update-ref", "version")]
    report = dict(requirement="RCT-005", scope="exploratory", schema="object-inventory-v1",
                  started=now(), execution="FAIL", formats={}, stage_seconds=STAGE,
                  git_file_limit=FILE_LIMIT, git_address_limit=ADDRESS_LIMIT,
                  temporary_limit=TEMP_LIMIT, temporary_entries=TEMP_ENTRIES, stream_encoding="SHA512 -> base64(zlib(bytes))",
                  git=None, version=None, build=None, git_sha512=None, git_final_sha512=None,
                  system=platform.system(), release=platform.release(), machine=platform.machine(),
                  python=sys.version, implementation=platform.python_implementation(),
                  environment=ENV, repository_environment={"GIT_DIR": "."},
                  timeout_seconds=TIMEOUT, stream_limit=LIMIT, program_sha512=file_digest(Path(__file__)),
                  documentation=[f"https://github.com/git/git/blob/v2.43.0/Documentation/{name}.txt"
                                 for name in docs + ["gitformat-pack", "gitrepository-layout", "rev-list-options"]],
                  limitations=["Exploratory only. No admission or qualification.",
                               "Trusted Git, no OS sandbox, aggregate quota or dependency binding.",
                               "Delta choice heuristic. SHA-256 verify-pack wording and other builds need review.",
                               "Unsigned local fixtures only. No alternate stores or live changes."])
    try:
        with args.output.open("x", encoding="utf8") as target:
            try:
                if sys.platform == "linux" and hasattr(platform, "freedesktop_os_release"):
                    try:
                        report["distribution"] = platform.freedesktop_os_release().get("PRETTY_NAME")
                    except OSError:
                        report["distribution"] = "UNAVAILABLE"
                collect(report, args.git)
                if all(report["formats"][fmt]["execution"] == "PASS" for fmt in WIDTH):
                    for key, encoded in streams.items():
                        require(digest(zlib.decompress(base64.b64decode(encoded))) == key,
                                "evidence digest mismatch")
                    report["execution"] = "PASS"
            except Exception as exc:
                report["diagnostic"] = repr(exc)
                print(exc, file=sys.stderr)
            report["completed"] = now()
            json.dump(report, target, indent=2, sort_keys=True)
            target.write("\n")
    except OSError as exc:
        cli.error(str(exc))
    print(report["execution"], args.output)
    return int(report["execution"] != "PASS")


if __name__ == "__main__":
    sys.exit(main())
