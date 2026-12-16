"""Experimental MTME v1 checks for the bounded v2 acceleration fixtures."""
import hashlib
import re
import struct

import audit_acceleration as a

require, inv, iso = a.require, a.inv, a.iso


def native(fmt, raw):
    return hashlib.new(fmt, raw).digest()


def timetable(unreachable):
    # Deliberately neither ascending nor descending by OID. Avoid expiry during setup.
    require(len(unreachable) == 3, "timestamp fixture")
    return dict(zip(sorted(unreachable), (2000000101, 2000000000, 2000000057)))


def validate(fmt, files, path):
    w = hashlib.new(fmt).digest_size
    require(re.fullmatch(r"objects/pack/pack-[0-9a-f]{%d}\.mtimes" % (2*w), path), "filename")
    stem = path[:-7]
    require(stem+".pack" in files, "missing pack")
    require(stem+".idx" in files, "missing index")
    pack, index, raw = (files[stem+suffix] for suffix in (".pack", ".idx", ".mtimes"))
    require(len(index) >= 1032 and len(pack) >= 12, "short pair")
    n = int.from_bytes(pack[8:12], "big")
    count = int.from_bytes(index[1028:1032], "big")
    require(n == count, "index count")
    entries, _ = a.pack(fmt, stem+".pack", pack, index)
    require(len(entries) == n, "pack count")
    require(len(raw) == 12+4*n+2*w, "metadata length")
    magic, version, algorithm = struct.unpack_from(">4sII", raw)
    require(magic == b"MTME", "magic")
    require(version == 1, "version")
    require(algorithm == {"sha1": 1, "sha256": 2}[fmt], "algorithm")
    require(raw[-w:] == native(fmt, raw[:-w]), "metadata checksum")
    require(raw[-2*w:-w] == pack[-w:], "pack association")
    stamps = {}
    for i, oid in enumerate(sorted(entries)):
        pos = 1032+i*w
        require(index[pos:pos+w].hex() == oid, "index position")
        stamps[oid] = struct.unpack_from(">I", raw, 12+4*i)[0]
    return dict(length=len(raw), sha512=a.old.sha(raw), timestamps=stamps,
                pack_count=n, index_count=count)


def examine(fmt, bare, data, expected, tip, tag):
    tables = {p: validate(fmt, data, p) for p in data if p.endswith(".mtimes")}
    rest = {p: v for p, v in data.items() if p not in tables}
    state = a.inspect(fmt, bare, rest, expected, tip, tag)
    clean = a.projected(rest, state["candidates"].values(), fmt, bare)
    return tables, state, clean


def augment(fmt, data, objects, hidden):
    """Make two more overlapping packs before freezing, never rewrite the Git pair."""
    extra = {}
    visible = sorted(set(objects)-set(hidden))
    for ids in (visible[:3], sorted(hidden)[:2][::-1]):
        pair = a.pi.cap.pack(fmt, objects, ids, "whole")
        extra.update(pair)
        if len(ids) == 2:
            path = next(p for p in pair if p.endswith(".pack"))
            prefix = b"MTME"+struct.pack(">IIII", 1, 1 if fmt == "sha1" else 2, 0, 0xffffffff)
            prefix += bytes.fromhex(path.split("pack-")[-1][:-5])
            extra[path[:-5]+".mtimes"] = prefix+native(fmt, prefix)
    extra.update(a.pi.cap.storage(fmt, {visible[0]: objects[visible[0]]}, "loose"))
    require(not set(data).intersection(extra), "overlap path")
    return {**data, **extra}


def resolutions(state):
    ids = sorted(state["occurrences"])
    result = {}
    for oid in sorted(set(ids)-set(state["closure"])):
        result[oid] = {token: [k for k in ids if k.startswith(token)] for token in (oid[:4], oid)}
    require(len(result) == 3, "resolution")
    return result


def controls(fmt, bare, data, expected, tip, tag, main, ordinary):
    w = inv.WIDTH[fmt]//2
    raw = data[main]
    stem = main[:-7]
    results = {}

    def check(files):
        if main in files:
            validate(fmt, files, main)
        examine(fmt, bare, files, expected, tip, tag)
        require(files == data, "commitment")

    def negative(name, reason, files):
        check(data)
        require(files != data, "identity "+name)
        try:
            check(files)
        except ValueError as exc:
            require(str(exc) == reason, name+" unexpected rejection: "+str(exc))
            results[name] = reason
            return
        raise ValueError("false success "+name)

    def with_checksum(prefix):
        return prefix+native(fmt, prefix)

    def replace(path, value):
        return {**data, path: value}

    def omit(*paths):
        return {k: v for k, v in data.items() if k not in paths}

    for suffix, reason in ((".idx", "missing index"), (".pack", "missing pack")):
        negative(reason, reason, omit(stem+suffix))
    negative("bad name", "filename", {**omit(main), stem+"X.mtimes": raw})
    negative("wrong pack", "pack association", {**omit(main), ordinary+".mtimes": raw})
    for offset, value, label in ((0, b"MTMX", "magic"), (4, 2, "version"),
                                 (8, 2 if fmt == "sha1" else 1, "algorithm")):
        word = value if isinstance(value, bytes) else struct.pack(">I", value)
        negative(label, label, replace(main, with_checksum(raw[:offset]+word+raw[offset+4:-w])))
    negative("missing timestamp", "metadata length", replace(main, with_checksum(raw[:12]+raw[16:-w])))
    negative("truncated", "metadata length", replace(main, raw[:-1]))
    negative("surplus", "metadata length", replace(main, raw+b"x"))
    idx = data[stem+".idx"]
    changed = idx[:1028]+struct.pack(">I", 2)+idx[1032:-w]
    negative("fanout count", "index count", replace(stem+".idx", with_checksum(changed)))
    pack = data[stem+".pack"]
    for path, body, reason in ((stem+".pack", pack, "pack identity"), (main, raw, "metadata checksum")):
        negative(reason, reason, replace(path, body[:-1]+bytes([body[-1] ^ 1])))
    negative("embedded checksum", "pack association",
             replace(main, with_checksum(raw[:-2*w]+bytes(w))))
    # Positive structural controls. Values need not be truthful historical times.
    for name, stamps in (("boundaries", (0, 2147483648, 4294967295)),
                         ("permutation", tuple(reversed(struct.unpack_from(">III", raw, 12))))):
        modified = replace(main, with_checksum(raw[:12]+struct.pack(">III", *stamps)+raw[24:-w]))
        table = validate(fmt, modified, main)
        require(list(table["timestamps"].values()) == list(stamps), "timestamp positions")
        negative(name, "commitment", modified)
    negative("omit metadata", "commitment", omit(main))
    negative("omit redundant pack", "commitment", omit(ordinary+".pack", ordinary+".idx"))
    loose = next(p for p in data if re.match("objects/[a-f0-9]{2}/", p))
    negative("omit loose", "commitment", omit(loose))
    for label, target in (("unreachable", stem), ("reachable", next(
            p[:-5] for p, v in data.items() if p.endswith(".pack") and int.from_bytes(v[8:12], "big") == 11))):
        negative(label, "L", omit(*(p for p in data if p.startswith(target+"."))))
    return results


def assess(fmt, bare, gc, data, expected, tip, tag):
    original, state, _ = examine(fmt, bare, gc, expected, tip, tag)
    require(len(original) == 1 and all(data[k] == v for k, v in gc.items()), "gc provenance")
    main = next(iter(original))
    hidden = sorted(set(expected)-set(state["closure"]))
    require(original[main]["timestamps"] == timetable(hidden), "fixture time order")
    tables, census, clean = examine(fmt, bare, data, expected, tip, tag)
    extra = set(data)-set(gc)
    ordinary = next(p[:-5] for p in extra if p.endswith(".pack") and p[:-5]+".mtimes" not in extra)
    visible = sorted(set(expected)-set(hidden))
    small = next(p for p in extra if p.endswith(".mtimes"))
    require(len(extra) == 6 and len(tables) == 2 and tables[small]["timestamps"] == {hidden[0]: 0, hidden[1]: 0xffffffff}
            and iso.loose(visible[0]) in extra and
            sorted(k for k, group in census["occurrences"].items()
                   if any(entry["path"] == ordinary+".pack" for entry in group)) == visible[:3], "extra copies")
    offsets = [next(e["offset"] for e in census["occurrences"][k] if e["path"] == small[:-7]+".pack")
               for k in hidden[:2]]
    require(offsets[0] > offsets[1], "reverse physical order")
    require(sum(map(len, census["occurrences"].values())) == 20, "coverage")
    findings = controls(fmt, bare, data, expected, tip, tag, main, ordinary)
    return dict(tables=tables, state=census, resolutions=resolutions(census), controls=findings), clean
