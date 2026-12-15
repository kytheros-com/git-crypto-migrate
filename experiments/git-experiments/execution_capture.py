"""RCT-011 follow-up. Synthetic closed-format storage, read-only Git captures."""
import argparse
import base64
from collections import Counter
import hashlib
import json
from pathlib import Path
import platform
import re
import struct
import sys
import tempfile
import time
import zlib

import execution_isolation as iso

physical, inv, require = iso.physical, iso.inv, iso.require
HEAD = b"ref: refs/heads/main\n"
PLACEHOLDER = b"ref: refs/heads/unborn\n"
TYPES = ("", "commit", "tree", "blob", "tag")
INDEX = b"\xfftOc\0\0\0\2"
CONFIG = (rb"\[core\]\n\trepositoryformatversion = ([01])\n\tfilemode = true\n"
          rb"\tbare = (true|false)\n(?:\[extensions\]\n\tobjectformat = (sha1|sha256)\n)?")
STYLES = ("loose", "whole", "ofs", "ref", "multi", "mixed", "duplicate", "overlap", "empty")


def determine(raw, bare):
    m = re.fullmatch(CONFIG, raw) if len(raw) <= 256 else None
    require(m is not None, "unsupported configuration")
    version, layout, declared = m.groups()
    require((layout == b"true") == bare, "layout conflict")
    require(not declared or version == b"1", "extension in version zero")
    return dict(format=(declared or b"sha1").decode(), explicit=bool(declared),
                version=int(version), bare=bare)


def oracle(fmt):
    objects, tip = iso.fixture(fmt)
    chain = []
    for body in (b"a\nbX", b"a\nbY", b"a\nb\n"):
        oid = physical.native(fmt, "blob", body)
        chain.append(oid)
        objects.setdefault(oid, dict(kind="blob", length=len(body), payload_sha512=inv.retain(body),
                                     structure=[], edges=[]))
    return {oid: objects[oid] for oid in chain+list(objects)}, tip


def plan(style, ids):
    if style in ("empty", "loose"):
        return ids, []
    if style == "multi":
        return [], [ids[:6], ids[6:]]
    if style == "mixed":
        return ids[:3], [ids[3:]]
    if style == "duplicate":
        return ids[:3], [ids]
    if style == "overlap":
        return [], [ids[:-1], ids[1:]]
    return [], [ids]


def u32(n):
    return struct.pack(">I", n)


def checksum(fmt, data):
    return hashlib.new(fmt, data).digest()


def pack(fmt, objects, ids, style):
    """Write a tiny v2 pack and v2 index directly. First two deltas use short distances."""
    data = b"PACK"+u32(2)+u32(len(ids))
    rows = {}
    for i, oid in enumerate(ids):
        obj = objects[oid]
        payload = inv.payload(obj)
        code, prefix = TYPES.index(obj["kind"]), b""
        if style in ("ofs", "ref") and i in (1, 2):
            base = ids[i-1]
            distance = len(data)-rows[base][0]
            require(distance < 128, "short OFS")
            code, prefix = (6, bytes([distance])) if style == "ofs" else (7, bytes.fromhex(base))
            # Source and target sizes 4, copy first 3 bytes, insert final byte.
            payload = bytes([4, 4, 0x90, 3, 1])+payload[-1:]
        n = len(payload)
        header = bytearray([(code << 4) | (n & 15)])
        n >>= 4
        while n:
            header[-1] |= 128
            header.append(n & 127)
            n >>= 7
        entry = bytes(header)+prefix+zlib.compress(payload)
        rows[oid] = len(data), zlib.crc32(entry)
        data += entry
    trailer = checksum(fmt, data)
    order = sorted(rows)
    idx = INDEX+b"".join(u32(sum(int(x[:2], 16) <= b for x in order)) for b in range(256))
    idx += b"".join(bytes.fromhex(x) for x in order)
    for field in (1, 0):
        idx += b"".join(u32(rows[x][field]) for x in order)
    idx += trailer
    name = "objects/pack/pack-"+trailer.hex()
    return {name+".pack": data+trailer, name+".idx": idx+checksum(fmt, idx)}


def storage(fmt, objects, style):
    loose, packs = plan(style, list(objects))
    files = {iso.loose(o): zlib.compress(inv.frame(objects[o]["kind"], inv.payload(objects[o])))
             for o in loose}
    for group in packs:
        files.update(pack(fmt, objects, group, style))
    return files


def inflate(data):
    z = zlib.decompressobj()
    raw = z.decompress(data, inv.LIMIT)
    require(z.eof and not z.unused_data and len(raw) < inv.LIMIT, "compressed extent")
    return raw


def unpack(fmt, path, data, idx):
    """Inspect physical entries without Git, fixture IDs or intended representation."""
    w = inv.WIDTH[fmt]//2
    require(data[:8] == b"PACK\0\0\0\2" and len(data) >= 12+w, "pack header")
    n = int.from_bytes(data[8:12], "big")
    require(0 < n <= 32 and len(idx) == 1032+n*(w+8)+2*w and idx[:8] == INDEX, "v2 index")
    trailer = checksum(fmt, data[:-w])
    require(trailer == data[-w:] == idx[-2*w:-w] and path == "objects/pack/pack-"+trailer.hex()+".pack",
            "pack checksum")
    require(checksum(fmt, idx[:-w]) == idx[-w:], "index checksum")
    keys = [idx[p:p+w] for p in range(1032, 1032+n*w, w)]
    require(keys == sorted(set(keys)), "index order")
    counts = Counter(k[0] for k in keys)
    total = 0
    for i, value in enumerate(struct.unpack_from(">256I", idx, 8)):
        total += counts[i]
        require(value == total, "fanout")
    pos = 1032+n*w
    crc = struct.unpack_from(f">{n}I", idx, pos)
    offsets = struct.unpack_from(f">{n}I", idx, pos+4*n)
    require(min(offsets) == 12 and len(set(offsets)) == n, "index offsets")
    order = sorted(offsets)+[len(data)-w]
    by_offset = {p: k.hex() for p, k in zip(offsets, keys)}
    entries, bodies = {}, {}
    for start, end in zip(order, order[1:]):
        oid = by_offset[start]
        item = inv.inspect_entry(data, start, end, w)
        require(zlib.crc32(data[start:end]) == crc[offsets.index(start)], "entry CRC")
        body = inflate(data[start+len(item["header_hex"])//2:end])
        require(len(body) == item["stored_size"], "stored length")
        kind, depth = item["representation"], 0
        if kind in ("OFS_DELTA", "REF_DELTA"):
            base = item.get("base_id", by_offset.get(item.get("base_offset")))
            require(base in bodies, "nonlocal or forward delta")
            kind, previous = bodies[base]
            depth = entries[base]["depth"]+1
            require(depth <= 2 and len(body) == 6 and len(previous) == body[0] == 4
                    and body[1:5] == b"\x04\x90\x03\x01", "unsupported delta program")
            body = previous[:3]+body[5:]
            item["base"] = base
        require(physical.native(fmt, kind, body) == oid, "packed native hash")
        bodies[oid] = kind, body
        entries[oid] = dict(item, offset=start, span=end-start, depth=depth, kind=kind,
                            length=len(body), payload_sha512=inv.retain(body))
    return entries, bodies


def inspect_store(fmt, files):
    entries, bodies, copies = {}, {}, Counter()

    def record(oid, kind, body):
        require(bodies.setdefault(oid, (kind, body)) == (kind, body), "conflicting copies")
        copies[oid] += 1

    for path, raw in files.items():
        if path.endswith(".idx"):
            require(path[:-4]+".pack" in files, "orphan index")
        elif path.endswith(".pack"):
            index = path[:-5]+".idx"
            require(index in files, "missing index")
            entries[path], members = unpack(fmt, path, raw, files[index])
            for oid, (kind, body) in members.items():
                record(oid, kind, body)
        else:
            require(re.fullmatch(r"objects/[0-9a-f]{2}/[0-9a-f]+", path), "unsupported storage")
            frame = inflate(raw)
            head, sep, body = frame.partition(b"\0")
            kind = head.split(b" ")[0].decode("ascii")
            require(sep and kind in TYPES[1:] and frame == inv.frame(kind, body), "loose framing")
            oid = checksum(fmt, frame).hex()
            require(path == iso.loose(oid), "loose native hash")
            record(oid, kind, body)
    return dict(packs=entries, copies=dict(copies)), bodies


def check_storage(style, objects, evidence, bodies):
    loose, packs = plan(style, list(objects))
    require(set(bodies) == set(objects), "physical inventory")
    expected = Counter(loose)
    for members in packs:
        expected.update(members)
    require(evidence["copies"] == expected, "physical copies")
    actual = list(evidence["packs"].values())
    require(sorted(sorted(p) for p in actual) == sorted(sorted(p) for p in packs), "pack membership")
    for pack_entries in actual:
        for oid, entry in pack_entries.items():
            target = objects[oid]["kind"]
            depth = list(objects).index(oid)
            if style in ("ofs", "ref") and depth in (1, 2):
                target = style.upper()+"_DELTA"
                require(entry["depth"] == depth and entry["base"] == list(objects)[depth-1], "chain")
            require(entry["representation"] == target, "representation")
    for oid, obj in objects.items():
        require(bodies[oid] == (obj["kind"], inv.payload(obj)), "physical payload")


def install(root, files):
    for name in ("objects", "refs"):
        (root/name).mkdir(parents=True)
    for name, data in files.items():
        iso.put(root, name, data)


def contents(root):
    snap = iso.snapshot(root)
    files = {k: inv.bounded(root/k) for k, (_, key) in snap.items() if key is not None}
    dirs = {"objects", "refs"} | {str(p) for k in files for p in Path(k).parents if str(p) != "."}
    require(set(snap) == set(files) | dirs, "layout entries")
    return files


def inspect_source(root):
    # Only disposable fixture trees. Do not discover parent repos or follow gitfiles.
    iso.snapshot(root)
    bare = not (root/".git").exists()
    repo = root if bare else root/".git"
    require(bare or repo.is_dir() and list(root.iterdir()) == [repo], "layout")
    files = contents(repo)
    meta = determine(files.pop("config", b""), bare)
    require(files.pop("HEAD", None) == HEAD, "source HEAD")
    tip = files.pop(iso.MAIN, None)
    roots = []
    if tip is not None:
        require(re.fullmatch(rb"[0-9a-f]{%d}\n" % inv.WIDTH[meta["format"]], tip), "tip")
        roots.append(tip[:-1].decode())
    evidence, bodies = inspect_store(meta["format"], files)
    require(all(o in bodies and bodies[o][0] == "commit" for o in roots), "root target")
    return meta, roots, files, evidence, bodies


def check_format(meta, fmt, bare, version, explicit):
    require(meta == dict(format=fmt, bare=bare, version=version, explicit=explicit),
            "source format or layout")


def unchanged(before, after):
    require(before == after, "source mutation")


def verify_capture(dst, expected):
    require(contents(dst) == expected, "capture differs")


def check_rows(fmt, objects, roots, raw):
    ids = sorted(objects)
    inv.batch(fmt, objects, ids, raw, {})
    rows = physical.responses(fmt, objects, ids, raw, True)
    graph = {}
    for row in rows:
        oid = row["requested"]
        require(row["physical"] and row["structure"] == objects[oid]["structure"], "native structure")
        graph[oid] = dict(edges=[e["oid"] for e in row["structure"]])
    reached = inv.closure(graph, roots)
    require(reached == inv.closure(objects, roots), "closure")
    return dict(rows=rows, reachable=sorted(reached), unreachable=sorted(set(ids)-reached))


def readers(report, dst, fmt, objects, roots, label, result):
    first, before = len(report["commands"]), report["bytes"]
    if label == "A":
        listing = iso.run(report, dst, physical.ALL)
        if objects:
            inv.inventory(listing, objects, result)
        else:
            require(not listing, "nonempty listing")
            result["order"] = []
        raw = iso.run(report, dst, ["cat-file", "--batch"], inv.lines(result["order"]))
    else:
        raw = iso.run(report, dst, ["cat-file", "--batch-all-objects", "--batch"])
    result.update(first=first+1, calls=len(report["commands"])-first, stream_bytes=report["bytes"]-before,
                  verified=check_rows(fmt, objects, roots, raw), inventory="verified against physical set",
                  payload_identity="verified", reconstruction="verified")


def measure(report, case):
    stat = {}
    inv.check_storage(Path(report["root"]), stat)
    case["peak_sample_bytes"] = max(case.get("peak_sample_bytes", 0), stat["temporary_bytes"])


def total_bytes(root):
    return sum(p.stat().st_size for p in root.rglob("*") if p.is_file())


def exercise(report, root, fmt, style, bare, case):
    objects, tip = oracle(fmt) if style != "empty" else ({}, None)
    original = iso.config(fmt, bare)
    if fmt == "sha1" and style in ("ref", "mixed"):
        original = original.replace(b"version = 0", b"version = 1")+b"[extensions]\n\tobjectformat = sha1\n"
    if fmt == "sha1" and style == "whole":
        original = original.replace(b"version = 0", b"version = 1")
    src, dst = root/"original", root/"capture"
    fixture = dict(storage(fmt, objects, style), config=original, HEAD=HEAD)
    if tip:
        fixture[iso.MAIN] = inv.lines([tip])
    install(src if bare else src/".git", fixture)
    case.update(source_before=iso.snapshot(src), source_bytes=total_bytes(src), first=len(report["commands"])+1,
                oracle=objects, expected_tip=tip, logical_payload_bytes=sum(o["length"] for o in objects.values()))
    try:
        meta, roots, files, evidence, bodies = inspect_source(src)
        explicit = fmt == "sha256" or style in ("ref", "mixed")
        check_format(meta, fmt, bare, int(explicit or style == "whole"), explicit)
        require(roots == ([tip] if tip else []), "reference inventory")
        check_storage(style, objects, evidence, bodies)
        case.update(source_format=meta, format_established=True, reference_roots=roots, storage=evidence,
                    physical_copies=sum(evidence["copies"].values()), logical_objects=len(bodies),
                    object_storage_bytes=sum(map(len, files.values())), storage_established=True)
        config = iso.config(meta["format"], True).replace(b"\tfilemode = true\n", b"")
        generated = dict(files, config=config, HEAD=PLACEHOLDER)
        install(dst, generated)
        verify_capture(dst, generated)
        case.update(capture_before=iso.snapshot(dst), capture_bytes=total_bytes(dst))
        measure(report, case)
        require(iso.run(report, dst, ["rev-parse", "--show-object-format"]) == inv.lines([fmt]),
                "capture format")
        for label in ("A", "B"):
            case[label] = {}
            readers(report, dst, fmt, objects, roots, label, case[label])
            measure(report, case)
            validate_result(case[label], evidence["copies"], roots)
        require(case["A"]["verified"] == case["B"]["verified"], "reader disagreement")
        verify_capture(dst, generated)
        case["capture_after"] = iso.snapshot(dst)
        require(case["capture_after"] == case["capture_before"], "capture mutation")
        case.update(last=len(report["commands"]), inventory="complete against oracle",
                    payload="verified", structure="verified")
    finally:
        case["source_after"] = iso.snapshot(src)
        unchanged(case["source_before"], case["source_after"])


def reject(report, label, reason, test, *args):
    try:
        test(*args)
    except ValueError as exc:
        require(str(exc) == reason, "unexpected rejection "+str(exc))
        report["controls"][label] = reason
    else:
        raise ValueError("accepted "+label)


def negative_sources(report, root):
    canonical = iso.config("sha1", True)
    sha256 = iso.config("sha256", True)
    objects, tip = oracle("sha1")
    packed = storage("sha1", objects, "whole")
    loose = storage("sha1", objects, "loose")
    pack_path, index_path = packed
    configs = {
        "version zero extension": (canonical+b"[extensions]\n\tobjectformat = sha1\n", "extension in version zero"),
        "layout conflict": (iso.config("sha1", False), "layout conflict"),
        "unknown version": (canonical.replace(b"= 0", b"= 2"), "unsupported configuration"),
        "unknown extension": (sha256+b"\tunknown = true\n", "unsupported configuration"),
        "duplicate": (sha256+b"\tobjectformat = sha1\n", "unsupported configuration"),
        "incomplete": (b"[core]\n", "unsupported configuration"),
        "include": (canonical+b"[include]\n\tpath = unused\n", "unsupported configuration"),
        "partial": (sha256+b"\tpartialclone = inert\n", "unsupported configuration"),
        "oversize": (canonical+b" "*257, "unsupported configuration"),
    }
    cases = {label: (dict(config=data, HEAD=HEAD), reason) for label, (data, reason) in configs.items()}
    cases.update({
        "no configuration": (dict(HEAD=HEAD), "unsupported configuration"),
        "missing HEAD": (dict(config=canonical), "source HEAD"),
        "wrong physical hash": (dict(loose, config=sha256, HEAD=HEAD), "loose native hash"),
        "missing tip": ({iso.MAIN: inv.lines([tip])}, "root target"),
        "alternate": ({"objects/info/alternates": b"../unused\n"}, "unsupported storage"),
        "promisor": ({pack_path[:-5]+".promisor": b""}, "unsupported storage"),
        "linked": ({"commondir": b"unused\n"}, "unsupported storage"),
        "shallow": ({"shallow": inv.lines([tip])}, "unsupported storage"),
        "missing index": ({pack_path: packed[pack_path]}, "missing index"),
        "missing pack": ({index_path: packed[index_path]}, "orphan index"),
        "damaged pack": (dict(packed, **{pack_path: packed[pack_path][:-1]}), "pack checksum"),
        "damaged index": (dict(packed, **{index_path: packed[index_path][:-1]+bytes(
            [packed[index_path][-1] ^ 1])}), "index checksum"),
    })
    # Recompute the index checksum after each structural fault so it cannot
    # short-circuit the independent fanout, CRC and offset checks.
    for label, pos, reason in [("fanout", 11, "fanout"),
                               ("CRC", 1032+20*len(objects), "entry CRC"),
                               ("offset", 1032+24*len(objects), "index offsets")]:
        altered = bytearray(packed[index_path][:-20])
        if label == "offset":
            altered[pos:pos+4] = u32(0)
        else:
            altered[pos] ^= 1
        damaged = dict(packed)
        damaged[index_path] = bytes(altered)+checksum("sha1", altered)
        cases[label] = damaged, reason
    for label, (files, reason) in cases.items():
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            src = Path(tmp)
            if "config" not in files and "HEAD" not in files:
                files.update(config=canonical, HEAD=HEAD)
            install(src, files)
            before = iso.snapshot(src)
            reject(report, label, reason, inspect_source, src)
            require(iso.snapshot(src) == before, "negative mutation")
            report["negative_sources"][label] = dict(snapshot=before, admission="reject", calls=0)
            measure(report, report)


def validate_result(result, copies, roots):
    require(result.get("inventory") == "verified against physical set"
            and result.get("payload_identity") == result.get("reconstruction") == "verified",
            "verification missing")
    verified = result["verified"]
    require([r["rehashed"] for r in verified["rows"]] == sorted(copies), "inventory mismatch")
    reached, other = set(verified["reachable"]), set(verified["unreachable"])
    require(set(roots) <= reached and not reached & other and reached | other == set(copies), "partition")


def assurance(status):
    require(status == "complete", "incomplete isolation")


def controls(report, root):
    objects, tip = oracle("sha1")
    ids = sorted(objects)
    wrong = dict(determine(iso.config("sha1", True), True), format="sha256")
    reject(report, "wrong determination", "source format or layout", check_format, wrong, "sha1", True, 0, False)
    evidence, bodies = inspect_store("sha1", storage("sha1", objects, "whole"))
    reject(report, "wrong classification", "chain", check_storage, "ofs", objects, evidence, bodies)
    for label, bad in [("absent", dict(list(bodies.items())[1:])), ("extra", dict(bodies, extra=("blob", b"x")))]:
        reject(report, label, "physical inventory", check_storage, "whole", objects, evidence, bad)
    frames = {}
    for oid in ids:
        obj = objects[oid]
        frames[oid] = inv.lines([f"{oid} {obj['kind']} {obj['length']}"])+inv.payload(obj)+b"\n"
    good = b"".join(frames.values())
    checked = check_rows("sha1", objects, [tip], good)
    oid = ids[0]
    for label, old, new in [("wrong ID", oid.encode(), b"0"*40),
                            ("type", objects[oid]["kind"].encode(), b"invalid"),
                            ("length", b" "+str(objects[oid]["length"]).encode()+b"\n", b" 999\n")]:
        reject(report, label, "batch header "+oid, check_rows, "sha1", objects, [tip], good.replace(old, new, 1))
    reject(report, "wrong bytes", "batch payload "+oid, check_rows, "sha1", objects, [tip],
           good.replace(inv.payload(objects[oid]), b"!"*objects[oid]["length"], 1))
    missing = checked["unreachable"][0]
    reject(report, "omitted unreachable", "batch header "+missing, check_rows, "sha1", objects, [tip],
           good.replace(frames[missing], b"", 1))
    altered = dict(objects)
    edges = objects[tip]["structure"]
    altered[tip] = dict(objects[tip], structure=[edges[0], edges[2], edges[1]])
    reject(report, "parent order", "payload/edge mismatch", check_rows, "sha1", altered, [tip], good)
    assurance("complete")
    reject(report, "isolation", "incomplete isolation", assurance, "partial")
    reduced = dict(verified=checked, payload_identity="verified", reconstruction="verified")
    reject(report, "reduced B", "verification missing", validate_result, reduced, evidence["copies"], [tip])
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        dst = Path(tmp)
        expected = dict(storage("sha1", objects, "loose"), config=iso.config("sha1", True), HEAD=PLACEHOLDER)
        install(dst, expected)
        verify_capture(dst, expected)
        before = iso.snapshot(dst)
        (dst/iso.loose(missing)).unlink()
        parent = (dst/iso.loose(missing)).parent
        if not any(parent.iterdir()):
            parent.rmdir()
        reject(report, "incomplete capture", "capture differs", verify_capture, dst, expected)
        iso.put(dst, iso.loose(missing), expected[iso.loose(missing)])
        iso.put(dst, "hooks/inert", b"")
        reject(report, "contamination", "capture differs", verify_capture, dst, expected)
        reject(report, "mutation", "source mutation", unchanged, before, iso.snapshot(dst))
        measure(report, report)


def collect(report):
    inv.deadline = time.monotonic()+iso.STAGE
    inv.streams = report["streams"]
    with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
        root = Path(tmp)
        report["root"] = tmp
        iso.preflight(report, root)
        report["distribution"] = platform.freedesktop_os_release()["PRETTY_NAME"]
        require(report["distribution"] == "Ubuntu 24.04.5 LTS", "outside Ubuntu profile")
        report["git_sha512"] = inv.file_digest(iso.GIT)
        require(iso.GIT.resolve(strict=True) == iso.GIT and report["git_sha512"] == iso.IDENTITY, "Git identity")
        meta = root/"metadata"
        meta.mkdir()
        report["version"] = iso.run(report, meta, ["--version"]).decode()
        require(report["version"] == physical.UBUNTU[1], "version")
        report["build"] = iso.run(report, meta, ["version", "--build-options"]).decode()
        negative_sources(report, root)
        controls(report, root)
        for fmt in inv.WIDTH:
            for i, style in enumerate(STYLES):
                layouts = (False, True) if style == "empty" else ((i % 2 == 0) == (fmt == "sha1"),)
                for bare in layouts:
                    case = dict(format=fmt, style=style, bare=bare, execution="FAIL", admission="reject",
                                format_established=False, storage_established=False, inventory="unknown", payload="unknown", structure="unknown")
                    report["cases"].append(case)
                    with tempfile.TemporaryDirectory(dir=root) as work:
                        exercise(report, Path(work), fmt, style, bare, case)
                    case["execution"] = "PASS"
                    report["peak_sample_bytes"] = max(report["peak_sample_bytes"], case["peak_sample_bytes"])
    report["git_final_sha512"] = inv.file_digest(iso.GIT)
    require(report["git_final_sha512"] == iso.IDENTITY, "identity")
    for row in report["commands"]:
        iso.validate_candidate(row)
        require(not row["writable"], "write grant")
    for key, data in inv.streams.items():
        require(inv.digest(zlib.decompress(base64.b64decode(data, validate=True))) == key, "stream")
    require(time.monotonic() <= inv.deadline, "stage")
    require(len(report["cases"]) == 20 and len(report["controls"]) == 39, "missing measurement")
    report["comparison"] = {
        label: {k: sum(c[label][k] for c in report["cases"]) for k in ("calls", "stream_bytes")}
        for label in ("A", "B")}
    report.update(execution="PASS", isolation="partial", attempts="no fatal candidate trap observed",
                  admission_reasons=["incomplete observation", "unqualified storage grammar",
                                     "unqualified resource enforcement"], resource_limit_failures=[])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--git", choices=[str(iso.GIT)], default=str(iso.GIT))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        out = args.output.open("x", encoding="utf8")
    except OSError as exc:
        parser.error(str(exc))
    with out:
        report = dict(schema="execution-capture-v1", started=inv.now(), requirement="RCT-011",
                      scope="exploratory", git=args.git, system=sys.platform, release=platform.release(),
                      machine=platform.machine(), python=sys.version, execution="FAIL", admission="reject",
                      isolation="unestablished", probes={}, commands=[], bytes=0, controls={}, streams={},
                      negative_sources={}, cases=[], deny_syscalls=iso.DENY,
                      runtime_reads=[*iso.LIBS, "/dev/null", "/dev/urandom"],
                      limitations=["No complete attempt trace", "Fixture grammar only",
                                   "No aggregate kernel storage quota or hard cleanup deadline"],
                      limits=dict(seconds=iso.STAGE, calls=iso.CAP, timeout=inv.TIMEOUT, cleanup_seconds=2,
                                  streams=iso.BUDGET, stream=inv.LIMIT, file=inv.FILE_LIMIT,
                                  address=inv.ADDRESS_LIMIT, entries=inv.TEMP_ENTRIES, temp=inv.TEMP_LIMIT))
        try:
            report["modules"] = {p.name: inv.file_digest(p) for p in map(
                Path, (__file__, iso.__file__, physical.__file__, inv.__file__))}
            collect(report)
        except Exception as exc:
            report.update(error=repr(exc), failure="infrastructure or unexpected measurement",
                          resource_limit_failures="unestablished, inspect error and last command")
            print(exc, file=sys.stderr)
        report.update(completed=inv.now(), calls=len(report["commands"]))
        json.dump(report, out, sort_keys=True, separators=(",", ":"))
        out.write("\n")
    print(report["calls"], "Git calls", report["execution"], report["admission"])
    return int(report["execution"] != "PASS")


if __name__ == "__main__":
    sys.exit(main())
