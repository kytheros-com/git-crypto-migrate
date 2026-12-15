"""RCT-009 exploratory files-backend discovery in fresh synthetic repositories."""
import argparse
from base64 import b64decode
from collections import Counter
import json
import os
from pathlib import Path
import platform
import re
import shutil
import stat
import sys
import tempfile
import time
import zlib

import reference_state as base
from reference_state import require

MAIN = "refs/heads/main"
A = "refs/heads/a"
B = "refs/heads/b"
Z = "refs/heads/z"
ABSENT = "refs/heads/absent"
HEADER = "# pack-refs with: peeled fully-peeled sorted \n"
ROOTS = ("HEAD", "ORIG_HEAD", "MERGE_HEAD", "packed-refs")
SIZE = 8192
ENTRIES = 128
PROCESSES = 6000
EVIDENCE = 16 << 20


def fixtures(ids):
    """Declarative oracle. Values here are native IDs or immediate names."""
    p, c, blob, tag = (ids[k] for k in ("P", "C", "x", "outer"))
    missing = "1" * len(c)
    require(missing not in ids.values(), "missing ID collision")
    plans = {}

    def add(key, refs=None, *, head=MAIN, raw=None, packed=None, bad_pack=None,
            issue=None, states=None, exclude=(), inject=(), no_main=False):
        loose = {} if no_main else {MAIN: c}
        loose.update(refs or {})
        if head is not None:
            loose["HEAD"] = head
        packed = packed or {}
        files = {n: (v if v in ids.values() or v == missing else "ref: "+v)+"\n"
                 for n, v in loose.items()}
        files.update(raw or {})
        if packed:
            files["packed-refs"] = HEADER + "".join(
                v+" "+n+"\n"+("^"+c+"\n" if v == tag else "")
                for n, v in sorted(packed.items()))
        if bad_pack is not None:
            files["packed-refs"] = bad_pack
        graph = {}
        for n, v in {**packed, **loose}.items():
            target = None if v in ids.values() or v == missing else v
            if states and n in states:
                state, depth, terminal = states[n]
            else:
                state, depth, terminal = "resolved", 0, n
                while terminal in loose and loose[terminal] in loose:
                    terminal = loose[terminal]
                    depth += 1
                    require(depth <= 9, "oracle loop")
            oid = (loose.get(terminal, packed.get(terminal))
                   if state in ("resolved", "missing-object") else None)
            graph[n] = dict(target=target, oid=oid, depth=depth, state=state,
                            terminal=terminal)
        if raw:
            for n in raw:
                graph.pop(n, None)
        require(key not in plans, "duplicate scenario")
        plans[key] = dict(packed_names=[], files=files, loose=loose, packed=packed, expected=graph,
                          malformed_loose=list(raw or {}),
                          shadowed=sorted(set(packed) & set(files)), issue=issue,
                          excluded=list(exclude), injected=sorted(set(inject) | set(raw or {})),
                          policy="block" if issue else "eligible-excluding" if exclude else "eligible")

    add("V", {A: p, B: A, Z: B, "refs/heads/team/東京": c,
              "refs/tags/light": c, "refs/tags/inner": ids["inner"],
              "refs/tags/outer": tag, "refs/remotes/origin/main": c,
              "refs/notes/review": p})
    add("B-missing", {A: missing}, inject=[A], issue="missing-object",
        states={A: ("missing-object", 0, A)})
    wrong = {A: blob, "refs/remotes/o/b": tag, "refs/notes/n": ids["tree"]}
    add("B-type", wrong, inject=wrong, issue="endpoint-type")
    unborn = ("unborn", 1, ABSENT)
    dangling = ("dangling", 1, ABSENT)
    add("D-single", {A: ABSENT}, states={A: dangling}, issue="dangling")
    add("D-shared", {A: B, B: ABSENT, Z: ABSENT}, issue="dangling",
        states={A: ("dangling", 2, ABSENT), B: dangling, Z: dangling})
    add("D-head", {A: "HEAD"}, head=ABSENT, inject=[A], issue="dangling",
        states={"HEAD": unborn, A: ("dangling", 2, ABSENT)})
    for length in (1, 2, 3):
        names = [A, B, Z][:length]
        cycle = dict(zip(names, names[1:]+names[:1]))
        states = {n: ("cycle", length, n) for n in names}
        if length == 3:
            cycle["refs/heads/in"] = A
            states["refs/heads/in"] = ("enters-cycle", 4, A)
        add("C-"+str(length), cycle, inject=cycle, issue="cycle", states=states)
    for depth in (4, 5, 8, 9):
        chain = {}
        target = MAIN
        for i in range(1, depth+1):
            name = "refs/heads/link"+str(i)
            chain[name] = target
            target = name
        add("L-"+str(depth), chain, issue="depth" if depth > 8 else
            "runtime-resolution" if depth > 4 else None)
    for key, value in {
        "empty": "", "short": c[:-1]+"\n", "hex": "g"+c[1:]+"\n",
        "width": "2"*(64 if len(c) == 40 else 40)+"\n", "extra": c+" junk\n",
        "prefix": "ref "+MAIN+"\n", "no-target": "ref: \n",
        "target": "ref: refs/heads/bad..name\n", "crlf": c+"\r\n",
        "space": c+" \t\n", "no-lf": c,
    }.items():
        add("M-"+key, raw={A: value}, issue="outside-profile")
    for key, leaf in [("dot", ".hidden"), ("space-name", "bad name"), ("lock", "a.lock")]:
        add("M-"+key, raw={"refs/heads/"+leaf: c+"\n"}, issue="invalid-name")
    add("P-valid", packed={A: p, "refs/tags/outer": tag})
    line = c+" "+A+"\n"
    for key, body in {
        "short": line+p[:12], "hex": "g"+line[1:], "name": c+" refs/heads/bad..x\n",
        "duplicate": line+line, "conflict": line+p+" "+A+"\n",
        "orphan": "^"+c+"\n"+line, "peel": tag+" refs/tags/outer\n^"+p+"\n",
        "order": p+" "+B+"\n"+line, "header": "# invalid\n"+line,
    }.items():
        add("P-"+key, bad_pack=HEADER+body, issue="packed-"+key)
        # Explicit oracle, including repeats and fragments without names.
        names = {"short": [A, None], "hex": [A], "name": ["refs/heads/bad..x"],
                 "duplicate": [A, A], "conflict": [A, A], "orphan": [None, A],
                 "peel": ["refs/tags/outer", None], "order": [B, A],
                 "header": [None, A]}[key]
        plan = plans["P-"+key]
        plan["packed_names"] = [n for n in names if n]
        plan["anomalous_records"] = [
            dict(name=n, record=line, field=line.split(" ")[0] if n else None)
            for n, line in zip(names, body.splitlines(keepends=True), strict=True)]
    for key, value in [("same", p), ("new", c), ("symbolic", MAIN), ("dangling", ABSENT)]:
        add("O-"+key, {A: value}, packed={A: p},
            states={A: dangling} if value == ABSENT else None,
            issue="dangling" if value == ABSENT else None)
    add("O-malformed", raw={A: "broken\n"}, packed={A: p}, issue="outside-profile")
    add("H-local")
    add("H-chain", {A: B, B: MAIN}, head=A)
    add("H-detached", head=c)
    add("H-unborn", head=ABSENT, states={"HEAD": unborn}, no_main=True)
    add("H-absent", head=None, issue="missing-head")
    add("H-malformed", head=None, raw={"HEAD": "broken\n"}, issue="malformed-head")
    add("H-missing", head=missing, inject=["HEAD"], issue="missing-object",
        states={"HEAD": ("missing-object", 0, "HEAD")})
    add("H-cycle", {A: "HEAD"}, head=A, inject=[A], issue="cycle",
        states={n: ("cycle", 2, n) for n in (A, "HEAD")})
    add("H-namespace", {"refs/tags/light": c}, head="refs/tags/light", issue="head-target")
    add("H-type", head=blob, inject=["HEAD"], issue="endpoint-type")
    excluded = {"refs/replace/"+c: p, "refs/stash": c, "refs/custom/example": p,
                "ORIG_HEAD": p, "MERGE_HEAD": c}
    add("U", excluded, exclude=excluded, inject=["ORIG_HEAD", "MERGE_HEAD"])
    require(len(plans) == 53, "scenario count")
    return plans


def inspect(root, limit=SIZE):
    files, entries, errors = {}, {}, []

    def visit(path, name, directory=False):
        if len(entries) >= ENTRIES or name.count("/") > 12:
            raise OverflowError("entry or depth limit")
        try:
            mode = os.lstat(path).st_mode
            if directory and stat.S_ISDIR(mode):
                entries[name] = "directory"
                with os.scandir(path) as children:
                    for child in children:
                        visit(child.path, name+"/"+child.name.decode("utf8", "surrogateescape"),
                              child.is_dir(follow_symlinks=False))
            elif not directory and stat.S_ISREG(mode):
                entries[name] = "regular"
                with open(path, "rb", opener=lambda p, f: os.open(p, f | os.O_NOFOLLOW)) as src:
                    data = src.read(limit+1)
                files[name] = data.hex()
                if len(data) > limit:
                    errors.append([name, "size limit"])
            else:
                entries[name] = "unsupported"
                errors.append([name, "unsupported type or location"])
        except FileNotFoundError:
            if name in ROOTS and name not in entries:
                entries[name] = "absent"
            else:
                errors.append([name, "missing"])
        except OSError as exc:
            errors.append([name, "unreadable", exc.errno])

    try:
        for name in (*ROOTS, "refs"):
            visit(os.path.join(os.fsencode(root), name.encode()), name, name == "refs")
    except (OverflowError, OSError) as exc:
        errors.append(["walk", str(exc)])
    return dict(files_hex=files, entries=entries, errors=errors, complete=not errors)


def matches(observation, files):
    return (observation["complete"] and not observation["errors"] and
            observation["files_hex"] == {n: v.encode().hex() for n, v in files.items()})


def valid(name):
    return (name.startswith("refs/") and not name.endswith(".")
            and not re.search(r"[\x00-\x20\x7f~^:?*\[\\]|\.\.|@\{", name)
            and all(x and not x.startswith(".") and not x.endswith(".lock")
                    for x in name.split("/")))


def unpack(raw, oid, objects):
    """Narrow sorted, fully peeled profile. Never salvage a partial map."""
    lines = raw.split("\n")
    require(lines.pop() == "" and lines.pop(0) == "# pack-refs with: peeled fully-peeled sorted ",
            "packed framing")
    packed = {}
    previous = ""
    while lines:
        value, _, name = lines.pop(0).partition(" ")
        require(oid(value) and valid(name), "packed record")
        require(name not in packed, "duplicate")
        require(name > previous, "order")
        previous = name
        packed[name] = value
        require(value in objects, "unknown packed tip")
        if objects[value]["kind"] == "tag":
            while objects[value]["kind"] == "tag":
                value = objects[value]["edges"][0]
            require(lines and lines.pop(0) == "^"+value, "peeled mismatch")
    return packed


def trace(graph, start, objects):
    path = []
    n = start
    while n in graph and n not in path and graph[n]["target"] is not None:
        path.append(n)
        n = graph[n]["target"]
    value = None
    if n in path:
        state = "cycle" if n == start else "enters-cycle"
    elif n not in graph:
        state = ("unborn" if start == "HEAD" and len(path) == 1
                 and n.startswith("refs/heads/") else "dangling")
    else:
        value = graph[n]["direct"]
        state = "resolved" if value in objects else "missing-object"
    kind = objects[value]["kind"] if value in objects else None
    return dict(target=graph[start]["target"], terminal=n, depth=len(path),
                state=state, oid=value, kind=kind, excessive=len(path) > 8)


def interpret(observation, width, objects):
    oid = re.compile("[0-9a-f]{%d}" % width).fullmatch
    files = {n: bytes.fromhex(h).decode("utf8", "surrogateescape")
             for n, h in observation["files_hex"].items()}
    errors, graph, packed = {}, {}, {}
    if "packed-refs" in files:
        try:
            packed = unpack(files.pop("packed-refs"), oid, objects)
            graph.update({n: dict(direct=v, target=None) for n, v in packed.items()})
        except ValueError as exc:
            errors["packed-refs"] = str(exc)
    for name, record in files.items():
        graph.pop(name, None)
        if name not in ROOTS and not valid(name):
            errors[name] = "invalid name"
        elif record.endswith("\n") and oid(record[:-1]):
            graph[name] = dict(direct=record[:-1], target=None)
        elif record.startswith("ref: ") and record.endswith("\n") and (
                valid(record[5:-1]) or record[5:-1] == "HEAD"):
            graph[name] = dict(target=record[5:-1], direct=None)
        else:
            errors[name] = "outside loose profile"
    resolved = {n: trace(graph, n, objects) for n in graph}
    excluded, blocks = [], {}
    if "HEAD" not in graph:
        blocks["HEAD"] = "missing or invalid"
    for n, r in resolved.items():
        if n != "HEAD" and not n.startswith(("refs/heads/", "refs/remotes/", "refs/notes/", "refs/tags/")):
            excluded.append(n)
        elif r["state"] not in ("resolved", "unborn"):
            blocks[n] = r["state"]
        elif n == "HEAD" and r["target"] and not r["target"].startswith("refs/heads/"):
            blocks[n] = "head-target"
        elif r["kind"] and r["kind"] != "commit" and not n.startswith("refs/tags/"):
            blocks[n] = "endpoint-type"
        elif r["excessive"]:
            blocks[n] = "depth"
    return dict(graph=resolved, packed=packed, shadowed={n: packed[n] for n in packed.keys() & files.keys()},
                excluded=sorted(excluded), blocks=blocks, errors=errors,
                complete=observation["complete"] and not errors)


def agrees(expected, actual):
    return (expected.keys() == actual.keys() and
            all(all(actual[n].get(k) == v for k, v in row.items()) for n, row in expected.items()))


def parse(data, style, width):
    rows = []
    if data:
        for line in data.split(b"\n")[:-1]:
            if style == "each":
                n, value, kind, sym = line.split(b"\0")
                require(kind in (b"commit", b"blob", b"tree", b"tag"), "type")
                row = dict(kind=kind.decode(), symref=sym.decode() or None)
            else:
                value, n = line.split(b" ", 1)
                row = {}
            require(n and b"\0" not in n and re.fullmatch(b"[0-9a-f]{%d}" % width, value), "row")
            rows.append(dict(row, name=n.decode(), oid=value.decode()))
        require(data.endswith(b"\n"), "truncated output")
    return rows


def compare(rows, names, graph, status, stderr):
    counts = Counter(r["name"] for r in rows)
    missing = sorted(names - counts.keys())
    wrong = []
    for row in rows:
        n = row["name"]
        if n in graph:
            for k, field in [("oid", "oid"), ("kind", "kind"), ("symref", "target")]:
                if k in row and row[k] != graph[n][field]:
                    wrong.append([n, k])
    return dict(rows=rows, omitted=missing, unexpected=sorted(counts.keys()-names),
                duplicates=sorted(n for n in counts if counts[n] > 1), differences=wrong,
                unmodeled=sorted(counts.keys()-graph.keys()),
                diagnostic_mentions=sorted(n for n in names if n.encode() in stderr),
                success=status == 0, physical_complete=False)


def readers(call, result, modern, width, names, graph):
    probes = {"recognition": ["rev-parse", "--is-bare-repository"],
              "each": ["for-each-ref", base.FORMAT], "show": ["show-ref"],
              "head": ["show-ref", "--head"], "fsck": ["fsck", "--no-reflogs", "--no-progress"]}
    if modern:
        probes.update(roots=["for-each-ref", "--include-root-refs", base.FORMAT],
                      verify=["refs", "verify", "--strict"])
    discovered = set()
    inventory = result["discovery"] = {}
    for key, args in probes.items():
        status, out, err = call(key, args)
        style = "each" if key in ("each", "roots") else "show"
        diagnostic = key in ("recognition", "fsck", "verify")
        try:
            rows = [] if diagnostic else parse(out, style, width)
            error = None
        except ValueError as exc:
            rows, error = [], str(exc)
        data = compare(rows, names, graph, status, err)
        data["coverage"] = ("diagnostic only" if diagnostic else
                            "failed scan" if error or status else
                            "partial" if data["omitted"] else "name coverage only")
        inventory[key] = dict(data, parse_error=error, diagnostic_only=diagnostic,
                              failed_inventory=bool(status or error) and not diagnostic)
        if key == "recognition":
            result["recognized"] = (status == 0 and out == b"true\n" and not err)
        discovered.update(r["name"] for r in rows)
    result.update(enumerated=sorted(discovered), physical_only=sorted(names-discovered))

    queries = result["queries"] = {}
    accessible = set()
    for n in sorted(names):
        commands = {"immediate": ["symbolic-ref", "-q", "--no-recurse", n],
                    "recursive": ["symbolic-ref", "-q", "--recurse", n],
                    "revision": ["rev-parse", "--verify", "-q", "--end-of-options", n],
                    "verification": ["show-ref", "--verify", "--", n],
                    "exists": ["show-ref", "--exists", n]}
        if n.startswith("refs/"):
            commands["grammar"] = ["check-ref-format", n]
        q = queries[n] = {}
        for key, args in commands.items():
            status, out, err = call(key+"/"+n, args)
            value = None
            if not status:
                if key != "grammar":
                    accessible.add(n)
                if key == "verification":
                    rows = parse(out, "show", width)
                    require(len(rows) == 1 and rows[0]["name"] == n, "verification framing")
                    value = rows[0]["oid"]
                elif key == "revision":
                    require(re.fullmatch(b"[0-9a-f]{%d}\n" % width, out), "revision framing")
                    value = out[:-1].decode()
                elif key in ("immediate", "recursive"):
                    require(out.endswith(b"\n") and out.count(b"\n") == 1, "symbolic framing")
                    value = out[:-1].decode()
                else:
                    require(not out, "unexpected boolean data")
            q[key] = dict(success=not status, value=value, diagnostic=bool(err))
            if n in graph and key not in ("grammar", "exists"):
                r = graph[n]
                expected = r["oid"]
                if key == "immediate":
                    expected = r["target"]
                if key == "recursive":
                    expected = r["terminal"] if r["target"] and "cycle" not in r["state"] else None
                q[key]["matches_graph"] = value == expected
    result["lookup_summary"] = {}
    for key in {k for q in queries.values() for k in q}:
        tested = {n: q[key] for n, q in queries.items() if key in q}
        result["lookup_summary"][key] = dict(
            supplied_only=True, physical_complete=False,
            failures=sorted(n for n, v in tested.items() if not v["success"]),
            differences=sorted(n for n, v in tested.items() if v.get("matches_graph") is False))
    result["lookup_only_among_git"] = sorted(accessible-discovered)
    result["physical_without_git_success"] = sorted(names-discovered-accessible)


def construct(cwd, clean, plan, modern, objects):
    fmt = cwd.name
    args = ["init", "-q", "--bare", "--template=", "--initial-branch=main", "--object-format="+fmt]
    require(not clean("init", args+(["--ref-format=files"] if modern else [])), "init")
    base.exact(clean("format", ["rev-parse", "--show-object-format"]), fmt)
    if modern:
        base.exact(clean("backend", ["rev-parse", "--show-ref-format"]), "files")
    for oid, obj in objects.items():
        base.exact(clean("write/"+oid, ["hash-object", "-w", "--stdin", "--literally",
                                        "-t", obj["kind"]], base.payload(obj)), oid)
        base.batch(fmt, objects, [oid], clean("read/"+oid, ["cat-file", "--batch"],
                                             (oid+"\n").encode()), {})
    missing = "1"*base.WIDTH[fmt]
    base.exact(clean("absence", ["cat-file", "--batch-check"], (missing+"\n").encode()),
               missing+" missing")
    for n, v in plan["packed"].items():
        require(not clean("prepack/"+n, ["update-ref", "--no-deref", n, v]), "prepack")
    if plan["packed"]:
        retain = [n for n, v in plan["packed"].items() if plan["loose"].get(n) == v]
        require(not clean("pack", ["pack-refs", "--all"] + (["--no-prune"] if retain else [])), "pack")
    for n, v in plan["loose"].items():
        if n in plan["injected"] or plan["packed"].get(n) == v:
            continue
        args = ["update-ref", "--no-deref", n, v] if v in objects else ["symbolic-ref", n, v]
        require(not clean("create/"+n, args), "writer")
    if "HEAD" not in plan["loose"]:
        (cwd/"HEAD").unlink()
    for n in plan["injected"]:
        if n == "HEAD" and n in plan["loose"]:
            (cwd/n).unlink()
        (cwd/n).parent.mkdir(parents=True, exist_ok=True)
        with (cwd/n).open("xb") as stream:
            stream.write(plan["files"][n].encode())
    if "packed-refs" in plan["files"] and not plan["packed"]:
        with (cwd/"packed-refs").open("xb") as stream:
            stream.write(plan["files"]["packed-refs"].encode())


def run(report, git, cwd, result, objects, modern):
    commands = result["commands"] = {}

    def call(key, args, data=b""):
        require(key not in commands, "duplicate command")
        row = commands[key] = {}
        return invoke(report, row, git, cwd, args, data)

    def clean(key, args, data=b""):
        status, out, err = call(key, args, data)
        require(not status and not err, key+" failed")
        return out

    plan = result["manifest"]
    construct(cwd, clean, plan, modern, objects)
    observed = result["physical"] = inspect(cwd)
    # Independent path verification uses the oracle only after the blind walk.
    # No reader runs on an unsupported entry or on divergent physical bytes.
    require(matches(observed, plan["files"]), "physical mismatch")
    for n, raw in plan["files"].items():
        with (cwd/n).open("rb") as known:
            require(known.read(SIZE+1) == raw.encode(), "manifest path mismatch")
    result["manifest_verified"] = True
    width = base.WIDTH[cwd.name]
    logic = result["logical"] = interpret(observed, width, objects)
    require(sorted(logic["shadowed"]) == plan["shadowed"], "shadowing")
    require(logic["packed"] == plan["packed"], "packed mismatch")
    require(logic["excluded"] == sorted(plan["excluded"]), "exclusions")
    require(agrees(plan["expected"], logic["graph"]), "graph mismatch")
    require(bool(logic["errors"]) == bool(plan["issue"] and
            plan["issue"].startswith(("packed-", "outside-", "invalid-", "malformed-"))),
            "unexpected parser disposition")
    result["candidate"] = "interpreted" if logic["complete"] else "captured-reject"
    names = set(plan["files"]) - {"packed-refs"} | set(plan["packed"]) | set(plan["packed_names"])
    readers(call, result, modern, width, names, logic["graph"])
    require(inspect(cwd) == observed, "physical change")
    failures = [n for n, r in logic["graph"].items() if n not in logic["excluded"]
                and r["state"] in ("resolved", "unborn")
                and any(not result["queries"][n][k]["matches_graph"]
                        for k in ("immediate", "revision", "recursive"))]
    result["runtime_failures"] = sorted(failures)
    result["packed_scan_failures"] = [k for k, v in result["discovery"].items()
                                      if "packed-refs" in logic["errors"] and v["failed_inventory"]]
    if not plan["issue"]:
        listing = result["discovery"]["each"]
        require(listing["success"] and not listing["duplicates"] and not listing["unexpected"]
                and not (set(listing["omitted"]) - {"HEAD", *plan["excluded"]})
                and not any(field != "symref" for _, field in listing["differences"]),
                "positive enumeration control")
    blocked = failures or logic["blocks"] or not logic["complete"] or not result["recognized"]
    result["admission"] = "block" if blocked else "eligible-excluding" if logic["excluded"] else "eligible"
    require(result["admission"] == plan["policy"], "unexpected admission")
    require(not any(v["parse_error"] for v in result["discovery"].values()), "reader framing")
    if result["id"] == "U":
        oid = plan["loose"][MAIN]
        base.batch(cwd.name, objects, [oid], clean("replacement-control", ["cat-file", "--batch"],
                                                 (oid+"\n").encode()), {})
    result["execution"] = "PASS"


def invoke(report, row, git, cwd, args, data=b""):
    report["processes"] += 1
    row["sequence"] = report["processes"]
    require(report["processes"] <= PROCESSES, "process limit")
    response = base.invoke(row, git, cwd, args, data)
    report["evidence_bytes"] += len(data)+len(response[1])+len(response[2])
    require(report["evidence_bytes"] <= EVIDENCE, "evidence budget")
    return response


def collect(report, executable):
    base.deadline = time.monotonic()+base.STAGE
    base.streams = report["streams"] = {}
    git = Path(shutil.which(executable)).resolve(strict=True)
    report.update(git=str(git), git_sha512=base.file_digest(git))
    try:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            meta = root/"metadata"
            meta.mkdir()
            for key, args in [("version", ["--version"]), ("build", ["version", "--build-options"])]:
                row = report["commands"][key] = {}
                status, out, err = invoke(report, row, git, meta, args)
                require(not status and not err, key)
                report[key] = out.decode()
            modern = sys.platform == "darwin"
            require((modern and report["version"] == "git version 2.50.1 (Apple Git-155)\n")
                    or (sys.platform == "linux" and report["version"] == "git version 2.43.0\n"),
                    "outside executable profile")
            for fmt in base.WIDTH:
                section, ids = base.catalog(fmt)
                report["formats"][fmt] = section
                results = section["scenarios"] = {}
                for key, plan in fixtures(ids).items():
                    result = results[key] = dict(id=key, manifest=plan, execution="FAIL",
                                                 plumbing="physical completeness unestablished")
                    try:
                        with tempfile.TemporaryDirectory(dir=root) as directory:
                            cwd = Path(directory)/fmt
                            cwd.mkdir()
                            run(report, git, cwd, result, section["objects"], modern)
                    except Exception as exc:
                        result["diagnostic"] = repr(exc)
                        print(fmt, key, exc, file=sys.stderr)
                control = results["H-local"]
                if control["execution"] == "PASS":
                    section["indistinguishable_from_local"] = [
                        name for name, case in results.items() if name != "H-local"
                        and case["execution"] == "PASS"
                        and all(case["commands"][key][field] == control["commands"][key][field]
                                for key in control["discovery"]
                                for field in ("observed_status", "stdout", "stderr"))]
                section["summary"] = {field: dict(Counter(str(r.get(field, "unknown")) for r in results.values()))
                                      for field in ("execution", "candidate", "admission", "recognized")}
                print(fmt, len(results), section["summary"])
    finally:
        report["git_final_sha512"] = base.file_digest(git)
        require(report["git_final_sha512"] == report["git_sha512"], "executable changed")
    for key, encoded in base.streams.items():
        require(base.digest(zlib.decompress(b64decode(encoded))) == key, "stream mismatch")
    require(all(r["execution"] == "PASS" for f in report["formats"].values()
                for r in f["scenarios"].values()), "scenario failure")
    report["execution"] = "PASS"


def controls():
    passed = []

    def check(label, condition):
        require(condition, "control "+label)
        passed.append(label)

    x, y = "1"*40, "2"*40
    objects = {x: {"kind": "commit"}, y: {"kind": "commit"}}
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root/"refs").mkdir()
        (root/"HEAD").write_bytes((x+"\n").encode())
        files = {"HEAD": x+"\n"}
        good = inspect(root)
        check("exact", matches(good, files))
        check("missing", not matches(good, dict(files, ORIG_HEAD=y)))
        check("extra", not matches(good, {}))
        check("wrong ID", not matches(good, {"HEAD": y+"\n"}))
        check("limit", not inspect(root, 4)["complete"])
        os.mkfifo(root/"refs/fifo")
        bad = inspect(root)
        check("unsupported", bad["entries"]["refs/fifo"] == "unsupported" and not bad["complete"])
        check("false completeness", not matches(dict(bad, complete=True), files))

    def model(files):
        physical = dict(files_hex={k: v.encode().hex() for k, v in files.items()}, complete=True)
        return interpret(physical, 40, objects)

    line = x+" "+A+"\n"
    check("duplicate packed", not model({"packed-refs": HEADER+line+line})["complete"])
    shadow = model({"packed-refs": HEADER+line, A: y+"\n"})
    check("override", shadow["shadowed"] == {A: x} and shadow["graph"][A]["oid"] == y
          and not agrees({A: {"oid": x}}, shadow["graph"]))
    graph = model({MAIN: x+"\n", A: "ref: "+B+"\n", B: "ref: "+MAIN+"\n",
                   Z: "ref: "+Z+"\n", "HEAD": "ref: "+A+"\n",
                   "refs/heads/d": "ref: "+ABSENT+"\n"})["graph"]
    check("correct graph", graph[A]["oid"] == x and graph[A]["depth"] == 2
          and graph[Z]["state"] == "cycle" and graph["refs/heads/d"]["state"] == "dangling")
    for label, name, change in [("same tip wrong edge", A, dict(target=MAIN)),
                                ("cycle classification", Z, dict(state="dangling")),
                                ("depth classification", A, dict(depth=1))]:
        altered = graph.copy()
        altered[name] = dict(graph[name], **change)
        check(label, not agrees(graph, altered))
    for label, data in [("truncated", line[:-1]), ("malformed", "bad "+A+"\n")]:
        try:
            parse(data.encode(), "show", 40)
        except ValueError:
            passed.append(label)
        else:
            raise ValueError(label)
    rows = parse(line.encode(), "show", 40)
    check("positive reader", not compare(rows, {A}, graph, 0, b"")["differences"])
    silent = compare(rows, {A, Z, "refs/heads/d"}, graph, 0, b"")
    check("silent success", silent["success"] and not silent["physical_complete"])
    check("omitted cycle", Z in silent["omitted"])
    check("omitted dangling", "refs/heads/d" in silent["omitted"])
    failure = compare([], {A, Z}, graph, 1, A.encode())
    check("incomplete diagnostic", not failure["success"] and failure["diagnostic_mentions"] == [A]
          and not failure["physical_complete"])
    return passed


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--git", default="git")
    cli.add_argument("--output", required=True, type=Path)
    args = cli.parse_args()
    report = dict(schema="reference-discovery-v1", requirement="RCT-009", scope="exploratory",
                  stage="isolated reader exploration", backend="files", inspection_size=SIZE,
                  inspection_entries=ENTRIES, inspection_depth=12,
                  stream_encoding="SHA512 -> base64(zlib(bytes))",
                  limitations=["Trusted Git and isolated fixed fixtures only", "No OS sandbox or aggregate quota",
                               "No qualification of general packed or loose semantics"],
                  started=base.now(), execution="FAIL", formats={}, commands={}, processes=0,
                  evidence_bytes=0, evidence_limit=EVIDENCE, process_limit=PROCESSES,
                  stage_seconds=base.STAGE, timeout_seconds=base.TIMEOUT, stream_limit=base.LIMIT,
                  address_limit=base.ADDRESS_LIMIT, file_limit=base.FILE_LIMIT,
                  temporary_limit=base.TEMP_LIMIT, temporary_entries=base.TEMP_ENTRIES,
                  environment=base.ENV, repository_environment={"GIT_DIR": "."},
                  system=platform.system(), release=platform.release(), machine=platform.machine(),
                  python=sys.version, program_sha512=base.file_digest(Path(__file__)),
                  reference_state_sha512=base.file_digest(Path(base.__file__)))
    try:
        stream = args.output.open("x", encoding="utf8")
    except OSError as exc:
        cli.error(str(exc))
    with stream:
        try:
            if sys.platform == "linux":
                report["distribution"] = platform.freedesktop_os_release()["PRETTY_NAME"]
            report["controls"] = controls()
            collect(report, args.git)
        except Exception as exc:
            report["diagnostic"] = repr(exc)
            print(exc, file=sys.stderr)
        report["completed"] = base.now()
        json.dump(report, stream, sort_keys=True, separators=(",", ":"))
        stream.write("\n")
    print(report["processes"], "Git calls", report["execution"])
    return int(report["execution"] != "PASS")


if __name__ == "__main__":
    sys.exit(main())
