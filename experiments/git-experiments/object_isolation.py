"""RCT-010. Physical and effective reads in disposable synthetic bare repositories."""
import argparse
import base64
from collections import Counter
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import platform
import re
import shutil
import sys
import tempfile
import time
import zlib

# A private module instance keeps environment variation local to this program.
spec = importlib.util.spec_from_file_location("isolation_inventory",
                                              Path(__file__).with_name("object_inventory.py"))
inv = importlib.util.module_from_spec(spec)
spec.loader.exec_module(inv)
require = inv.require
MAIN = "refs/heads/main"
REPLACE = "refs/replace/"
ALT = "refs/experiment/"
CAP = 7000
STAGE = 360
EVIDENCE = 32 << 20
ALL = ["cat-file", "--batch-all-objects", "--batch-check"]
BASE = dict(inv.ENV, GIT_NO_LAZY_FETCH="1", GIT_OPTIONAL_LOCKS="0")
UBUNTU = ("linux", "git version 2.43.0\n")
APPLE = ("darwin", "git version 2.50.1 (Apple Git-155)\n")
GRAFT_NOTICES = {
    UBUNTU: (
        b"hint: Support for <GIT_DIR>/info/grafts is deprecated\n"
        b"hint: and will be removed in a future Git version.\n"
        b"hint: \n"
        b'hint: Please use "git replace --convert-graft-file"\n'
        b"hint: to convert the grafts into replace refs.\n"
        b"hint: \n"
        b"hint: Turn this message off by running\n"
        b'hint: "git config advice.graftFileDeprecated false"\n'
    ),
    APPLE: (
        b"hint: Support for <GIT_DIR>/info/grafts is deprecated\n"
        b"hint: and will be removed in a future Git version.\n"
        b"hint:\n"
        b'hint: Please use "git replace --convert-graft-file"\n'
        b"hint: to convert the grafts into replace refs.\n"
        b"hint:\n"
        b"hint: Turn this message off by running\n"
        b'hint: "git config set advice.graftFileDeprecated false"\n'
    ),
}
GRAFT_DIGESTS = {
    UBUNTU: "ea9ed422241e0cfcff0c1f703a70f84842971b3f36f9d1fe558ca06fc58aeb47"
            "78b1b9dfc82ed210819b4478852e2860b2070216dceed90e04b70e295a6a393b",
    APPLE: "65dced459999e64d7f91eacedfccaa070e8c5be08170798ae841748ab67db7aa"
           "fa2ae042a469cdbd1e595a9ea39d7d9c3bde399f3dae738ead95b3e1d826afa9",
}
GRAFT_READERS = ("closure", "fsck", "log", "parents", "peeled")
IDENT = "Fixture <fixture@example.invalid> 1700000000 +0000\n"


def native(fmt, kind, data):
    return hashlib.new(fmt, inv.frame(kind, data)).hexdigest()


def edges(fmt, kind, data):
    """Parse the four deliberately narrow fixture grammars from raw bytes."""
    if kind == "blob":
        return []
    if kind == "tree":
        entries = []
        while data:
            header, sep, rest = data.partition(b"\0")
            mode, name = header.split(b" ", 1)
            width = inv.WIDTH[fmt]//2
            require(sep and mode in (b"100644", b"100755") and name and len(rest) >= width, "tree")
            entries.append(dict(mode=mode.decode(), name_hex=name.hex(), oid=rest[:width].hex()))
            data = rest[width:]
        return entries
    header, sep, _ = data.partition(b"\n\n")
    require(sep, "headers")
    rows = [line.split(" ", 1) for line in header.decode("ascii").split("\n")]
    if kind == "commit":
        keys = [k for k, v in rows]
        require(keys == ["tree"]+["parent"]*(len(rows)-3)+["author", "committer"], "commit")
        return [dict(role=k, oid=v) for k, v in rows[:-2]]
    require(kind == "tag" and [k for k, v in rows] == ["object", "type", "tag", "tagger"], "tag")
    return [dict(declared=rows[1][1], oid=rows[0][1])]


def catalog(fmt):
    objects, ids = {}, {}

    def add(label, kind, body, structure):
        oid = native(fmt, kind, body)
        require(oid not in objects and label not in ids, "collision")
        require(edges(fmt, kind, body) == structure, "catalog edges")
        ids[label] = oid
        objects[oid] = dict(label=label, kind=kind, length=len(body), payload_sha512=inv.retain(body),
                            structure=structure, edges=[e["oid"] for e in structure])

    for label, data in [("x", b"x\0\n"), ("y", b"y\0\n"), ("long", b"longer\xff\n"),
                        ("spare", b"outside all roots\n")]:
        add(label, "blob", data, [])
    for label, mode, name, child in [("T", "100644", "a", "x"), ("name", "100644", "b", "x"),
                                     ("child", "100644", "a", "long"), ("mode", "100755", "a", "x")]:
        entries = [(mode, name, child), ("100644", "z", "y")]
        body = b"".join(f"{m} {n}\0".encode()+bytes.fromhex(ids[o]) for m, n, o in entries)
        add(label, "tree", body, [dict(mode=m, name_hex=n.encode().hex(), oid=ids[o])
                                  for m, n, o in entries])

    def commit(label, parents="", tree="T", message=None):
        fields = [("tree", ids[tree])]+[("parent", ids[p]) for p in parents.split()]
        text = "".join(f"{k} {v}\n" for k, v in fields)
        text += f"author {IDENT}committer {IDENT}\n{message or label}\n"
        add(label, "commit", text.encode(), [dict(role=k, oid=v) for k, v in fields])

    commit("Q", tree="child")
    commit("A")
    commit("L", "A")
    commit("R", "A", "name")
    commit("M", "L R")
    commit("msg", "L R", message="Z")
    commit("tree", "L R", "mode", "M")
    commit("set", "L Q")
    commit("reverse", "R L")
    commit("parent", "Q")
    commit("root")
    commit("added", "Q")
    for label, target in [("inner", "M"), ("outer", "inner"), ("other", "Q"),
                          ("outer2", "other")]:
        oid = ids[target]
        kind = objects[oid]["kind"]
        body = f"object {oid}\ntype {kind}\ntag {label}\ntagger {IDENT}\n{label}\n"
        add(label, "tag", body.encode(), [dict(declared=kind, oid=oid)])
    return objects, ids


def plans(ids):
    missing = "1"*len(ids["M"])
    require(missing not in ids.values(), "missing collision")
    lookup = dict(ids, absent=missing, invalid="not-an-oid")

    def plan(name, focus="M", pairs=(), graft=None, named=False, storage="loose",
             packed=False, alternate=False, matrix=False, malformed=None):
        roots = {MAIN: ids["M"], "refs/tags/light": ids["M"], "refs/tags/nested": ids["outer"]}
        if named:
            roots["refs/heads/independent"] = ids["set"]
        refs = {lookup[k]: lookup[v] for k, v in pairs}
        grafts = {}
        record = malformed
        if graft:
            vertex, *parents = graft.split()
            grafts[lookup[vertex]] = [lookup[p] for p in parents]
            record = " ".join(lookup[n] for n in graft.split())+"\n"
        profiles = ["enabled", "both", "isolated"]
        if matrix:
            profiles = ["enabled", "env", "option", "both", "empty", "isolated"]
        elif record:
            profiles.insert(1, "env")
        if alternate:
            profiles += ["alternate", "alternate-off"]
        return name, dict(focus=ids[focus], roots=roots, replacements=refs,
                          namespace=ALT if alternate else REPLACE, grafts=grafts, graft_file=record,
                          ref_storage=storage, packed_objects=packed, profiles=profiles,
                          unsupported=name.startswith("M-") or name in ("O-cross", "N-cycle"))

    yield plan("B")
    for key, original, substitute in [
            ("R-message", "M", "msg"), ("R-tree", "M", "tree"), ("R-parent", "L", "parent"),
            ("R-add", "A", "added"), ("R-drop", "L", "root"), ("R-set", "M", "set"),
            ("R-order", "M", "reverse"), ("R-ancestor", "A", "Q"), ("R-named", "M", "set"),
            ("O-equal", "x", "y"), ("O-size", "x", "long"), ("O-name", "T", "name"),
            ("O-child", "T", "child"), ("O-mode", "T", "mode"), ("O-tag", "outer", "outer2"),
            ("O-intermediate", "inner", "other"), ("O-cross", "x", "child")]:
        yield plan(key, original, [(original, substitute)], named=key == "R-named",
                   matrix=key in ("R-set", "O-equal"))
    yield plan("N-chain", pairs=[("M", "msg"), ("msg", "reverse")])
    yield plan("N-independent", pairs=[("M", "reverse"), ("L", "parent")])
    yield plan("N-cycle", pairs=[("M", "msg"), ("msg", "M")])
    for storage in ("loose", "retained", "pruned"):
        yield plan("P-"+storage, pairs=[("M", "set")], storage=storage, packed=storage != "retained")
    for key, record in [("suppress", "L"), ("add", "A Q"), ("change", "R Q"),
                        ("merge-add", "L A Q"), ("merge-drop", "M L"),
                        ("order", "M R L"), ("intermediate", "L R")]:
        yield plan("G-"+key, record.split()[0], graft=record, matrix=key == "order")
    yield plan("X-different", pairs=[("M", "reverse")], graft="L Q", matrix=True)
    yield plan("X-same", pairs=[("M", "set")], graft="M R L", matrix=True)
    yield plan("X-ancestor", "L", [("L", "parent")], graft="M L")
    yield plan("E-alternate", pairs=[("M", "set")], alternate=True)
    yield plan("M-missing", pairs=[("M", "absent")])
    yield plan("M-invalid", pairs=[("invalid", "msg")])
    yield plan("M-absent", pairs=[("absent", "msg")])
    yield plan("M-bad-graft", malformed="malformed graft\n")
    yield plan("M-parent", graft="M absent")
    yield plan("M-short", malformed=ids["M"]+" "+ids["L"][:-1]+"\n")


def environment(profile):
    env = BASE.copy()
    if profile in ("enabled", "option", "empty", "alternate"):
        del env["GIT_NO_REPLACE_OBJECTS"]
    if profile in ("empty", "isolated"):
        env["GIT_GRAFT_FILE"] = "info/empty"
    if profile in ("alternate", "alternate-off"):
        env["GIT_REPLACE_REF_BASE"] = ALT
    flags = ["--no-replace-objects"] if profile in ("option", "both", "isolated") else []
    return env, flags


def validate_environment(profile, env):
    controls = {}
    if profile in ("env", "both", "isolated", "alternate-off"):
        controls["GIT_NO_REPLACE_OBJECTS"] = "1"
    if profile in ("alternate", "alternate-off"):
        controls["GIT_REPLACE_REF_BASE"] = ALT
    if profile in ("empty", "isolated"):
        controls["GIT_GRAFT_FILE"] = "info/empty"
    require({k: v for k, v in env.items() if "REPLACE" in k or "GRAFT" in k} == controls,
            "unexpected environment")


def invoke(report, row, git, cwd, profile, args, data=b""):
    env, flags = environment(profile)
    validate_environment(profile, env)
    report["calls"] += 1
    require(report["calls"] <= CAP, "process limit")
    row.update(sequence=report["calls"], profile=profile)
    saved = inv.ENV
    try:
        inv.ENV = env
        response = inv.invoke(row, git, cwd, flags+args, data)
    finally:
        inv.ENV = saved
    report["bytes"] += len(data)+len(response[1])+len(response[2])
    require(report["bytes"] <= EVIDENCE, "stream budget")
    return response


def snapshot(cwd):
    files = {}
    for i, path in enumerate(cwd.rglob("*"), 1):
        require(i <= inv.TEMP_ENTRIES and not path.is_symlink(), "unsafe snapshot")
        if not path.is_dir():
            files[str(path.relative_to(cwd))] = inv.retain(inv.bounded(path))
    return files


def construct(fmt, cwd, objects, plan, case, call, modern):
    def clean(label, args, data=b""):
        status, out, err = call(label, args, data)
        require(not status and not err, "setup "+label)
        return out

    args = ["init", "-q", "--bare", "--template=", "--initial-branch=main", "--object-format="+fmt]
    require(not clean("init", args+(["--ref-format=files"] if modern else [])), "init")
    require(clean("format", ["rev-parse", "--show-object-format"]) == inv.lines([fmt]), "format")
    if modern:
        require(clean("backend", ["rev-parse", "--show-ref-format"]) == b"files\n", "backend")
    (cwd/"info").mkdir(exist_ok=True)
    (cwd/"info/empty").touch(exist_ok=False)
    paths = []
    for oid, item in objects.items():
        file = cwd/"objects"/oid[:2]/oid[2:]
        file.parent.mkdir(exist_ok=True)
        body = inv.payload(item)
        require(native(fmt, item["kind"], body) == oid, "native hash")
        with file.open("xb") as f:
            f.write(zlib.compress(inv.frame(item["kind"], body)))
        paths.append(file)
    for ref, oid in plan["roots"].items():
        require(not clean(ref, ["update-ref", "--no-deref", ref, oid]), "write root")
    ids = sorted(objects)
    if plan["packed_objects"]:
        prefix = "objects/pack/pack"
        packet = clean("pack", ["-c", "pack.writeReverseIndex=false", "pack-objects",
                                "--threads=1", "--window=0", prefix], inv.lines(ids))
        require(re.fullmatch(rb"[0-9a-f]{%d}\n" % inv.WIDTH[fmt], packet), "pack name")
        name = prefix+"-"+packet[:-1].decode()
        pack = case["pack"] = dict(name=name)
        inv.verify(fmt, cwd, name, objects, clean("verify", ["verify-pack", "-v", name+".idx"]), pack)
        for file in paths:
            file.unlink()
        require({str(p.relative_to(cwd)) for p in (cwd/"objects").rglob("*") if p.is_file()}
                == {name+".idx", name+".pack"}, "packed storage")
    inv.inventory(clean("inventory", ALL), objects, case)
    inv.batch(fmt, objects, ids, clean("bodies", ["cat-file", "--batch"], inv.lines(ids)), case)
    before = case["pristine"] = snapshot(cwd)
    baseline_refs = {n: inv.retain(inv.lines([oid])) for n, oid in plan["roots"].items()}
    require({n: v for n, v in before.items() if n.startswith("refs/")} == baseline_refs
            and "packed-refs" not in before and "info/grafts" not in before
            and before["info/empty"] == inv.retain(b""), "pristine references")
    expected = dict(plan["roots"])
    refs = {plan["namespace"]+k: v for k, v in plan["replacements"].items()}
    expected.update(refs)
    for name, oid in refs.items():
        if oid in objects:
            require(not clean(name, ["update-ref", "--no-deref", name, oid]), "write replacement")
        else:
            (cwd/name).parent.mkdir(exist_ok=True)
            with (cwd/name).open("xb") as f:
                f.write(inv.lines([oid]))
    graft = plan["graft_file"]
    if graft is not None:
        with (cwd/"info/grafts").open("xb") as f:
            f.write(graft.encode())
    if plan["ref_storage"] != "loose":
        retained = plan["ref_storage"] == "retained"
        require(not clean("pack-refs", ["pack-refs", "--all"]+(["--no-prune"] if retained else [])), "refs")
        text = "# pack-refs with: peeled fully-peeled sorted \n"
        for n, oid in sorted(expected.items()):
            text += oid+" "+n+"\n"
            if n == "refs/tags/nested":
                text += "^"+expected[MAIN]+"\n"
        expected = expected if retained else {}
        expected_pack = {"packed-refs": inv.retain(text.encode())}
    else:
        expected_pack = {}
    state = snapshot(cwd)
    expected_files = {k: v for k, v in before.items() if not k.startswith("refs/")}
    expected_files.update({n: inv.retain(inv.lines([oid])) for n, oid in expected.items()})
    expected_files.update(expected_pack)
    if graft is not None:
        expected_files["info/grafts"] = inv.retain(graft.encode())
    require(state == expected_files and state["HEAD"] == inv.retain(b"ref: refs/heads/main\n"),
            "metadata mismatch")
    return state


def hypothesis(objects, plan, substitutions, grafts):
    """Follow requested names but take outgoing edges from the hypothesized bodies."""
    roots = plan["roots"]
    todo = list(roots.values())
    seen, parents = set(), {}
    while todo:
        oid = todo.pop()
        if oid in seen:
            continue
        seen.add(oid)
        obj = objects.get(substitutions.get(oid, oid))
        if obj is None:
            return None
        children = obj["edges"]
        if obj["kind"] == "commit":
            parents[oid] = grafts.get(oid, children[1:])
            children = children[:1]+parents[oid]
        todo.extend(children)
    peeled = roots["refs/tags/nested"]
    while objects[substitutions.get(peeled, peeled)]["kind"] == "tag":
        peeled = objects[substitutions.get(peeled, peeled)]["edges"][0]
    return dict(parents=parents, closure=sorted(seen), peel=peeled)


def predictions(objects, plan):
    refs, grafts = plan["replacements"], plan["grafts"]
    choices = {"native": {}}
    if refs:
        choices["single"] = refs
        recursive = {}
        for n in refs:
            path = set()
            v = n
            while v in refs and v not in path:
                path.add(v)
                v = refs[v]
            if v in path:
                break
            recursive[n] = v
        else:
            if recursive != refs:
                choices["recursive"] = recursive
    models = {}
    for name, mapping in choices.items():
        models[name] = hypothesis(objects, plan, mapping, {})
        if grafts:
            models[name+"+graft"] = hypothesis(objects, plan, mapping, grafts)
    return choices, models


def identify(fmt, objects, requested, reported, kind, size, data):
    require(size == len(data), "payload length")
    actual = native(fmt, kind, data)
    require(actual in objects, "unrecognized payload")
    item = objects[actual]
    parsed = edges(fmt, kind, data)
    require(data == inv.payload(item) and parsed == item["structure"], "payload/edge mismatch")
    return dict(requested=requested, reported=reported, kind=kind, size=size, rehashed=actual,
                payload_sha512=inv.retain(data), structure=parsed, expected=objects[requested]["structure"],
                original_id_with_other_bytes=reported == requested != actual,
                physical=actual == requested and reported in (None, requested))


def responses(fmt, objects, ids, raw, bodies, partial=False):
    result = []
    pos = 0
    for requested in ids:
        if partial and pos == len(raw):
            break
        end = raw.find(b"\n", pos)
        require(end >= pos, "truncated header")
        header = raw[pos:end].decode("ascii")
        pos = end+1
        if header == requested+" missing":
            result.append(dict(requested=requested, missing=True, physical=False))
            continue
        reported, kind, number = header.split(" ")
        require(re.fullmatch("[0-9a-f]{%d}" % inv.WIDTH[fmt], reported)
                and re.fullmatch("0|[1-9][0-9]{0,7}", number)
                and kind in ("tree", "tag", "blob", "commit"), "batch fields")
        size = int(number)
        if bodies:
            require(raw[pos+size:pos+size+1] == b"\n", "truncated payload")
            row = identify(fmt, objects, requested, reported, kind, size, raw[pos:pos+size])
            pos += size+1
        else:
            obj = objects[requested]
            row = dict(requested=requested, reported=reported, kind=kind, size=size,
                       metadata_match=(reported, kind, size) == (requested, obj["kind"], obj["length"]))
        result.append(row)
    require(pos == len(raw), "extra batch data")
    return result


def matching(models, field, value):
    return [name for name, model in models.items() if model and model[field] == value]


def matches_payload(rows, ids, mapping):
    return len(rows) == len(ids) and all(
        row.get("reported") == n and row.get("rehashed") == mapping.get(n, n)
        for n, row in zip(ids, rows))


def history(raw, objects, log):
    require(raw.endswith(b"\n"), "history framing")
    parents = {}
    for line in raw[:-1].decode("ascii").split("\n"):
        if log:
            oid, tail = line.split(":", 1)
            others = tail.split(" ") if tail else []
        else:
            oid, *others = line.split(" ")
        require(oid in objects and oid not in parents and all(x in objects for x in others), "history IDs")
        parents[oid] = others
    return parents


def diagnostic(err, build, reader, profile, has_graft):
    if not err:
        return "clean"
    # Only these probes read a controlled empty file or a fixture info/grafts.
    # Exit status is checked independently, including for recognized notices.
    graft_input = profile in ("empty", "isolated") or (
        has_graft and profile in ("enabled", "env", "option", "both"))
    if graft_input and reader in GRAFT_READERS and err == GRAFT_NOTICES.get(build):
        return "graft-notice"
    if b"replace depth" in err:
        return "replacement-recursion"
    if b"bad graft" in err:
        return "bad-graft"
    if b"replacement" in err or b"replace/" in err:
        return "replacement-diagnostic"
    return "unclassified"


def signature(group):
    return (group["payload"], group["parents"], group["log"], group["closure"], group["peeled"])


def observe(fmt, objects, plan, build, profile, call, group, mappings, models, save):
    ids = sorted(objects)
    focus = plan["focus"]
    roots = list(dict.fromkeys(plan["roots"].values()))
    tips = [x for x in roots if objects[x]["kind"] == "commit"]
    kind = objects[focus]["kind"]
    probes = {
        "inventory": ALL, "all_bodies": ["cat-file", "--batch-all-objects", "--batch"],
        "mixed": ["cat-file", "--batch"], "check": ["cat-file", "--batch-check"],
        "type": ["cat-file", "-t", focus], "size": ["cat-file", "-s", focus],
        "body": ["cat-file", kind, focus],
        "revision": ["rev-parse", "--verify", "--end-of-options", focus],
        "peeled": ["rev-parse", "--verify", "--end-of-options", plan["roots"]["refs/tags/nested"]+"^{}"],
        "parents": ["rev-list", "--parents", *tips, "--"],
        "log": ["log", "--no-decorate", "--no-color", "--format=%H:%P", *tips, "--"],
        "closure": ["rev-list", "--objects", "--no-object-names", *roots, "--"],
        "refs": ["for-each-ref", "--format=%(refname)%00%(objectname)%00%(objecttype)"],
        "fsck": ["fsck", "--no-progress", "--no-reflogs", "--no-dangling", *roots],
    }
    output, failed, diagnostics = {}, [], {}
    for key, args in probes.items():
        status, raw, err = call(key, args, inv.lines(ids) if key in ("mixed", "check") else b"")
        output[key] = raw
        if status:
            failed.append(key)
        if err:
            diagnostics[key] = diagnostic(err, build, key, profile, plan["graft_file"] is not None)
    group.update(failed=failed, diagnostics=diagnostics)
    if "inventory" not in failed:
        inv.inventory(output["inventory"], objects, group)
    else:
        group["inventory"] = "rejected"
    for key in ("mixed", "check", "all_bodies"):
        rows = responses(fmt, objects, ids, output[key], key != "check", key in failed)
        group[key+"_rows"] = save(rows)
        if key == "all_bodies":
            group["all_bodies"] = ("rejected" if key in failed else
                                   "physical" if matches_payload(rows, ids, {}) else "unestablished")
        elif key == "mixed":
            payloads = [n for n, mapping in mappings.items() if matches_payload(rows, ids, mapping)]
            group["payload_models"] = payloads
            group["substitutions"] = {r["requested"]: r["rehashed"] for r in rows
                                      if r.get("original_id_with_other_bytes")}
            group["payload"] = ("rejected" if key in failed else "physical" if "native" in payloads
                                else "substituted" if payloads else "unestablished")
            if group["payload"] == "physical":
                reconstructed = {r["requested"]: dict(edges=[e["oid"] for e in r["structure"]])
                                 for r in rows}
                require(sorted(inv.closure(reconstructed, roots)) == models["native"]["closure"],
                        "native closure mismatch")
                group["native_edges"] = "verified"
            else:
                group["native_edges"] = "unestablished"
        else:
            group["check_models"] = [label for label, mapping in mappings.items()
                                     if len(rows) == len(ids) and all(
                                         mapping.get(n, n) in objects and r.get("reported") == n
                                         and r.get("kind") == objects[mapping.get(n, n)]["kind"]
                                         and r.get("size") == objects[mapping.get(n, n)]["length"]
                                         for r, n in zip(rows, ids))]
            group["check"] = ("rejected" if key in failed else "agreement" if
                              all(r.get("metadata_match") for r in rows) else "different")
    for key in ("parents", "log", "closure", "peeled"):
        if key in failed:
            group[key] = "rejected"
            continue
        if key in ("parents", "log"):
            value = history(output[key], objects, key == "log")
            field = "parents"
        elif key == "closure":
            require(output[key].endswith(b"\n"), "closure framing")
            value = sorted(output[key].decode("ascii").splitlines())
            require(len(set(value)) == len(value) and set(value) <= objects.keys(), "closure IDs")
            field = key
        else:
            value = output[key][:-1].decode("ascii")
            require(value in objects and output[key] == inv.lines([value]), "peel")
            field = "peel"
        group[key+"_observed"] = value
        matched = group[key+"_models"] = matching(models, field, value)
        group[key] = "physical" if "native" in matched else "altered" if matched else "unestablished"
    if "revision" not in failed:
        require(output["revision"] == inv.lines([focus]), "revision")
    if "type" not in failed:
        require(output["type"] in [inv.lines([k]) for k in ("blob", "tree", "commit", "tag")], "type")
        group["type"] = output["type"][:-1].decode()
    if "size" not in failed:
        require(re.fullmatch(rb"(0|[1-9][0-9]*)\n", output["size"]), "size")
        group["size"] = int(output["size"])
    if "body" not in failed:
        data = output["body"]
        group["individual"] = identify(fmt, objects, focus, None, kind, len(data), data)
    if "refs" not in failed:
        refs = group["refs"] = {}
        for line in output["refs"].splitlines():
            ref, oid, typ = line.decode("ascii").split("\0")
            require(ref not in refs, "duplicate ref")
            refs[ref] = [oid, typ]
        group["ordinary_roots_exact"] = all(refs.get(n) == [v, objects[v]["kind"]]
                                            for n, v in plan["roots"].items())
    group["comparison"] = list(signature(group))
    if "individual" in group:
        observed = group["individual"]["rehashed"]
        group["individual_models"] = [key for key, mapping in mappings.items()
                                      if mapping.get(focus, focus) == observed]
    group["traversal"] = ("rejected" if "rejected" in signature(group)[1:4] else
                          "unestablished" if "unestablished" in signature(group)[1:4] else
                          "altered" if "altered" in signature(group)[1:4] else "physical")


def adequate(g):
    return (g.get("all_bodies") == "physical" and g.get("inventory") == g.get("check") == "agreement"
            and g.get("native_edges") == "verified" and g.get("ordinary_roots_exact")
            and g.get("individual", {}).get("physical") and g.get("type") == g["individual"]["kind"]
            and g.get("size") == g["individual"]["size"] and not g["failed"]
            and set(g["diagnostics"].values()) <= {"graft-notice"} and signature(g) == ("physical",)*5)


def replacement_active(group):
    return group["payload"] == "substituted" and bool(group["substitutions"])


def graft_active(group):
    return (group["parents"] == group["log"] == "altered"
            and "native+graft" in group["parents_models"] and "native+graft" in group["log_models"])


def execute(report, git, cwd, objects, name, plan, result, build):
    fmt = cwd.name
    mappings, models = predictions(objects, plan)
    result.update(models=models, substitutions=mappings, commands={}, groups={})
    require(models["native"]["closure"] == sorted(inv.closure(objects, plan["roots"].values())), "roots")

    def save(rows):
        key = inv.digest(json.dumps(rows, sort_keys=True).encode())
        report["tables"][key] = rows
        return key

    def caller(section, profile):
        def call(key, args, data=b""):
            require(key not in section, "duplicate command")
            row = section[key] = {}
            return invoke(report, row, git, cwd, profile, args, data)
        return call

    state = construct(fmt, cwd, objects, plan, result, caller(result["commands"], "env"), build == APPLE)
    for profile in plan["profiles"]:
        group = result["groups"][profile] = dict(commands={}, before=snapshot(cwd))
        require(group["before"] == state, "before")
        try:
            observe(fmt, objects, plan, build, profile, caller(group["commands"], profile),
                    group, mappings, models, save)
        finally:
            group["after"] = snapshot(cwd)
            require(group["after"] == state, "after")
    groups = result["groups"]
    enabled = groups["alternate" if name == "E-alternate" else "enabled"]
    isolated = groups["isolated"]
    safe = adequate(isolated)
    result["candidate_profile"] = "isolated" if plan["graft_file"] else "both"
    candidate = groups[result["candidate_profile"]]
    result["candidate_evidence"] = adequate(candidate)
    active = replacement_active(enabled)
    altered = graft_active(groups["env"]) if plan["graft_file"] else False
    if not plan["unsupported"]:
        require(safe and result["candidate_evidence"], "isolated evidence insufficient")
        for profile, g in groups.items():
            require(g["inventory"] == "agreement" and g["all_bodies"] == "physical"
                    and not g["failed"] and set(g["diagnostics"].values()) <= {"graft-notice"},
                    "unexpected reader failure or diagnostic "+profile)
        if name == "E-alternate":
            require(adequate(groups["enabled"]) and adequate(groups["alternate-off"]), "alternate leakage")
        if plan["replacements"]:
            require(active, "inactive replacement")
        if plan["grafts"]:
            require(altered, "inactive graft")
        if name == "B":
            require(adequate(enabled), "baseline")
    result["replacement"] = ("absent" if not plan["replacements"] else
                             "demonstrated" if active and groups["both"]["payload"] == "physical" and safe else "unestablished")
    result["graft"] = ("absent" if not plan["graft_file"] else
                       "demonstrated" if altered and safe else "unestablished")
    result["admission"] = ("reject-unsupported" if plan["unsupported"] else
                           "reject-unestablished" if not safe else
                           "reject-graft-profile" if plan["graft_file"] else
                           "eligible-excluding" if plan["replacements"] else "eligible")
    result["execution"] = "PASS"


def controls(fmt, objects, ids):
    passed = []

    def check(label, condition):
        require(condition, "control: "+label)
        passed.append(label)

    def rejects(label, fn, *args):
        try:
            fn(*args)
        except ValueError:
            passed.append(label)
        else:
            raise ValueError("accepted "+label)

    x, y = ids["x"], ids["y"]
    body = inv.payload(objects[x])
    other = inv.payload(objects[y])
    row = identify(fmt, objects, x, x, "blob", len(body), body)
    check("physical", row["physical"])
    swapped = identify(fmt, objects, x, x, "blob", len(other), other)
    check("original ID with replacement", not swapped["physical"] and swapped["original_id_with_other_bytes"])
    check("equal length", len(other) == len(body) and not matches_payload([swapped], [x], {}))
    check("replacement ID with original", not identify(fmt, objects, y, y, "blob", len(body), body)["physical"])
    check("reported ID", not identify(fmt, objects, x, y, "blob", len(body), body)["physical"])
    rejects("type", identify, fmt, objects, x, x, "tree", len(body), body)
    rejects("size", identify, fmt, objects, x, x, "blob", len(body)+1, body)
    for label, source, wrong in [("parent order", "M", "reverse"), ("tree name", "T", "name"),
                                 ("tree child", "T", "child"), ("tree mode", "T", "mode"),
                                 ("tag target", "outer", "outer2")]:
        oid = ids[source]
        obj = objects[oid]
        altered = {oid: dict(obj, structure=objects[ids[wrong]]["structure"])}
        rejects(label, identify, fmt, altered, oid, oid, obj["kind"], obj["length"], inv.payload(obj))
    line = f"{x} blob {len(body)}\n".encode()
    rejects("missing inventory", inv.inventory, line, objects, {})
    rejects("extra inventory", inv.inventory, line+line.replace(x.encode(), y.encode()), {x: objects[x]}, {})
    rejects("truncation", responses, fmt, objects, [x], line+body, True)
    rejects("bad framing", responses, fmt, objects, [x], b"invalid\n", True)
    good = dict(all_bodies="physical", inventory="agreement", check="agreement", native_edges="verified", ordinary_roots_exact=True,
                individual=row, type="blob", size=len(body), failed=[], diagnostics={},
                payload="physical", parents="physical", log="physical", closure="physical", peeled="physical")
    check("positive evidence", adequate(good))
    check("changed traversal", not adequate(dict(good, parents="altered")))
    warning = diagnostic(b"hint: grafts???", UBUNTU, "body", "isolated", False)
    check("unknown warning", not adequate(dict(good, diagnostics={"body": warning})))
    for build, other in ((UBUNTU, APPLE), (APPLE, UBUNTU)):
        notice = GRAFT_NOTICES[build]
        label = build[0]+" graft notice: "
        check(label+"digest", inv.digest(notice) == GRAFT_DIGESTS[build])
        for reader in GRAFT_READERS:
            check(label+reader, diagnostic(notice, build, reader, "isolated", False) == "graft-notice")
        check(label+"legacy file", diagnostic(notice, build, "parents", "enabled", True) == "graft-notice")
        check(label+"empty override", diagnostic(notice, build, "log", "empty", False) == "graft-notice")
        check(label+"absent", diagnostic(b"", build, "log", "isolated", False) == "clean")
        check(label+"failed command", not adequate(dict(good, failed=["fsck"],
                                                        diagnostics={"fsck": "graft-notice"})))
        for reason, data, executable, reader, profile in [
                ("other build", notice, other, "log", "isolated"),
                ("unsupported build", notice, ("linux", "git version 2.56.1\n"), "log", "isolated"),
                ("wrong reader", notice, build, "revision", "isolated"),
                ("no graft input", notice, build, "log", "both"),
                ("no LF", notice[:-1], build, "log", "isolated"),
                ("trailing diagnostic", notice+b"warning: extra\n", build, "log", "isolated"),
                ("repeated", notice*2, build, "log", "isolated"),
                ("truncated", notice[:80], build, "log", "isolated"),
                ("whitespace", notice.replace(b"hint: Support", b"hint:  Support"), build, "log", "isolated"),
                ("advice", notice.replace(b"false", b"true"), build, "log", "isolated"),
                ("unrelated", b"hint: unrelated\n", build, "log", "isolated")]:
            category = diagnostic(data, executable, reader, profile, False)
            check(label+reason, category not in ("clean", "graft-notice")
                  and not adequate(dict(good, diagnostics={reader: category})))
    check("missing all bodies", not adequate(dict(good, all_bodies="rejected")))
    check("incomplete", not adequate(dict(good, inventory="rejected")))
    check("inactive replacement", not replacement_active(good))
    check("inactive graft", not graft_active(good))
    for key in ("GIT_REPLACE_REF_BASE", "GIT_NO_REPLACE_OBJECTS", "GIT_GRAFT_FILE"):
        rejects("inherited "+key, validate_environment, "enabled", dict(environment("enabled")[0], **{key: "1"}))
    return passed


def collect(report, executable):
    inv.deadline = time.monotonic()+STAGE
    inv.streams = report["streams"] = {}
    git = Path(shutil.which(executable)).resolve(strict=True)
    report.update(git=str(git), git_sha512=inv.file_digest(git))
    try:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            meta = root/"metadata"
            meta.mkdir()
            for key, args in [("version", ["--version"]), ("build", ["version", "--build-options"]),
                              ("local", ["rev-parse", "--local-env-vars"])]:
                row = report["commands"][key] = {}
                status, out, err = invoke(report, row, git, meta, "env", args)
                require(not status and not err, key)
                report[key] = out.decode()
            build = (sys.platform, report["version"])
            require(build in (UBUNTU, APPLE), "outside profile")
            for fmt in inv.WIDTH:
                objects, ids = catalog(fmt)
                section = report["formats"][fmt] = dict(objects=objects, ids=ids, cases={})
                section["controls"] = controls(fmt, objects, ids)
                for name, plan in plans(ids):
                    require(name not in section["cases"], "duplicate case")
                    case = section["cases"][name] = dict(plan=plan, admission="reject-unestablished",
                                                          execution="FAIL")
                    try:
                        with tempfile.TemporaryDirectory(dir=root) as tmp:
                            cwd = Path(tmp)/fmt
                            cwd.mkdir()
                            execute(report, git, cwd, objects, name, plan, case, build)
                    except Exception as exc:
                        case.update(execution="FAIL", admission="reject-unestablished", error=repr(exc))
                        print(fmt, name, exc, file=sys.stderr, flush=True)
                        if name == "B":
                            break
                section["summary"] = {field: dict(Counter(c[field] for c in section["cases"].values()))
                                      for field in ("execution", "admission")}
                print(fmt, section["summary"], flush=True)
    finally:
        report["git_final_sha512"] = inv.file_digest(git)
        require(report["git_sha512"] == report["git_final_sha512"], "binary changed")
    for key, rows in report["tables"].items():
        require(inv.digest(json.dumps(rows, sort_keys=True).encode()) == key, "table mismatch")
    for key, data in inv.streams.items():
        require(inv.digest(zlib.decompress(base64.b64decode(data))) == key, "stream mismatch")
    require(all(len(s["cases"]) == 41 and all(c["execution"] == "PASS" for c in s["cases"].values())
                for s in report["formats"].values()), "case failure")
    report["execution"] = "PASS"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--git", default="git")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = dict(schema="object-isolation-v1", requirement="RCT-010", scope="exploratory",
                  backend="files", stage="synthetic physical readers",
                  stream_encoding="sha512 -> base64(zlib(bytes))",
                  limitations=["Exploration only", "Trusted executable, fixed catalog, no OS sandbox",
                               "No general contract for graft environment or arbitrary metadata"],
                  execution="FAIL", started=inv.now(), calls=0, bytes=0, commands={}, tables={}, formats={},
                  profiles={p: dict(environment=e, flags=f) for p in (
                      "enabled", "env", "option", "both", "empty", "isolated", "alternate", "alternate-off")
                      for e, f in [environment(p)]}, repository_environment={"GIT_DIR": "."},
                  stage_seconds=STAGE, process_limit=CAP, stream_limit=inv.LIMIT, evidence_limit=EVIDENCE,
                  timeout=inv.TIMEOUT, address_limit=inv.ADDRESS_LIMIT, file_limit=inv.FILE_LIMIT,
                  temporary_entries=inv.TEMP_ENTRIES, temporary_limit=inv.TEMP_LIMIT,
                  system=platform.system(), machine=platform.machine(), release=platform.release(),
                  python=sys.version, program_sha512=inv.file_digest(Path(__file__)),
                  object_inventory_sha512=inv.file_digest(Path(inv.__file__)))
    try:
        stream = args.output.open("x", encoding="utf8")
    except OSError as exc:
        parser.error(str(exc))
    with stream:
        try:
            if sys.platform == "linux":
                report["distribution"] = platform.freedesktop_os_release()["PRETTY_NAME"]
            collect(report, args.git)
        except Exception as exc:
            report["error"] = repr(exc)
            print(exc, file=sys.stderr)
        report["completed"] = inv.now()
        json.dump(report, stream, sort_keys=True, separators=(",", ":"))
        stream.write("\n")
    print(report["calls"], "calls", report["execution"])
    return int(report["execution"] != "PASS")


if __name__ == "__main__":
    sys.exit(main())
