"""RCT-015. Frozen synthetic storage, ordinary discovery and record-level controls."""
import argparse
import base64
from collections import Counter
from copy import deepcopy
import json
import platform
import re
import sys
import tempfile
import time
from pathlib import Path
import zlib

import execution_capture as cap

iso, inv, physical, require = cap.iso, cap.inv, cap.physical, cap.require
LIMIT = 32 << 20
NAMES = ("indexed", "missing-index", "damaged", "duplicates", "conflict", "observations",
         "absent", "prefix", "closure", "decisions", "empty", "stale")


def canonical(value):
    # JCS subset for fixed ASCII schema keys and strings, booleans and arrays.
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def frame(data):
    return len(data).to_bytes(8, "big")+data


def digest(data):
    return "sha512:"+inv.digest(data)


def domain(name):
    return frame(("git-crypto-migrate/"+name).encode())


def tagged(fmt, oid):
    return fmt+":"+oid


def b64(data):
    return base64.b64encode(data).decode()


def retained(key):
    return inv.payload({"payload_sha512": key})


def snapshot(fmt, objects, tip, sets):
    def sequence(rows):
        return len(rows).to_bytes(8, "big")+b"".join(rows)

    target = frame(bytes.fromhex(tip) if objects else b"")
    main = frame(iso.MAIN.encode())
    direct = main+frame(b"direct")+target+frame(b"")
    head = frame(b"HEAD")+frame(b"symbolic")+target+main
    return (domain("snapshot/v2")+frame(fmt.encode())+
            sequence([frame(bytes.fromhex(o)) for o in sets["roots"]])+
            sequence([direct] if sets["T"] else [])+
            sequence([frame(bytes.fromhex(o))+frame(objects[o]["kind"].encode())+
                      frame(inv.payload(objects[o])) for o in sets["V"]])+head)


def policy(name, binding):
    return dict(id=name, version="1", digest=digest(canonical(binding)))


def commitments(fmt, objects, tip, files, sets, copies, policies):
    def oid(key):
        return tagged(fmt, key)

    def collection(name, rows):
        data = b"".join(canonical(row)+b"\n" for row in rows)
        return dict(count=str(len(rows)), stream=inv.retain(data),
                    digest=digest(domain(name+"/v1")+data))

    raw = snapshot(fmt, objects, tip, sets)
    snap = dict(digest=digest(raw), stream=inv.retain(raw))
    inventory = collection("resolution-inventory", [
        dict(object=oid(k), type=objects[k]["kind"]) for k in sets["L"]])
    rows = [dict(record="HEADER", repository=dict(scheme="fixture", value="rct015-"+fmt),
                 format=fmt, snapshot=snap["digest"], inventory=inventory["digest"],
                 inspection=policy("inspection", policies["inspection"]),
                 ordinary=policy("ordinary", policies["ordinary"]),
                 base_roots=list(map(oid, sets["B"])))]
    for path, raw in sorted(files.items()):
        role = ("PACK" if path.endswith(".pack") else "INDEX" if path.endswith(".idx") else
                "LOOSE" if path.startswith("objects/") else "METADATA")
        rows.append(dict(record="FILE", path=b64(path.encode()), role=role,
                         length=str(len(raw)), digest=digest(raw)))
    for k in sets["L"]:
        obj = objects[k]
        rows.append(dict(record="OBJECT", object=oid(k), type=obj["kind"], length=str(obj["length"]),
                         frame_digest=digest(inv.frame(obj["kind"], inv.payload(obj))),
                         enumerated=k in sets["E"], lookup="FOUND" if k in sets["F"] else "MISSING",
                         base_reachable=k in sets["V0"], reachable=k in sets["V"], copies=copies[k]))
    return dict(snapshot=snap, resolution=inventory, physical=collection("physical-inventory", rows))


def occurrences(files, inspection):
    copies = {k: [] for k in inspection["copies"]}
    for path, raw in sorted(files.items()):
        if path.endswith(".pack"):
            entries = inspection["packs"][path]
            for k, item in entries.items():
                copy = dict(path=b64(path.encode()), offset=str(item["offset"]),
                            length=str(item["span"]), encoding="WHOLE")
                if item["depth"]:
                    copy.update(encoding=item["representation"], base=dict(
                        path=copy["path"], offset=str(entries[item["base"]]["offset"])))
                copies[k].append(copy)
        elif path.startswith("objects/") and not path.endswith(".idx"):
            k = "".join(path.split("/")[1:])
            copies[k].append(dict(path=b64(path.encode()), offset="0", length=str(len(raw)), encoding="LOOSE"))
    require({k: len(v) for k, v in copies.items()} == inspection["copies"], "multiplicity")
    return copies


def reconcile(objects, copies, unknown=False):
    require(not unknown, "unknown storage")
    indexes = [(c["path"], c["offset"]) for group in copies.values() for c in group]
    require(len(indexes) == len(set(indexes)), "duplicate extent")
    require(set(objects) == set(copies) and all(copies.values()), "physical domain")
    return len(indexes)


def decisions(fmt, include=(), exclude=()):
    return sorted([dict(object=tagged(fmt, key), action=action)
                   for action, keys in (("INCLUDE", include), ("EXCLUDE", exclude))
                   for key in keys], key=lambda r: r["object"])


def derive(fmt, objects, tip, inputs):
    logical = set(objects)
    require(inputs["completed"], "incomplete observation")
    enum, found = inputs["enumeration"], inputs["lookup"]
    require(enum == sorted(set(enum)) and found == sorted(set(found)), "order or duplicate")
    require(set(enum) == set(found) <= logical, "discovery mismatch")
    hidden = logical-set(enum)
    require(not hidden or inputs["mode"] == "synthetic", "unexpected absence")
    tips = {tip} if inputs["main"] else set()
    base = set(inputs["base"])
    require(base <= set(enum) and sorted(base) == inputs["base"], "ordinary roots")
    v0 = inv.closure(objects, tips | base)
    required = hidden-v0
    actions = inputs["actions"]
    require(all(set(r) == {"object", "action"} and r["action"] in ("INCLUDE", "EXCLUDE")
                for r in actions), "action schema")
    require([r["object"] for r in actions] == [tagged(fmt, k) for k in sorted(required)], "decision coverage")
    included = {r["object"].split(":")[1] for r in actions if r["action"] == "INCLUDE"}
    excluded = required-included
    final = inv.closure(objects, tips | base | included)
    require(not excluded & final, "excluded prerequisite")
    values = dict(L=logical, E=enum, F=found, D=enum, H=hidden, T=tips, B=base, V0=v0,
                  A=required, I=included, X=excluded, roots=base | included, V=final)
    return {key: sorted(value) for key, value in values.items()}


def verify_sets(objects, copies, result):
    """Independent fixed-point closure and partition checks on recorded sets."""
    s = {k: set(v) for k, v in result.items()}
    require(all(sorted(s[k]) == v for k, v in result.items()), "set ordering")
    require(s["L"] == set(copies) == set(objects), "logical image")
    require(s["E"] == s["F"] == s["D"] <= s["L"], "ordinary equality")
    require(s["H"] == s["L"]-s["D"], "hidden complement")
    require(s["B"] <= s["D"], "base domain")

    def fixed(roots):
        current = roots.copy()
        for _ in range(len(objects)+1):
            require(current <= s["L"], "missing target")
            more = {e["oid"] for x in current for e in objects[x]["structure"]}-current
            if not more:
                return current
            current.update(more)
        raise ValueError("closure bound")

    require(s["V0"] == fixed(s["T"] | s["B"]), "base closure")
    require(s["A"] == s["H"]-s["V0"], "decision domain")
    require(s["I"] | s["X"] == s["A"] and not s["I"] & s["X"], "partition")
    require(s["roots"] == s["B"] | s["I"], "explicit roots")
    require(s["V0"] <= s["V"] <= s["L"] and s["V"] == fixed(s["T"] | s["roots"]), "final closure")
    require(s["X"] == s["H"]-s["V"], "exclusion")


def frozen_files(run):
    return {name.removeprefix(".git/"): retained(key)
            for name, (_, key) in run["source_before"].items() if key}


def approval(bindings, actions):
    projection = dict(bindings=bindings, dispositions=actions)
    return digest(domain("experiment/rct015-approval/v1")+canonical(projection))


def evaluate(section, name, inputs=None, policy_change=False):
    run = section["runs"][name]
    fmt, tip = section["format"], section["tip"]
    objects = {k: section["objects"][k] for k in run["inspection"]["copies"]}
    if inputs is None:
        inputs = run["observations"]
    policies = deepcopy(section["profiles"])
    if policy_change:
        policies["ordinary"]["revision"] = "changed"
    copies = run["copies"]
    reconcile(objects, copies)
    sets = derive(fmt, objects, tip, inputs)
    verify_sets(objects, copies, sets)
    bound = commitments(fmt, objects, tip, frozen_files(run), sets, copies, policies)
    bindings = {k: v["digest"] for k, v in bound.items()}
    return dict(run=name, inputs=inputs, policy_change=policy_change, sets=sets, commitments=bound,
                simulated_approval=approval(bindings, inputs["actions"]))


def discover(fmt, objects, listing, raw):
    ids = sorted(objects)
    listed = []
    for line in listing.splitlines(keepends=True):
        key = line.split(b" ", 1)[0].decode("ascii")
        require(key in objects, "unknown listing")
        item = objects[key]
        require(line == inv.lines([f"{key} {item['kind']} {item['length']}"]), "listing fields")
        listed.append(key)
    rows = physical.responses(fmt, objects, ids, raw, True)
    require(all(r.get("missing") or r["physical"] for r in rows), "lookup identity")
    return dict(mode="live", main=bool(objects), base=[], completed=True, enumeration=listed,
                lookup=[r["requested"] for r in rows if r["physical"]], actions=[]), rows


def source_files(fmt, bare, objects, tip, style):
    if style == "split":
        ids = list(objects)
        files = cap.storage(fmt, {k: objects[k] for k in ids[:-1]}, "loose")
        files.update(cap.pack(fmt, objects, ids[-1:], "whole"))
    else:
        files = cap.storage(fmt, objects, style)
    if not objects:
        return dict(config=iso.config(fmt, bare), HEAD=cap.HEAD)
    return dict(files, config=iso.config(fmt, bare), HEAD=cap.HEAD, **{iso.MAIN: inv.lines([tip])})


def run_fixture(report, section, root, name, bare, style, fault=None):
    fmt, tip = section["format"], section["tip"]
    objects = section["objects"].copy()
    if style == "empty":
        objects.clear()
    if name == "smaller":
        del objects[next(iter(objects))]
    files = source_files(fmt, bare, objects, tip, style)
    run = section["runs"][name] = dict(style=style, bare=bare, fault=fault,
                                     oracle_ids=list(objects), admission="reject", calls=0)
    if fault:
        path = next(k for k in files if k.endswith(".pack"))
        idx = path[:-5]+".idx"
        if fault == "missing index":
            del files[idx]
        elif fault == "orphan index":
            del files[path]
        elif fault == "pack checksum":
            files[path] = files[path][:-1]
        elif fault == "loose native hash":
            x, y = list(objects)[:2]
            files[iso.loose(x)] = files[iso.loose(y)]
        else:
            raise ValueError(fault)
    run["fixture"] = {k: inv.retain(v) for k, v in files.items()}
    with tempfile.TemporaryDirectory(dir=root) as work:
        src, dst = Path(work)/"original", Path(work)/"capture"
        cap.install(src if bare else src/".git", files)
        run["source_before"] = iso.snapshot(src)
        cap.measure(report, report)
        try:
            require(frozen_files(run) == files, "fixture bytes")
            if fault:
                try:
                    cap.inspect_source(src)
                except ValueError as exc:
                    require(str(exc) == fault, "wrong inspection rejection "+str(exc))
                    run.update(inspection_rejection=str(exc), disposition="blocked before Git")
                    return
                raise ValueError("unsupported storage accepted")
            meta, roots, store, inspection, bodies = cap.inspect_source(src)
            require(meta["format"] == fmt and meta["bare"] == bare and roots == ([tip] if objects else []), "fixture layout")
            if style == "split":
                require(set(bodies) == set(objects) and all(
                    bodies[k] == (v["kind"], inv.payload(v)) for k, v in objects.items()), "split catalog")
                require(inspection["copies"] == Counter(objects.keys()) and
                        [list(v) for v in inspection["packs"].values()] == [[list(objects)[-1]]], "split pack")
            else:
                cap.check_storage(style, objects, inspection, bodies)
            copies = occurrences(store, inspection)
            run.update(inspection=inspection, copies=copies, occurrences=reconcile(objects, copies))
            generated = dict(store, config=iso.config(fmt, True), HEAD=cap.PLACEHOLDER)
            cap.install(dst, generated)
            cap.verify_capture(dst, generated)
            cap.measure(report, report)
            run["first"] = len(report["commands"])+1
            require(iso.run(report, dst, ["rev-parse", "--show-object-format"]) == inv.lines([fmt]), "format")
            listing = iso.run(report, dst, physical.ALL)
            raw = iso.run(report, dst, ["cat-file", "--batch"], inv.lines(sorted(bodies)))
            run["calls"] = 3
            run["raw_readers"] = [inv.digest(listing), inv.digest(raw)]
            run["observations"], run["responses"] = discover(fmt, objects, listing, raw)
            run["result"] = evaluate(section, name)
            cap.verify_capture(dst, generated)
        finally:
            run["source_after"] = iso.snapshot(src)
            cap.unchanged(run["source_before"], run["source_after"])


def negative(row, name, reason, test, *args):
    try:
        test(*args)
    except ValueError as exc:
        require(str(exc) == reason, f"{name}: expected {reason}, got {exc}")
        row["rejections"][name] = reason
        return
    raise ValueError("accepted "+name)


def same_copy(a, b):
    require(a == b, "conflicting frames")


def manifest(state, actions, mapped):
    require(actions == state["inputs"]["actions"], "manifest decisions")
    require(sorted(mapped) == state["sets"]["V"], "mapping domain")


def candidates(sets, token, width, region):
    if not re.fullmatch(r"[0-9a-fA-F]{1,%d}" % width, token):
        return dict(token=token, region=region, recognized=False)
    repo = [k for k in sets["L"] if k.startswith(token.lower())]
    scope = sorted(set(repo) & set(sets["V"]))
    status = ("preserve" if not scope else "ambiguous" if len(repo) > 1 else
              "proposal" if region == "message" else "unique diagnostic")
    return dict(token=token, region=region, recognized=True, repository=repo, scope=scope,
                status=status, retained=bool(scope), editable=region == "message" and bool(scope))


def authorize(approved, current):
    require(approved == current["simulated_approval"], "stale authorization")


def historical(recorded, evidence, claim):
    if evidence is None:
        return "INDETERMINATE" if claim else "recorded only"
    return "confirmed fixture census" if evidence == recorded else "contradiction"


def recompute(section, candidate):
    """Record-level gate. Reinspect frozen bytes, leaving Git observations fixed."""
    run = section["runs"][candidate["run"]]
    files = {p: b for p, b in frozen_files(run).items() if p.startswith("objects/")}
    for path in files:
        if path.endswith(".pack"):
            require(path[:-5]+".idx" in files, "missing index")
    evidence, bodies = cap.inspect_store(section["format"], files)
    require(evidence == run["inspection"] and occurrences(files, evidence) == run["copies"],
            "changed inspection")
    for key, (kind, data) in bodies.items():
        obj = section["objects"][key]
        require(kind == obj["kind"] and inv.payload(obj) == data, "changed bytes")
    return evaluate(section, candidate["run"], candidate["inputs"], candidate["policy_change"])


def mutations(section, row, states):
    """Compare unsigned experimental projections, never real signing infrastructure."""
    original = section["runs"]["whole"]["result"]
    lookup = original["inputs"]
    states["profile"] = evaluate(section, "whole", policy_change=True)
    states["scope"] = evaluate(section, "whole", dict(lookup, main=False))
    states["base"] = original
    for name in ("added-copy", "repack", "smaller"):
        states[name] = section["runs"][name]["result"]
    # HEADER binds both other digests, so changes can cascade into physical.
    variants = [
        ("added-copy", "base", "added-copy", ["physical"]),
        ("repack", "base", "repack", ["physical"]),
        ("resolution", "smaller", "base", ["physical", "resolution"]),
        ("scope", "base", "scope", ["physical", "snapshot"]),
        ("access-policy", "base", "profile", ["physical"]),
        ("discovery", "base", "parent", ["physical"]),
        ("exclude", "base", "exclude", ["physical"]),
        ("action", "exclude", "include", ["physical", "snapshot"]),
    ]
    for label, old, new, expected in variants:
        approved, candidate = states[old], states[new]
        changed = sorted(k for k, v in approved["commitments"].items() if v != candidate["commitments"][k])
        require(changed == expected, "boundary "+label)
        item = row["mutations"][label] = dict(old=old, new=new, changed=changed, gates={})
        for gate in ("validate", "execute"):
            # Fresh calculation from the frozen inspection and observation records.
            current = recompute(section, candidate)
            require(current == candidate, "recomputation")
            authorize(candidate["simulated_approval"], current)
            negative(row, gate+" "+label, "stale authorization", authorize,
                     approved["simulated_approval"], current)
            item["gates"][gate] = "reject"
    row["mutations"]["index-loss"] = dict(old="split", new="without-index", gates={})
    for gate in ("validate", "execute"):
        negative(row, gate+" index-loss", "missing index", recompute, section, dict(run="without-index"))
        # Isolate each projection field from legitimate cross-commitment cascades.
        for field, other in [("physical", "repack"), ("resolution", "smaller"),
                             ("snapshot", "scope"), ("actions", "exclude")]:
            digests = {k: v["digest"] for k, v in original["commitments"].items()}
            actions = []
            if field == "actions":
                actions = states[other]["inputs"]["actions"]
            else:
                digests[field] = states[other]["commitments"][field]["digest"]
            negative(row, gate+" isolated "+field, "stale authorization", authorize,
                     original["simulated_approval"], dict(simulated_approval=approval(digests, actions)))
        row["mutations"]["index-loss"]["gates"][gate] = "reject before commitment"
    census = section["runs"]["whole"]["source_before"]
    row["historical"] = [
        historical(census, None, False), historical(census, None, True),
        historical(census, section["runs"]["whole"]["source_after"], True),
        historical(census, section["runs"]["added-copy"]["source_before"], True)]
    require(row["historical"] == ["recorded only", "INDETERMINATE", "confirmed fixture census",
                                   "contradiction"], "claim boundary")


def matrix(section):
    fmt, objects, tip = section["format"], section["objects"], section["tip"]
    runs = section["runs"]
    rows = {name: dict(priority=1 if i < 6 else 2 if i < 11 else 3, rejections={})
            for i, name in enumerate(NAMES)}
    for key, names in {
        "indexed": ["whole", "multi"], "missing-index": ["split", "without-index"],
        "damaged": ["orphan", "truncated"], "duplicates": ["duplicate", "overlap", "unindexed-copy"],
        "conflict": ["wrong-path"], "observations": ["loose", "ofs", "ref", "mixed", "empty"],
        "stale": ["added-copy", "repack", "smaller"]}.items():
        rows[key]["fixtures"] = names
    for key in ("missing-index", "damaged", "duplicates", "conflict"):
        for name in rows[key]["fixtures"]:
            if runs[name]["fault"]:
                require(runs[name]["calls"] == 0 and "result" not in runs[name], "inspection bypass")
    for old, new in [("split", "without-index"), ("duplicate", "unindexed-copy")]:
        intact = runs[old]["fixture"]
        require({k: v for k, v in intact.items() if not k.endswith(".idx")} == runs[new]["fixture"],
                "withheld index")
    live = runs["whole"]
    observed = live["observations"]
    ids = sorted(objects)
    x = section["order"][0]
    parent = objects[tip]["edges"][1]
    tree = objects[tip]["edges"][0]
    sets = live["result"]["sets"]
    for run in runs.values():
        if "result" in run:
            require(run["result"]["sets"]["D"] == sorted(run["inspection"]["copies"]), "live reconciliation")
    require(x not in sets["V"] and parent in sets["V"], "reachability control")
    row = rows["indexed"]
    negative(row, "extra ID", "physical domain", reconcile, dict(objects, extra={}), live["copies"])
    negative(row, "missing ID", "physical domain", reconcile, {k:v for k,v in objects.items() if k != x},
             live["copies"])
    negative(row, "unresolved", "unknown storage", reconcile, objects, live["copies"], True)
    bad = deepcopy(live["copies"])
    bad[x] = []
    negative(row, "missing copy", "physical domain", reconcile, objects, bad)
    bad[x] = bad[parent]
    negative(row, "aliased occurrence", "duplicate extent", reconcile, objects, bad)
    for field, reason in [("L", "logical image"), ("D", "ordinary equality"),
                          ("H", "hidden complement"), ("V0", "base closure"),
                          ("A", "decision domain"), ("X", "partition"),
                          ("roots", "explicit roots"), ("V", "final closure")]:
        corrupt = dict(sets, **{field: sorted(set(sets[field]) ^ {x})})
        negative(row, field, reason, verify_sets, objects, live["copies"], corrupt)
    broken = deepcopy(objects)
    broken[tip]["structure"][0]["oid"] = "0"*inv.WIDTH[fmt]
    negative(row, "missing native target", "missing target", verify_sets, broken, live["copies"], sets)
    a, b = [inv.frame("blob", inv.payload(objects[k])) for k in section["order"][:2]]
    same_copy(a, a)
    negative(rows["conflict"], "injected equal ID", "conflicting frames", same_copy, a, b)
    short = sorted(set(ids)-{x})
    for label, change, reason in [
        ("listing omitted", dict(enumeration=short), "discovery mismatch"),
        ("lookup omitted", dict(lookup=short), "discovery mismatch"),
        ("both omitted", dict(lookup=short, enumeration=short), "unexpected absence"),
        ("duplicate listing", dict(enumeration=ids+ids[-1:]), "order or duplicate"),
        ("partial output", dict(completed=False, enumeration=short), "incomplete observation"),
        ("timeout", dict(completed=False), "incomplete observation")]:
        negative(rows["observations"], label, reason, derive, fmt, objects, tip, dict(observed, **change))

    listing, raw = [retained(k) for k in live["raw_readers"]]
    negative(rows["observations"], "truncated lookup", "truncated payload", discover,
             fmt, objects, listing, raw[:-1])
    negative(rows["observations"], "truncated listing", "listing fields", discover,
             fmt, objects, listing[:-1], raw)
    states = {}

    def synthetic(label, hidden, main=True, base=(), include=(), exclude=()):
        visible = sorted(set(ids)-set(hidden))
        inputs = dict(mode="synthetic", main=main, base=sorted(base), completed=True,
                      enumeration=visible, lookup=visible, actions=decisions(fmt, include, exclude))
        states[label] = evaluate(section, "whole", inputs)
        return states[label]

    excluded = synthetic("exclude", [x], exclude=[x])
    included = synthetic("include", [x], include=[x])
    required = synthetic("parent", [parent])
    rows["absent"].update(states=["exclude", "include", "parent"], hidden_blob=x, required_parent=parent)
    negative(rows["absent"], "exclude required", "decision coverage", derive, fmt, objects, tip,
             dict(required["inputs"], actions=decisions(fmt, exclude=[parent])))
    negative(rows["absent"], "hidden ordinary root", "ordinary roots", derive, fmt, objects, tip,
             dict(required["inputs"], base=[parent]))
    smaller = runs["smaller"]["result"]["sets"]
    after = excluded["sets"]
    require(smaller["V"] == after["V"] and set(after["L"])-set(smaller["L"]) == {x}, "same scope")
    key = x[0].upper()
    scoped = next(k for k in after["V"] if k.startswith(x[0]))
    require(excluded["commitments"]["snapshot"] == runs["smaller"]["result"]["commitments"]["snapshot"],
            "prefix scope changed")
    require(excluded["commitments"]["resolution"] == live["result"]["commitments"]["resolution"],
            "exclusion narrowed inventory")
    rows["prefix"].update(states=["smaller", "exclude"], comparisons=[])
    for region in ("message", "content"):
        mixed = scoped[:len(x)//2].upper()+scoped[len(x)//2:]
        require(mixed != scoped and mixed != scoped.upper(), "mixed case fixture")
        for token in (key, mixed, x.upper(), x+"0"):
            pre, post = [candidates(s, token, len(x), region) for s in (smaller, after)]
            rows["prefix"]["comparisons"].append(dict(before=pre, after=post))
            if token == key:
                require(pre["repository"] == [scoped] and post["scope"] == [scoped] and
                        post["repository"] == sorted([x, scoped]) and post["status"] == "ambiguous",
                        "ambiguity")
            elif token == x.upper():
                require(post["repository"] == [x] and not post["retained"] and
                        post["status"] == "preserve", "excluded full")
            elif token == mixed:
                require(post["scope"] == post["repository"] == [scoped] and
                        post["editable"] == (region == "message"), "unique full")
            else:
                require(not post["recognized"], "over-width")
    pair = synthetic("pair", [tip, parent], False, [tree], [tip, parent])
    revised = synthetic("revised", [tip, parent], True)
    require(pair["sets"]["V"] == revised["sets"]["V"] == sets["V"], "shared closure")
    row = rows["closure"]
    negative(row, "changed selection", "stale authorization", authorize, pair["simulated_approval"], revised)
    row["states"] = ["pair", "revised"]
    for label, action, reason in [
        ("intersection", decisions(fmt, [tip], [parent]), "excluded prerequisite"),
        ("implicit", decisions(fmt, [tip]), "decision coverage")]:
        negative(row, label, reason, derive, fmt, objects, tip, dict(pair["inputs"], actions=action))
    negative(row, "surplus", "decision coverage", derive, fmt, objects, tip,
             dict(revised["inputs"], actions=pair["inputs"]["actions"]))
    row = rows["decisions"]
    row["states"] = ["exclude", "include"]
    good = excluded["inputs"]["actions"]
    for label, actions in [
        ("missing", []), ("duplicate", good*2), ("contradictory", good+included["inputs"]["actions"]),
        ("unknown", decisions(fmt, ["0"*len(x)])), ("wildcard", decisions(fmt, ["*"])),
        ("collective", [dict(members=[x], action="INCLUDE")]), ("invalid", [dict(good[0], action="DEFAULT")])]:
        negative(row, label, "action schema" if label in ("collective", "invalid") else "decision coverage",
                 derive, fmt, objects, tip, dict(excluded["inputs"], actions=actions))
    for accepted in states.values():
        manifest(accepted, accepted["inputs"]["actions"], accepted["sets"]["V"])
    negative(row, "omitted inclusion", "mapping domain", manifest, included,
             included["inputs"]["actions"], after["V"])
    negative(row, "excluded mapping", "mapping domain", manifest, excluded, good, after["V"]+[x])
    negative(row, "altered manifest", "manifest decisions", manifest, excluded, [], after["V"])
    empty = synthetic("none", [x], False, exclude=[x])
    expanded = synthetic("one", [x], False, include=[x])
    require(not empty["sets"]["V"] and expanded["sets"]["V"] == [x], "empty scope")
    rows["empty"]["states"] = ["none", "one"]
    negative(rows["empty"], "missing empty decision", "decision coverage", derive, fmt, objects, tip,
             dict(empty["inputs"], actions=[]))
    rows["stale"]["mutations"] = {}
    mutations(section, rows["stale"], states)
    return dict(rows=rows, states=states, mode="synthetic record controls only", admission="reject")


# Each row uses the same layout for all its controlled variants.
FIXTURES = (
    (1, "whole", "whole", None), (1, "multi", "multi", None),
    (2, "split", "split", None), (2, "without-index", "split", "missing index"),
    (3, "orphan", "whole", "orphan index"), (3, "truncated", "whole", "pack checksum"),
    (4, "duplicate", "duplicate", None), (4, "overlap", "overlap", None),
    (4, "unindexed-copy", "duplicate", "missing index"),
    (5, "wrong-path", "duplicate", "loose native hash"),
    (6, "loose", "loose", None), (6, "ofs", "ofs", None), (6, "ref", "ref", None),
    (6, "mixed", "mixed", None), (6, "empty", "empty", None),
    (12, "added-copy", "duplicate", None), (12, "repack", "ofs", None),
    (12, "smaller", "whole", None))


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
        for fmt in inv.WIDTH:
            objects, tip = cap.oracle(fmt)
            section = report["formats"][fmt] = dict(format=fmt, tip=tip, objects=objects,
                order=list(objects), runs={}, execution="FAIL", admission="reject",
                profiles=dict(inspection=dict(modules=report["modules"], grammar="execution-capture-v1"),
                              ordinary=dict(git=iso.IDENTITY, revision="baseline", environment=iso.BASE,
                                            commands=[physical.ALL, ["cat-file", "--batch"]])))
            for i, name, style, fault in FIXTURES:
                # Bind priority 3 to the baseline layout so only the intended evidence changes.
                bare = (i == 12 or i % 2 == 1) == (fmt == "sha1")
                run_fixture(report, section, root, name, bare, style, fault)
                require(time.monotonic() < inv.deadline, "stage")
            section["controls"] = matrix(section)
            section["execution"] = "PASS"
            require(len(canonical(report)) < LIMIT, "evidence budget")
    report["git_final_sha512"] = inv.file_digest(iso.GIT)
    require(report["git_final_sha512"] == iso.IDENTITY, "identity")
    for row in report["commands"]:
        iso.validate_candidate(row)
        require(not row["writable"], "write grant")
    for key in inv.streams:
        require(inv.digest(retained(key)) == key, "stream")
    require(time.monotonic() <= inv.deadline, "stage")
    report.update(execution="PASS", isolation="partial", attempts="no fatal candidate trap observed",
                  qualification="unestablished", resource_limit_failures=[])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--git", choices=[str(iso.GIT)], default=str(iso.GIT))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        out = args.output.open("xb")
    except OSError as exc:
        parser.error(str(exc))
    with out:
        report = dict(schema="physical-inventory-experiment-v1", started=inv.now(), requirement="RCT-015",
                      scope="exploratory", git=args.git, system=sys.platform, release=platform.release(),
                      machine=platform.machine(), python=sys.version, execution="FAIL", admission="reject",
                      isolation="unestablished", probes={}, commands=[], bytes=0, streams={}, formats={},
                      deny_syscalls=iso.DENY, runtime_reads=[*iso.LIBS, "/dev/null", "/dev/urandom"],
                      limitations=["No complete attempt trace", "Fixture grammar only", "No signatures",
                                   "No aggregate kernel storage quota or hard cleanup deadline"],
                      limits=dict(seconds=iso.STAGE, calls=iso.CAP, timeout=inv.TIMEOUT, cleanup_seconds=2,
                                  streams=iso.BUDGET, evidence=LIMIT, stream=inv.LIMIT, file=inv.FILE_LIMIT,
                                  address=inv.ADDRESS_LIMIT, entries=inv.TEMP_ENTRIES, temp=inv.TEMP_LIMIT))
        try:
            report["modules"] = {p.name: inv.file_digest(p) for p in map(
                Path, (__file__, cap.__file__, iso.__file__, physical.__file__, inv.__file__))}
            collect(report)
        except Exception as exc:
            report.update(error=repr(exc), failure="infrastructure or unexpected measurement")
            print(exc, file=sys.stderr)
        report.update(completed=inv.now(), calls=len(report["commands"]))
        data = canonical(report)+b"\n"
        if len(data) > LIMIT:
            report.update(execution="FAIL", error="evidence limit")
            data = canonical(dict(schema=report["schema"], execution="FAIL", admission="reject",
                                  error=report["error"])) + b"\n"
        out.write(data)
    print(report["calls"], "Git calls", report["execution"], report["admission"])
    return int(report["execution"] != "PASS")


if __name__ == "__main__":
    sys.exit(main())
