"""Offline consistency audit of the trusted RCT-015 archive. No Git or source access."""
import argparse
import base64
from collections import Counter
import hashlib
import json
from pathlib import Path
import struct
import zlib

import physical_inventory as experiment

cap, inv = experiment.cap, experiment.inv
FLAGS = ["/usr/bin/git", "--no-pager", "--no-replace-objects", "-c", "core.logAllRefUpdates=false",
         "-c", "core.hooksPath=/dev/null"]
MAIN = b"refs/heads/main"


def sha(data):
    return hashlib.sha512(data).hexdigest()


def encode(obj):
    return json.dumps(obj, separators=(",", ":"), sort_keys=True).encode()


def number(n):
    return struct.pack(">Q", n)


def frame(data):
    return number(len(data))+data


def signed_input_hash(domain, data):
    return "sha512:"+sha(frame(("git-crypto-migrate/"+domain).encode())+data)


def native(obj, streams):
    data = streams[obj["payload_sha512"]]
    assert len(data) == obj["length"]
    return obj["kind"].encode()+b" "+str(len(data)).encode()+b"\0"+data


def inflate(data, limit):
    z = zlib.decompressobj()
    raw = z.decompress(data, limit+1)
    assert z.eof and not z.unused_data and len(raw) <= limit
    return raw


def decode_pack(fmt, path, raw, idx, objects, streams):
    """Read the fixture pack sequentially. No builder, inspection code or index-derived bases."""
    width = hashlib.new(fmt).digest_size
    assert raw[:8] == b"PACK\0\0\0\2" and len(raw) >= 12+width
    count = int.from_bytes(raw[8:12], "big")
    assert 0 < count <= 32
    end = len(raw)-width
    trailer = hashlib.new(fmt, raw[:end]).digest()
    assert raw[end:] == trailer and path == "objects/pack/pack-"+trailer.hex()+".pack"
    entries, offsets, bodies, crcs = {}, {}, {}, {}
    kinds = {1: "commit", 2: "tree", 3: "blob", 4: "tag", 6: "OFS_DELTA", 7: "REF_DELTA"}
    pos = 12

    def octet():
        nonlocal pos
        assert pos < end, "truncated pack header"
        pos += 1
        return raw[pos-1]

    for _ in range(count):
        start = pos
        part = octet()
        code = (part >> 4) & 7
        assert code in kinds
        size, shift = part & 15, 4
        while part & 128:
            assert shift < 32
            part = octet()
            size += (part & 127) << shift
            shift += 7
        assert size <= 524288
        entry = dict(offset=start, representation=kinds[code], stored_size=size, depth=0)
        if code == 6:
            # Only short distances occur in the two-level fixture chains.
            distance = octet()
            assert 0 < distance < 128 and start-distance in offsets
            base = offsets[start-distance]
            entry.update(base_offset=start-distance, base=base)
        elif code == 7:
            assert pos+width < end
            base = raw[pos:pos+width].hex()
            pos += width
            assert base in bodies, "base must be an earlier member of this pack"
            entry.update(base_id=base, base=base)
        entry["header_hex"] = raw[start:pos].hex()
        # The end of this one zlib stream determines the next physical offset.
        z = zlib.decompressobj()
        body = z.decompress(raw[pos:end], size+1)
        assert z.eof and not z.unconsumed_tail and len(body) == size
        stop = end-len(z.unused_data)
        assert stop > pos
        pos = stop
        if code in (6, 7):
            previous = bodies[base]
            assert len(previous) == 4 and len(body) == 6
            assert body[:5] == bytes([4, 4, 0x90, 3, 1]), "unsupported delta program"
            body = previous[:3]+body[5:]
            kind = entries[base]["kind"]
            entry["depth"] = entries[base]["depth"]+1
            assert entry["depth"] <= 2
        else:
            kind = kinds[code]
        framed = f"{kind} {len(body)}".encode()+b"\0"+body
        oid = hashlib.new(fmt, framed).hexdigest()
        assert oid not in entries and oid in objects and framed == native(objects[oid], streams)
        entry.update(kind=kind, length=len(body), payload_sha512=sha(body), span=pos-start)
        entries[oid], offsets[start], bodies[oid] = entry, oid, body
        crcs[oid] = zlib.crc32(raw[start:pos])
    assert pos == end, "pack extent"

    assert idx[:8] == b"\xfftOc\0\0\0\2" and len(idx) == 1032+count*(width+8)+2*width
    assert idx[-2*width:-width] == trailer and idx[-width:] == hashlib.new(fmt, idx[:-width]).digest()
    order = sorted(entries)
    assert struct.unpack_from(">256I", idx, 8) == tuple(
        sum(int(k[:2], 16) <= b for k in order) for b in range(256))
    stop = 1032+count*width
    assert idx[1032:stop] == bytes.fromhex("".join(order))
    assert struct.unpack_from(f">{count}I", idx, stop) == tuple(crcs[k] for k in order)
    assert struct.unpack_from(f">{count}I", idx, stop+4*count) == tuple(entries[k]["offset"] for k in order)
    return entries


def check_copies(run, fmt, objects, files, streams):
    """Reconcile all recorded fields with actual physical occurrences."""
    packs, copies = {}, {}
    for path, raw in sorted(files.items()):
        if not path.startswith("objects/"):
            continue
        if path.endswith(".idx"):
            assert path[:-4]+".pack" in files
            continue
        name = base64.b64encode(path.encode()).decode()
        if not path.endswith(".pack"):
            oid = path[8:].replace("/", "")
            assert path == "objects/"+oid[:2]+"/"+oid[2:]
            assert inflate(raw, 524288) == native(objects[oid], streams)
            copies.setdefault(oid, []).append(dict(path=name, offset="0", length=str(len(raw)), encoding="LOOSE"))
            continue
        entries = decode_pack(fmt, path, raw, files[path[:-5]+".idx"], objects, streams)
        packs[path] = entries
        for oid, entry in entries.items():
            copy = dict(path=name, offset=str(entry["offset"]), length=str(entry["span"]), encoding="WHOLE")
            if entry["depth"]:
                copy.update(encoding=entry["representation"],
                            base=dict(path=name, offset=str(entries[entry["base"]]["offset"])))
            copies.setdefault(oid, []).append(copy)
    counts = {k: len(group) for k, group in copies.items()}
    # Compare serialized values to distinguish JSON booleans, integers and floats.
    assert encode(run["inspection"]) == encode(dict(packs=packs, copies=counts)), "physical inspection mismatch"
    assert encode(run["copies"]) == encode(copies), "physical Copy mismatch"
    assert set(copies) == set(objects) and run["occurrences"] == sum(counts.values())


def check_state(section, state, streams):
    fmt, tip = section["format"], section["tip"]
    run = section["runs"][state["run"]]
    objects = section["objects"]
    inputs = state["inputs"]
    seen = set(run["copies"])
    enum = set(inputs["enumeration"])
    assert sorted(enum) == inputs["lookup"] == inputs["enumeration"] and enum <= seen
    hidden = seen-enum
    assert inputs["completed"] and (inputs["mode"] == "synthetic" or not hidden)
    tips = {tip} if inputs["main"] else set()
    base = set(inputs["base"])
    assert base <= enum

    def walk(roots):
        visited = set()
        stack = list(roots)
        while stack:
            k = stack.pop()
            assert k in seen
            if k not in visited:
                visited.add(k)
                stack.extend(objects[k]["edges"])
        return visited

    before = walk(tips | base)
    need = hidden-before
    actions = inputs["actions"]
    assert [r["object"] for r in actions] == [fmt+":"+k for k in sorted(need)]
    inc, exc = [{r["object"].split(":")[1] for r in actions if r["action"] == a}
                for a in ("INCLUDE", "EXCLUDE")]
    roots = base | inc
    scope = walk(tips | roots)
    assert exc == hidden-scope and inc | exc == need and not inc & exc
    expected = dict(L=seen, E=enum, F=enum, D=enum, H=hidden, T=tips, B=base, V0=before,
                    A=need, I=inc, X=exc, roots=roots, V=scope)
    assert state["sets"] == {k: sorted(v) for k, v in expected.items()}

    # Encode snapshot v2 independently, using the actual main and symbolic HEAD.
    root_bytes = b"".join(frame(bytes.fromhex(k)) for k in sorted(roots))
    direct = frame(bytes.fromhex(tip) if seen else b"")
    snap = frame(b"git-crypto-migrate/snapshot/v2")+frame(fmt.encode())+number(len(roots))+root_bytes
    snap += number(len(tips))
    if tips:
        snap += frame(MAIN)+frame(b"direct")+direct+frame(b"")
    snap += number(len(scope))
    for k in sorted(scope):
        obj = objects[k]
        snap += frame(bytes.fromhex(k))+frame(obj["kind"].encode())+frame(streams[obj["payload_sha512"]])
    snap += frame(b"HEAD")+frame(b"symbolic")+direct+frame(MAIN)
    bound = state["commitments"]
    assert streams[bound["snapshot"]["stream"]] == snap
    hashes = {"snapshot": "sha512:"+sha(snap)}
    for name, domain in [("resolution", "resolution-inventory/v1"), ("physical", "physical-inventory/v1")]:
        data = streams[bound[name]["stream"]]
        hashes[name] = signed_input_hash(domain, data)
        rows = [json.loads(line) for line in data.splitlines()]
        assert str(len(rows)) == bound[name]["count"] and data == b"".join(encode(r)+b"\n" for r in rows)
        if name == "resolution":
            assert rows == [dict(object=fmt+":"+k, type=objects[k]["kind"]) for k in sorted(seen)]
            continue
        header = rows.pop(0)
        assert header["snapshot"] == hashes["snapshot"] and header["inventory"] == hashes["resolution"]
        assert header["format"] == fmt and header["base_roots"] == [fmt+":"+k for k in sorted(base)]
        for profile, values in section["profiles"].items():
            if profile == "ordinary" and state["policy_change"]:
                values = dict(values, revision="changed")
            assert header[profile]["digest"] == "sha512:"+sha(encode(values))
        for path, key in sorted(run["fixture"].items()):
            r = rows.pop(0)
            role = ("PACK" if path.endswith(".pack") else "INDEX" if path.endswith(".idx") else
                    "LOOSE" if path.startswith("objects/") else "METADATA")
            assert r == dict(record="FILE", path=base64.b64encode(path.encode()).decode(), role=role,
                             length=str(len(streams[key])), digest="sha512:"+key)
        assert len(rows) == len(seen)
        for k, r in zip(sorted(seen), rows):
            obj = objects[k]
            assert r == dict(record="OBJECT", object=fmt+":"+k, type=obj["kind"], length=str(obj["length"]),
                             enumerated=k in enum, lookup="FOUND" if k in enum else "MISSING",
                             base_reachable=k in before, reachable=k in scope, copies=run["copies"][k],
                             frame_digest="sha512:"+sha(native(obj, streams))), "inventory OBJECT mismatch"
    assert hashes == {k: v["digest"] for k, v in bound.items()}
    projection = encode(dict(bindings=hashes, dispositions=actions))
    assert state["simulated_approval"] == signed_input_hash("experiment/rct015-approval/v1", projection)


def audit(path):
    assert path.stat().st_size <= 32 << 20
    report = json.loads(path.read_bytes())
    assert report["schema"] == "physical-inventory-experiment-v1"
    assert report["execution"] == "PASS" and report["admission"] == "reject"
    assert report["qualification"] == "unestablished" and report["isolation"] == "partial"
    assert set(report["formats"]) == {"sha1", "sha256"}
    assert report["probes"] == dict(inside=0, outside=768, write=768, execute=768, fork=159, socket=159)
    assert report["probe_before"] == report["probe_after"]
    assert report["git_sha512"] == report["git_final_sha512"] == experiment.iso.IDENTITY
    assert report["version"] == "git version 2.43.0\n"
    for module in (experiment, cap, experiment.iso, inv, experiment.physical):
        file = Path(module.__file__)
        assert sha(file.read_bytes()) == report["modules"][file.name]
    streams = {}
    for key, data in report["streams"].items():
        streams[key] = inflate(base64.b64decode(data, validate=True), 2 << 20)
        assert sha(streams[key]) == key
    # The archived control replay uses the experiment's validators. All other
    # byte comparisons below use the independently decoded archive.
    inv.streams = report["streams"].copy()
    commands = report["commands"]
    assert report["calls"] == len(commands) == 80
    assert report["bytes"] == sum(len(streams[r[s]]) for r in commands for s in ("stdin","stdout","stderr"))
    for i, r in enumerate(commands, 1):
        assert r["sequence"] == i and r["observed_status"] == 0 and not streams[r["stderr"]]
        assert r["before"] == r["after"] and not r["writable"] and r["profile"] == "candidate"
        assert r["argv"][:7] == FLAGS
        assert r["environment"] == {k: r["cwd"] if v == "<root>" else v for k,v in experiment.iso.BASE.items()}
        for stream in ("stdout", "stderr"):
            assert r[stream+"_sha512"] == r[stream] and r[stream+"_length"] == len(streams[r[stream]])
    assert [c["argv"][7:] for c in commands[:2]] == [["--version"], ["version", "--build-options"]]
    for key, row in zip(("version", "build"), commands):
        assert streams[row["stdout"]] == report[key].encode()
    cursor = 2
    for fmt in ("sha1", "sha256"):
        section = report["formats"][fmt]
        objects, tip = cap.oracle(fmt)
        assert section["objects"] == objects and section["tip"] == tip and section["order"] == list(objects)
        for oid, obj in objects.items():
            assert hashlib.new(fmt, native(obj, streams)).hexdigest() == oid
        assert section["execution"] == "PASS" and section["admission"] == "reject"
        assert set(section["runs"]) == {name for _,name,_,_ in experiment.FIXTURES}
        counts = Counter()
        for _, name, style, fault in experiment.FIXTURES:
            run = section["runs"][name]
            assert run["source_before"] == run["source_after"] and run["admission"] == "reject"
            files = {k: streams[v] for k, v in run["fixture"].items()}
            prefix = "" if run["bare"] else ".git/"
            assert {prefix+k: v for k,v in run["fixture"].items()} == {
                k: v for k, (_, v) in run["source_before"].items() if v}
            assert run["style"] == style and run["fault"] == fault
            if fault:
                # Compare withheld/altered bytes only. Never decode rejected storage.
                reference = {"without-index":"split", "unindexed-copy":"duplicate",
                             "wrong-path":"duplicate", "orphan":"whole", "truncated":"whole"}[name]
                baseline = section["runs"][reference]["fixture"]
                source_objects = {k: streams[v] for k,v in baseline.items() if k.startswith("objects/")}
                if fault == "missing index":
                    source_objects = {k:v for k,v in source_objects.items() if not k.endswith(".idx")}
                elif fault == "orphan index":
                    source_objects = {k:v for k,v in source_objects.items() if not k.endswith(".pack")}
                elif fault == "pack checksum":
                    source_objects = {k:v[:-1] if k.endswith(".pack") else v for k,v in source_objects.items()}
                else:
                    x, y = list(objects)[:2]
                    source_objects[cap.iso.loose(x)] = source_objects[cap.iso.loose(y)]
                assert {p:v for p,v in files.items() if p.startswith("objects/")} == source_objects
                assert run["calls"] == 0 and run["inspection_rejection"] == fault and "result" not in run
                packs = [p for p in files if p.endswith(".pack")]
                indexes = [p for p in files if p.endswith(".idx")]
                if fault == "missing index":
                    assert packs and not indexes
                elif fault == "orphan index":
                    assert indexes and not packs
                elif fault == "pack checksum":
                    assert files[packs[0]] == streams[section["runs"]["whole"]["fixture"][packs[0]]][:-1]
                else:
                    x, y = list(objects)[:2]
                    assert files[cap.iso.loose(x)] == streams[section["runs"]["duplicate"]["fixture"][cap.iso.loose(y)]]
                counts["blocked"] += 1
                continue
            subset = {k: objects[k] for k in run["oracle_ids"]}
            assert run["result"]["run"] == name
            check_copies(run, fmt, subset, files, streams)
            assert files == experiment.source_files(fmt, run["bare"], subset, tip, style)
            ids = sorted(subset)
            assert sorted(run["copies"]) == ids == run["observations"]["enumeration"] == run["observations"]["lookup"]
            assert run["observations"]["mode"] == "live" and run["observations"] == run["result"]["inputs"]
            assert run["first"] == cursor+1 and run["calls"] == 3
            assert [r["requested"] for r in run["responses"]] == ids
            for r in run["responses"]:
                key = r["requested"]
                assert key == r["reported"] == r["rehashed"] and r["physical"]
                assert r["payload_sha512"] == objects[key]["payload_sha512"]
                assert r["structure"] == r["expected"] == objects[key]["structure"]
                assert r["kind"] == objects[key]["kind"] and r["size"] == objects[key]["length"]
                assert r["original_id_with_other_bytes"] is False
            listing = body = requests = b""
            for k in ids:
                head, data = native(objects[k], streams).split(b"\0", 1)
                line = k.encode()+b" "+head+b"\n"
                listing += line
                body += line+data+b"\n"
                requests += k.encode()+b"\n"
            for argv, stdin, stdout in [(["rev-parse", "--show-object-format"], b"", fmt.encode()+b"\n"),
                                       (["cat-file", "--batch-all-objects", "--batch-check"], b"", listing),
                                       (["cat-file", "--batch"], requests, body)]:
                cmd = commands[cursor]
                cursor += 1
                assert cmd["argv"] == FLAGS+argv and cmd["cwd"].endswith("/capture")
                assert streams[cmd["stdin"]] == stdin and streams[cmd["stdout"]] == stdout
                captured = {k: streams[v] for k, (_,v) in cmd["before"].items() if v}
                assert captured == dict({k:v for k,v in files.items() if k.startswith("objects/")},
                                        config=cap.iso.config(fmt, True), HEAD=cap.PLACEHOLDER)
            check_state(section, run["result"], streams)
            counts.update(live=1, logical=len(ids), copies=run["occurrences"])
        controls = section["controls"]
        assert controls == experiment.matrix(section)
        for state in controls["states"].values():
            check_state(section, state, streams)
        rows = controls["rows"]
        assert len(rows) == 12 and Counter(v["priority"] for v in rows.values()) == {1:6, 2:5, 3:1}
        causes = Counter(reason for row in rows.values() for reason in row["rejections"].values())
        assert causes["stale authorization"] == 25 and causes["missing index"] == 2
        assert causes["excluded prerequisite"] == 1 and causes["conflicting frames"] == 1
        assert causes["incomplete observation"] == 2 and causes["discovery mismatch"] == 2
        assert rows["stale"]["historical"] == [
            "recorded only", "INDETERMINATE", "confirmed fixture census", "contradiction"]
        states = controls["states"]
        assert states["smaller"]["sets"]["V"] == states["exclude"]["sets"]["V"]
        assert len(rows["prefix"]["comparisons"]) == 8
        for test in rows["prefix"]["comparisons"]:
            for label, state in (("before","smaller"), ("after","exclude")):
                c = test[label]
                sets = controls["states"][state]["sets"]
                if c["recognized"]:
                    matches = [k for k in sets["L"] if k.startswith(c["token"].lower())]
                    assert matches == c["repository"] and sorted(set(matches)&set(sets["V"])) == c["scope"]
                    if len(c["token"]) == 1:
                        assert len(matches) == (1 if label == "before" else 2) and len(c["scope"]) == 1
                        if label == "after":
                            assert c["status"] == "ambiguous"
                    assert c["retained"] == bool(c["scope"])
                    assert c["editable"] == (c["region"] == "message" and bool(c["scope"]))
                else:
                    assert len(c["token"]) > inv.WIDTH[fmt]
        for change in rows["stale"]["mutations"].values():
            assert set(change["gates"]) == {"validate","execute"}
            assert all(s.startswith("reject") for s in change["gates"].values())
            if "changed" in change:
                old, new = [controls["states"][change[k]] for k in ("old","new")]
                assert old["simulated_approval"] != new["simulated_approval"]
                assert sorted(k for k in old["commitments"] if old["commitments"][k]["digest"] !=
                              new["commitments"][k]["digest"]) == change["changed"]
        counts["rejections"] = sum(len(v["rejections"]) for v in rows.values())
        assert counts == dict(live=13, blocked=5, copies=172, logical=155, rejections=66)
        print(fmt, dict(counts))
    assert cursor == len(commands) and inv.streams == report["streams"]
    print(len(streams), "streams,", cursor, "commands checked")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    if not __debug__:
        parser.error("assertions required")
    audit(parser.parse_args().archive)
