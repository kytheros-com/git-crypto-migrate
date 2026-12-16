"""Offline replay over trusted synthetic archives only. Never invoke Git."""
import argparse
import base64
import hashlib
import json
import re
import stat
import struct
import zlib
from pathlib import Path

import audit_physical_inventory as old

pi = old.experiment
iso, inv, physical, require = pi.iso, pi.inv, pi.physical, pi.require
GRAPH = "objects/info/commit-graph"
CHAIN = GRAPH+"s/"
SETTINGS = b"""[user]
 name = Sample
 email = fixture@example.invalid
 signingkey = fixture
[commit]
 gpgsign = true
[tag]
 gpgsign = true
[gpg]
 format = ssh
 program = /nonexistent/disabled
[gpg "ssh"]
 program = /nonexistent/disabled
 allowedSignersFile = /nonexistent/allowed
 revocationFile = /nonexistent/revoked
 defaultKeyCommand = /nonexistent/disabled
[gpg "openpgp"]
 program = /nonexistent/disabled
[gpg "x509"]
 program = /nonexistent/disabled
[remote "origin"]
 url = https://example.invalid/synthetic
 fetch = +refs/heads/*:refs/remotes/origin/*
[branch "main"]
 remote = origin
 merge = refs/heads/main
 rebase = true
[color]
 ui = auto
[log]
 decorate = auto
[pull]
 rebase = false
[push]
 default = simple
[core]
 hooksPath = /nonexistent/disabled
"""
VIEWS = {"control": (), "no-rev": ("rev",), "no-bitmap": ("bitmap",),
         "no-graph": ("graph",), "clean": ("rev", "bitmap", "graph"),
         "split-control": (), "no-split": ("split",), "split-clean": ("rev", "bitmap", "split")}
FLAGS = ["--no-pager", "--no-replace-objects", "-c", "core.logAllRefUpdates=false",
         "-c", "core.hooksPath=/dev/null"]


def delta(base, program):
    data = iter(program)

    def byte():
        value = next(data, None)
        require(value is not None, "short program")
        return value

    def size():
        value = 0
        for shift in (0, 7, 14):
            b = byte()
            value += (b & 127) << shift
            if b < 128:
                require((not shift or b) and value <= inv.LIMIT, "size")
                return value
        raise ValueError("large delta")

    require(size() == len(base), "base length")
    length = size()
    result = bytearray()
    for op in data:
        require(op, "zero opcode")
        if op < 128:
            result.extend(byte() for _ in range(op))
        else:
            offset = sum(byte() << (8*i) for i in range(4) if op & (1 << i))
            count = sum(byte() << (8*i) for i in range(3) if op & (16 << i)) or 65536
            require(offset+count <= len(base), "copy bounds")
            result.extend(base[offset:offset+count])
        require(len(result) <= length, "overrun")
    require(len(result) == length, "result length")
    return bytes(result)


def pack(fmt, path, raw, idx):
    """Discover forward through zlib ends. Rebuild expected v2 index from decoded entries."""
    w = inv.WIDTH[fmt]//2
    end = len(raw)-w
    trailer = hashlib.new(fmt, raw[:end]).digest()
    require(raw[:8] == b"PACK\0\0\0\2" and raw[end:] == trailer and
            path == "objects/pack/pack-"+trailer.hex()+".pack", "pack identity")
    n = int.from_bytes(raw[8:12], "big")
    require(0 < n <= 32, "count")
    pos, rows, offsets, decoded = 12, {}, {}, {}
    for _ in range(n):
        start = pos
        entry = inv.inspect_entry(raw, pos, end, w)
        pos += len(entry["header_hex"])//2
        z = zlib.decompressobj()
        body = z.decompress(raw[pos:end], entry["stored_size"]+1)
        require(z.eof and len(body) == entry["stored_size"] and not z.unconsumed_tail, "entry")
        pos = end-len(z.unused_data)
        kind = entry["representation"]
        if kind.endswith("_DELTA"):
            base = entry.get("base_id", offsets.get(entry.get("base_offset")))
            require(base in decoded, "same-pack prior boundary")
            kind, previous = decoded[base]
            body = delta(previous, body)
            entry.update(base=base, base_offset=rows[base]["offset"])
        oid = physical.native(fmt, kind, body)
        require(oid not in rows, "duplicate pack entry")
        decoded[oid] = kind, body
        offsets[start] = oid
        rows[oid] = dict(entry, offset=start, span=pos-start, crc=zlib.crc32(raw[start:pos]))
    require(pos == end, "pack coverage")
    order = sorted(rows)
    fanout = [sum(int(k[:2], 16) <= b for k in order) for b in range(256)]
    expected = b"\xfftOc\0\0\0\2"+struct.pack(">256I", *fanout)+bytes.fromhex("".join(order))
    for field in ("crc", "offset"):
        expected += struct.pack(f">{n}I", *(rows[k][field] for k in order))
    expected += trailer
    require(idx == expected+hashlib.new(fmt, expected).digest(), "index mismatch")
    return rows, decoded


def classify(fmt, files):
    classes = {}
    width = inv.WIDTH[fmt]
    hexid = "[0-9a-f]{"+str(width)+"}"
    for path in files:
        if path in ("HEAD", "packed-refs", "config", "info/refs", "objects/info/packs"):
            continue
        if re.fullmatch("objects/pack/pack-"+hexid+r"\.(pack|idx|rev|bitmap)", path):
            stem, suffix = path.rsplit(".", 1)
            require(stem+".pack" in files and stem+".idx" in files, "pair")
            if suffix in ("rev", "bitmap"):
                classes[path] = suffix
        elif path == GRAPH:
            classes[path] = "graph"
        elif path == CHAIN+"commit-graph-chain" or re.fullmatch(CHAIN+"graph-"+hexid+r"\.graph", path):
            classes[path] = "split"
        else:
            require(re.fullmatch("objects/[a-f0-9]{2}/[a-f0-9]{"+str(width-2)+"}", path), "unknown")
    if "split" in classes.values():
        chain = files.get(CHAIN+"commit-graph-chain", b"")
        ids = chain.decode().splitlines()
        require(GRAPH not in files and chain == inv.lines(ids) and len(set(ids)) == len(ids) == 2 and
                {p for p in classes if p.startswith(CHAIN)} ==
                {CHAIN+"graph-"+k+".graph" for k in ids} | {CHAIN+"commit-graph-chain"}, "chain")
    return classes


def inspect(fmt, bare, files, expected, tip, tag):
    config = iso.config(fmt, bare, True)
    require(files["config"] in (config, config+SETTINGS, iso.config(fmt, bare)), "config")
    require(files["HEAD"] == b"ref: refs/heads/main\n" and files["packed-refs"] ==
            b"# pack-refs with: peeled fully-peeled sorted \n"+inv.lines(
                [tip+" refs/heads/main", tag+" refs/tags/v1", "^"+tip]), "refs")
    classes = classify(fmt, files)
    occurrences, bodies = {}, {}
    for path, raw in sorted(files.items()):
        if path.endswith(".pack"):
            rows, decoded = pack(fmt, path, raw, files[path[:-5]+".idx"])
        elif re.match(r"objects/[a-f0-9]{2}/", path):
            frame = pi.cap.inflate(raw)
            kind, body = frame.split(b"\0", 1)
            kind = kind.split(b" ")[0].decode()
            key = physical.native(fmt, kind, body)
            require(inv.frame(kind, body) == frame and iso.loose(key) == path, "loose")
            rows = {key: dict(representation="loose", offset=0, span=len(raw))}
            decoded = {key: (kind, body)}
        else:
            continue
        for k, obj in decoded.items():
            require(bodies.setdefault(k, obj) == obj, "conflicting copy")
            occurrences.setdefault(k, []).append(dict(rows[k], path=path))
    require(set(bodies) == set(expected), "L")
    edges = {}
    for k, (kind, body) in bodies.items():
        require((kind, body) == expected[k], "oracle")
        edges[k] = [e["oid"] for e in physical.edges(fmt, kind, body)]
    reached, pending = set(), [tip, tag]
    while pending:
        k = pending.pop()
        if k not in reached:
            reached.add(k)
            pending.extend(edges[k])
    require(len(reached) == 11 and len(edges) == 14 and edges[tag] == [tip], "closure")
    return dict(occurrences=occurrences, edges=edges, closure=sorted(reached), candidates=classes)


def queries(fmt, bare, objects, tip, tag):
    order = sorted(objects)
    lines = [f"{k} {objects[k][0]} {len(objects[k][1])}" for k in order]
    batch = b"".join(h.encode()+b"\n"+objects[k][1]+b"\n" for h, k in zip(lines, order))
    return [
        (["rev-parse", "--show-object-format", "--is-bare-repository"], b"", inv.lines([fmt, str(bare).lower()])),
        (physical.ALL, b"", inv.lines(lines)),
        (["cat-file", "--batch"], inv.lines(order), batch),
        (["symbolic-ref", "--no-recurse", "HEAD"], b"", b"refs/heads/main\n"),
        (["show-ref", "--head"], b"", inv.lines([tip+" HEAD", tip+" refs/heads/main", tag+" refs/tags/v1"])),
        (["for-each-ref", "--format=%(refname)%00%(objectname)%00%(objecttype)%00%(symref)"], b"",
         inv.lines(["refs/heads/main\0"+tip+"\0commit\0", "refs/tags/v1\0"+tag+"\0tag\0"]))]


def settings(raw):
    # Deliberately smaller than OC-021. Flat literal values only.
    allow = {"user": {"name", "email", "signingkey"}, "commit": {"gpgsign"}, "tag": {"gpgsign"},
             "gpg": {"program", "format"}, 'gpg "openpgp"': {"program"}, 'gpg "x509"': {"program"},
             'gpg "ssh"': {"program", "allowedsignersfile", "revocationfile", "defaultkeycommand"},
             'remote "origin"': {"url", "fetch"}, 'branch "main"': {"remote", "merge", "rebase"},
             "color": {"ui"}, "log": {"decorate"}, "pull": {"rebase"}, "push": {"default"},
             "core": {"hookspath"}}
    section, found = "", []
    require(not raw or raw.endswith(b"\n"), "config LF")
    for line in raw.decode("ascii").split("\n")[:-1]:
        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1]
            require(section in allow, "section")
        else:
            m = re.fullmatch(r" ([a-zA-Z]+) = ([a-zA-Z0-9./:@*_+-]+)", line)
            require(m and section in allow and m[1].lower() in allow[section], "key")
            key = section+"."+m[1].lower()
            require(key not in found, "repeat")
            found.append(key)
    return found


def ledger(data, classes):
    return {p: dict(length=len(data[p]), sha512=old.sha(data[p]), category=c)
            for p, c in classes.items()}


def projected(data, omitted, fmt, bare):
    config = iso.config(fmt, bare, True)
    require(data["config"].startswith(config), "format")
    settings(data["config"][len(config):])
    classes = classify(fmt, data)
    return {p: iso.config(fmt, bare) if p == "config" else raw for p, raw in data.items()
            if classes.get(p) not in omitted}


def truncate_layer(raw):
    return raw[:4]


def verify_inventory(baseline, changed, fmt, bare, expected, tip, tag):
    inspect(fmt, bare, changed, expected, tip, tag)
    require(changed == baseline, "commitment")


def controls(data, fmt, bare, expected, tip, tag, previous, split):
    results = {}

    def reject(name, reason, fn, *args):
        try:
            fn(*args)
        except ValueError as e:
            require(str(e) == reason, name+" unexpected rejection: "+str(e))
            results[name] = str(e)
            return
        raise ValueError("false success "+name)

    def verify(changed, baseline=data):
        verify_inventory(baseline, changed, fmt, bare, expected, tip, tag)

    verify(data)
    verify(split, split)
    settings(SETTINGS)

    classes = classify(fmt, data)
    clean = projected(data, classes.values(), fmt, bare)
    for path, category in classes.items():
        raw = data[path]
        for label, content in (("missing", None), ("truncated", raw[:4]),
                               ("flipped", raw[:-1]+bytes([raw[-1] ^ 1]))):
            changed = data.copy()
            if content is None:
                del changed[path]
            else:
                changed[path] = content
            require(projected(changed, classes.values(), fmt, bare) == clean, "exclusion")
            reject(category+"-"+label, "commitment", verify, changed)
    rev = next(p for p in classes if p.endswith(".rev"))
    require(previous != data[rev], "distinct stale fixture")
    changed = {**data, rev: previous}
    require(projected(changed, classes.values(), fmt, bare) == clean, "stale projection")
    reject("stale-before-gc", "commitment", verify, changed)
    layer = next(k for k in split if k.endswith(".graph"))
    reject("missing-layer", "chain", classify, fmt, {k: v for k, v in split.items() if k != layer})
    reject("mixed-graph", "chain", classify, fmt, {**split, GRAPH: data[GRAPH]})
    corrupt = {**split, layer: truncate_layer(split[layer])}
    split_classes = classify(fmt, split).values()
    require(projected(corrupt, split_classes, fmt, bare) ==
            projected(split, split_classes, fmt, bare), "split projection")
    reject("layer-truncation", "commitment", verify, corrupt, split)
    stale = next(p[:-4]+"rev" for p in data if p.endswith(".pack") and p[:-4]+"rev" not in data)
    changed = {**data, stale: data[rev]}
    require(projected(changed, classes.values(), fmt, bare) == clean, "misassociated reverse")
    reject("wrong-pack", "commitment", verify, changed)
    for name, path in [("absent-pack", "objects/pack/pack-"+"0"*inv.WIDTH[fmt]+".rev"),
                       ("filename", rev+".tmp"), ("neighbor", "objects/info/unknown"),
                       ("midx", "objects/pack/multi-pack-index")]:
        reject(name, "pair" if name == "absent-pack" else "unknown", classify, fmt, {**data, path: data[rev]})
    loose = [p for p in data if re.match(r"objects/[a-f0-9]{2}/", p)]
    unique = next(p for p in loose if pi.cap.inflate(data[p]).endswith(b"unreachable"))
    for label, paths in [("unique", [unique]), ("duplicate", [next(p for p in loose if p != unique)]),
                         ("index", [rev[:-3]+"idx"]), ("pack", [rev[:-3]+"pack"]),
                         ("redundant-pair", [stale[:-3]+ext for ext in ("pack", "idx")])]:
        reason = {"unique": "L", "pack": "pair", "index": "pair"}.get(label, "commitment")
        reject(label, reason, verify, {k: v for k, v in data.items() if k not in paths})
    reject("conflict", "loose", verify, {**data, unique: data[next(p for p in loose if p != unique)]})
    reject("short", "compressed extent", verify, {**data, unique: data[unique][:-1]})
    for section, key in (("include", "path"), ('includeIf "x"', "path"), ("core", "worktree"),
                         ("extensions", "partialclone"), ("extensions", "unknown"),
                         ('remote "origin"', "promisor"), ("filter", "clean"),
                         ("credential", "helper"), ("core", "unknown")):
        reason = "key" if section in ("core", 'remote "origin"') else "section"
        reject(section+"."+key, reason, settings, f"[{section}]\n {key} = x\n".encode())
    return results


def tree(snapshot, streams, bare):
    prefix = "" if bare else ".git/"
    files, dirs = {}, set()
    for p, (mode, key) in snapshot.items():
        require(p.startswith(prefix) or (not bare and p == ".git"), "layout")
        if key is None:
            require(stat.S_ISDIR(mode), "directory")
            dirs.add(p)
        else:
            require(stat.S_ISREG(mode), "file")
            files[p[len(prefix):]] = streams[key]
    expected = {prefix+p for p in ("refs", "refs/heads", "refs/tags", "objects", "objects/info", "objects/pack")}
    for p in files:
        expected.update(str(parent) for parent in Path(prefix+p).parents if str(parent) != ".")
    require(dirs == expected, "directory census")
    return files


def command(row, args, streams, stdin=b"", output=None, write=False):
    require(row["argv"] == [str(iso.GIT), *FLAGS, *args] and row["writable"] is write, "invocation")
    env = {k: row["cwd"] if v == "<root>" else v for k, v in iso.BASE.items()}
    if write:
        env["GIT_EXEC_PATH"] = "/usr/bin"
    else:
        iso.validate_candidate(row)
    require(row["environment"] == env and row["observed_status"] == 0 and
            row["observation"] == "no fatal trap observed" and streams[row["stdin"]] == stdin, "execution")
    for key, value in (("stdout", output), ("stderr", b"")):
        raw = streams[row[key]]
        require(row[key] == row[key+"_sha512"] and len(raw) == row[key+"_length"] and
                (value is None or raw == value), "stream "+key)
    for snapshot in (row["before"], row["after"]):
        require(all(key is None or key in streams for mode, key in snapshot.values()), "inventory")


def oracle(fmt):
    inv.streams = {}
    catalog, tip = iso.fixture(fmt)
    expected = {k: (v["kind"], inv.payload(v)) for k, v in catalog.items()}
    for blob in (b"a\nbX", b"a\nbY"):
        expected[hashlib.new(fmt, b"blob 4\0"+blob).hexdigest()] = ("blob", blob)
    body = inv.lines(["object "+tip, "type commit", "tag v1", "tagger "+physical.IDENT.rstrip(), "", "release"])
    tag = hashlib.new(fmt, inv.frame("tag", body)).hexdigest()
    expected[tag] = ("tag", body)
    return expected, tip, tag


def replay(r):
    import cruft

    current = r["schema"] == "acceleration-experiment-v2"
    require((current or r["schema"] == "acceleration-experiment-v1") and r["execution"] == "PASS" and
            r["qualification"] == "unestablished" and r["admission"] == "reject" and
            r["isolation"] == "partial" and r["git_sha512"] == r["git_final_sha512"] == iso.IDENTITY and
            r["deny_syscalls"] == iso.DENY and r["landlock_abi"] >= 5 and
            r["probes"] == dict(execute=768, fork=159, inside=0, outside=768, socket=159, write=768)
            and r["probe_before"] == r["probe_after"], "profile")
    require(r["construction_deny"] == [s for s in iso.DENY if s not in ("fork", "vfork", "clone", "clone3")]
            and r["version"] == physical.UBUNTU[1] and not r["resource_limit_failures"], "construction")
    streams = {}
    for key, encoded in r["streams"].items():
        z = zlib.decompressobj()
        raw = z.decompress(base64.b64decode(encoded, validate=True), inv.FILE_LIMIT+1)
        require(z.eof and not z.unused_data and len(raw) <= inv.FILE_LIMIT and old.sha(raw) == key, "digest")
        streams[key] = raw
    rows = r["commands"]
    require(len(rows) == r["calls"] <= iso.CAP and [x["sequence"] for x in rows] == list(range(1, len(rows)+1))
            and sum(len(streams[x[k]]) for x in rows for k in ("stdin", "stdout", "stderr")) ==
            r["bytes"] <= iso.BUDGET, "commands")
    command(rows[0], ["--version"], streams, output=physical.UBUNTU[1].encode())
    command(rows[1], ["version", "--build-options"], streams, output=r["build"].encode())
    cursor = 2
    require(len(r["cases"]) == 4, "cases")
    for fmt in inv.WIDTH:
        expected, tip, tag = oracle(fmt)
        for bare in (False, True):
            name = fmt+("-bare" if bare else "-ordinary")
            case = r["cases"][name]
            for phase in ("first", "ordinary"):
                require(cursor == case[phase], "phase")
                init = ["init", "-q", "--template=", "-b", "main", "--object-format="+fmt]
                for args in (init+(["--bare"] if bare else []), ["repack", "-ad"], ["gc", "--quiet"]):
                    command(rows[cursor], args, streams, write=True)
                    cursor += 1
                initial = tree(rows[cursor-3]["after"], streams, bare)
                require(initial == {"HEAD": b"ref: refs/heads/main\n", "config": iso.config(fmt, bare, True)},
                        "initial layout")
                seed = tree(rows[cursor-2]["before"], streams, bare)
                require(seed.pop("refs/heads/main") == inv.lines([tip]) and
                        seed.pop("refs/tags/v1") == inv.lines([tag]), "loose tips")
                domain = set(expected)
                if phase == "ordinary":
                    domain -= {k for k, (_, b) in expected.items() if b in (b"unreachable", b"a\nbX", b"a\nbY")}
                for k in domain:
                    require(pi.cap.inflate(seed.pop(iso.loose(k))) == inv.frame(*expected[k]), "input object")
                require(seed == initial, "extra input")
                repacked = tree(rows[cursor-2]["after"], streams, bare)
                prior = next(v for k, v in repacked.items() if k.endswith(".rev"))
                require(any(k.endswith(".bitmap") for k in repacked) == bare, "bitmap default")
                for k, raw in repacked.items():
                    if k.endswith(".pack"):
                        _, decoded = pack(fmt, k, raw, repacked[k[:-5]+".idx"])
                        require(all(expected[oid] == v for oid, v in decoded.items()), "repack")
                require(rows[cursor-2]["after"] == rows[cursor-1]["before"], "gc input")
                gc = tree(rows[cursor-1]["after"], streams, bare)
                if phase == "first":
                    times = [k for k in gc if k.endswith(".mtimes")]
                    require(len(times) == 1, "expected cruft")
                    tables, original_state, _ = cruft.examine(fmt, bare, gc, expected, tip, tag)
                    require(set(tables[times[0]]["timestamps"]) ==
                            set(expected)-set(original_state["closure"]), "gc population")
                    if current:
                        evidence = case["cruft"]
                        require(evidence["before"] == evidence["after"], "cruft frozen")
                        source = tree(evidence["before"], streams, bare)
                        findings, clean = cruft.assess(fmt, bare, gc, source, expected, tip, tag)
                        require(findings == evidence["findings"], "cruft evidence")
                        first = rows[cursor]
                        actual = tree(first["before"], streams, bare)
                        require(actual == clean, "cruft projection")
                        observed = inspect(fmt, bare, actual, expected, tip, tag)
                        require(all(observed[k] == findings["state"][k] for k in ("occurrences","edges","closure"))
                                and cruft.resolutions(observed) == findings["resolutions"], "cruft inventory")
                        for args, stdin, output in queries(fmt, bare, expected, tip, tag):
                            row = rows[cursor]
                            require(row["before"] == first["before"] and row["cwd"] == first["cwd"],
                                    "cruft view change")
                            command(row, args, streams, stdin, output)
                            cursor += 1
                    try:
                        classify(fmt, gc)
                    except ValueError as e:
                        require(str(e) == "unknown", "unexpected class")
                    else:
                        raise ValueError("cruft accepted")
            if not bare:
                command(rows[cursor], ["repack", "-ad", "--write-bitmap-index"], streams, write=True)
                require(rows[cursor]["before"] == rows[cursor-1]["after"], "explicit input")
                cursor += 1
            require(case["split"] == cursor, "generation")
            mono = tree(rows[cursor-1]["after"], streams, bare)
            require(tree(rows[cursor]["before"], streams, bare) ==
                    {k: v for k, v in mono.items() if k != GRAPH}, "split seed")
            parent = expected[tip][1].splitlines()[1].split()[1].decode()
            for key in (parent, tip):
                command(rows[cursor], ["commit-graph", "write", "--split=no-merge", "--stdin-commits"],
                        streams, inv.lines([key]), write=True)
                cursor += 1
            require(rows[cursor-1]["before"] == rows[cursor-2]["after"], "layers")
            sources = {}
            for kind, seed in (("mono", mono), ("split", tree(rows[cursor-1]["after"], streams, bare))):
                record = case["sources"][kind]
                require(record["before"] == record["after"], "frozen")
                data = sources[kind] = tree(record["before"], streams, bare)
                require(data["config"] == seed["config"]+SETTINGS and
                        all(data[k] == v for k, v in seed.items() if k != "config"), "provenance")
                state = inspect(fmt, bare, data, expected, tip, tag)
                require(state == record["state"] and sum(map(len, state["occurrences"].values())) == 21 and
                        ledger(data, state["candidates"]) == record["ledger"], "census")
            require(case["controls"] == controls(sources["mono"], fmt, bare, expected, tip, tag, prior, sources["split"]), "controls")
            require(set(case["views"]) == set(VIEWS), "views")
            for label, omitted in VIEWS.items():
                require(case["views"][label] == cursor, "view order")
                src = sources["split" if "split" in label else "mono"]
                projection = projected(src, omitted, fmt, bare)
                actual = tree(rows[cursor]["before"], streams, bare)
                require(projection == actual, "view mismatch")
                state = inspect(fmt, bare, actual, expected, tip, tag)
                for k in ("edges", "closure", "occurrences"):
                    require(state[k] == case["sources"]["mono"]["state"][k], "physical divergence")
                first = rows[cursor]
                for args, stdin, output in queries(fmt, bare, expected, tip, tag):
                    row = rows[cursor]
                    require(row["before"] == first["before"] and row["cwd"] == first["cwd"], "view change")
                    command(row, args, streams, stdin, output)
                    cursor += 1
            require(case["end"] == cursor, "end")
    require(cursor == len(rows), "extra command")
    return len(streams), cursor


def audit(path):
    raw = path.read_bytes()
    r = json.loads(raw)
    require(len(raw) <= pi.LIMIT and raw == pi.canonical(r)+b"\n", "encoding")
    # Historical replay checks the pinned original bytes, never relabels old producer modules.
    if r["schema"] == "acceleration-experiment-v1":
        require(old.sha(raw) == "953692f17f65bfb949dbf2e576a7e11c998edb88d502784946ff28e26d6dd47a"
                "27d3ed4401829ae8c72e8d519eed6324f2c1a9f9df1d841ff874624d3cc25d3c", "historical archive")
        return replay(r)
    require(set(r["modules"]) == {"cruft.py", "acceleration.py", "audit_acceleration.py", "audit_physical_inventory.py",
                                  "physical_inventory.py", "execution_capture.py", "execution_isolation.py",
                                  "object_isolation.py", "object_inventory.py"}, "modules")
    for name, digest in r["modules"].items():
        require(Path(name).name == name and inv.file_digest(Path(__file__).with_name(name)) == digest, "module "+name)
    return replay(r)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    streams, calls = audit(parser.parse_args().file)
    print(streams, "streams,", calls, "commands checked")
