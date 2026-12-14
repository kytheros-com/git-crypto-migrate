"""RCT-007 follow-up on Unicode symbolic targets across loose and packed storage."""

import argparse
import base64
import json
import os
from pathlib import Path
import platform
import resource
import shutil
import sys
import tempfile
import time
import zlib

sys.dont_write_bytecode = True
import reference_representation as base
from reference_representation import require
import reference_unicode as prior
from reference_unicode import CASE, NAMES, PRE, filesystem_control, packed_tips


ALIASES = (base.ALIAS+b"0", base.ALIAS+b"1")
ORDERS = {"C02-0": NAMES, "C02-1": NAMES[::-1]}
WARNING = b"warning: ignoring dangling symref "


def lost_alias(name, order, target, pruned, tips, paths, commit, before, unchanged):
    """Only the second alias in the demonstrated transition qualifies."""
    return (pruned and unchanged and name == ALIASES[1] and target == order[1]
            and target not in paths and tips == {order[0]: commit}
            and before == "filesystem alias")


def revision(response, name, endpoint, dangling):
    """Accept only the observed negative tuple, gated by physical evidence."""
    status, out, err = response
    if err:
        require(dangling and endpoint is None and name == ALIASES[1]
                and response == (1, b"", WARNING+name+b"\n"), "unexpected rev-parse diagnostic")
        return "dangling warning"
    if endpoint is None:
        require((status, out) == (1, b""), "unexpected lookup for absent endpoint")
        return "missing"
    require((status, out) == (0, endpoint+b"\n"), "wrong native endpoint")
    return endpoint.decode("ascii")


APPLE = "git version 2.50.1 (Apple Git-155)\n"
ARCHIVE_SHA512 = ("f183e5a71e8b6d27298ff846b5166ca243a25a9fcfd98de451aae6b27bb2948c"
                  "4dc928ff01a30844ac8da2d20bac670eb7c32516dc4110643a4646de69090883")


def read_pair(name, rev, show, *, direct, paths, tips, targets, observed, commit,
              pruned, config, setting, apple, dangling=False):
    """Validate the two byte tuples separately. Only rev-parse can supply an ID."""
    lookup = targets.get(name, name)
    entry = paths.get(lookup)
    endpoint = direct[entry] if entry is not None else tips.get(lookup)
    value = revision(rev, name, endpoint, dangling)
    result = dict(revision=value, revision_status=rev[0],
                  resolved=rev[1][:-1].decode("ascii") if rev[0] == 0 else None,
                  show_status=None, verified=None, reader_disagreement=None)
    if show is None:
        # Only the pinned archive ends here. No verification was attempted.
        require(value == "dangling warning", "missing archived show-ref")
        return result
    require(show in ((0, b"", b""), (1, b"", b"")), "unexpected show-ref response")
    result.update(show_status=show[0], verified=show[0] == 0,
                  reader_disagreement=rev[0] != show[0])
    if result["reader_disagreement"]:
        require(apple and setting in ("default", "true")
                and config.get(PRE) is True and config.get(CASE) is True
                and name == NAMES[1] and name not in targets
                and pruned and not direct and not paths and tips == {NAMES[0]: commit}
                and name not in observed and observed.get(NAMES[0]) == (commit, "commit")
                and set(targets) in ({ALIASES[0]}, set(ALIASES))
                and all(t == NAMES[0] for t in targets.values())
                and rev == (1, b"", b"") and show == (0, b"", b""),
                "unestablished reader disagreement")
        result["classification"] = "packed decomposed spelling verified without resolution"
    return result


def disagreement_tests():
    rejected = []
    for fmt in base.WIDTH:
        _, ids = base.catalog(fmt)
        c, p = ids["C"].encode(), ids["P"].encode()
        n, d = NAMES
        ctx = dict(name=d, rev=(1, b"", b""), show=(0, b"", b""), direct={}, paths={},
                   tips={n: c}, targets=dict.fromkeys(ALIASES, n), commit=c, pruned=True,
                   config={PRE: True, CASE: True}, setting="default", apple=True,
                   observed={k: (c, "commit") for k in (n, *ALIASES)})
        for setting in ("default", "true"):
            q = read_pair(**dict(ctx, setting=setting))
            require(q["reader_disagreement"] and q["resolved"] is None and q["verified"],
                    "disagreement positive control")
        require(not read_pair(**dict(ctx, show=(1, b"", b"")))["reader_disagreement"],
                "ordinary exact absence")
        changes = {
            "retained": dict(pruned=False), "loose": dict(direct={n: c}),
            "accessible": dict(direct={n: c}, paths={d: n}),
            "wrong packed name": dict(tips={d: c}), "extra tip": dict(tips={n: c, d: p}),
            "missing tip": dict(tips={}), "packed P": dict(tips={n: p}),
            "enumerated P": dict(observed={n: (p, "commit")}),
            "enumerated requested": dict(observed={n: (c, "commit"), d: (c, "commit")}),
            "other target": dict(targets={ALIASES[0]: d}),
            "wrong name": dict(name=ALIASES[0]), "different profile": dict(apple=False),
            "explicit false": dict(setting="false"), "unset": dict(config={}),
            "false": dict(config={PRE: False, CASE: True}),
            "ignoreCase": dict(config={PRE: True, CASE: False}),
            "rev stderr": dict(rev=(1, b"", b"warning\n")),
            "rev stdout": dict(rev=(1, b"\n", b"")), "rev status": dict(rev=(128, b"", b"")),
            "invented C": dict(rev=(0, c+b"\n", b"")), "wrong ID": dict(rev=(0, p+b"\n", b"")),
            "no LF": dict(rev=(0, c, b"")), "show stdout": dict(show=(0, c+b"\n", b"")),
            "show stderr": dict(show=(0, b"", b"warning\n")), "show status": dict(show=(2, b"", b"")),
            "missing show": dict(show=None),
        }
        for label, change in changes.items():
            try:
                read_pair(**dict(ctx, **change))
            except ValueError:
                rejected.append(fmt+" "+label)
            else:
                raise ValueError(label)
    return rejected


def response_tests():
    name = ALIASES[1]
    warning = WARNING+name+b"\n"
    valid = (1, b"", warning)
    require(revision(valid, name, None, True) == "dangling warning", "warning control")
    failures = {
        "exact target present": (valid, b"a"*40, False),
        "unestablished absence": (valid, None, False),
        "wrong name": ((1, b"", WARNING+ALIASES[0]+b"\n"), None, True),
        "wrong status": ((128, b"", warning), None, True),
        "unexpected stdout": ((1, b"\n", warning), None, True),
        "missing LF": ((1, b"", warning[:-1]), None, True),
        "extra diagnostic": ((1, b"", warning+b"warning: other\n"), None, True),
        "wrong commit": ((0, b"b"*40+b"\n", b""), b"a"*40, False),
        "truncated": ((0, b"a"*40, b""), b"a"*40, False),
        "quiet missing existing": ((1, b"", b""), b"a"*40, False),
    }
    for label, (response, endpoint, dangling) in failures.items():
        try:
            revision(response, name, endpoint, dangling)
        except ValueError:
            continue
        raise ValueError(label)
    context = dict(name=name, order=NAMES, target=NAMES[1], pruned=True,
                   tips={NAMES[0]: b"C"}, paths={}, commit=b"C",
                   before="filesystem alias", unchanged=True)
    require(lost_alias(**context), "physical positive control")
    changes = dict(name=ALIASES[0], target=NAMES[0], pruned=False, tips={NAMES[1]: b"C"},
                   paths={NAMES[1]: NAMES[0]}, commit=b"P", before="exact vertex", unchanged=False)
    for key, value in changes.items():
        require(not lost_alias(**{**context, key: value}), "guard "+key)
    return list(failures)+["guard "+key for key in changes]


def loose_paths(cwd, direct):
    """Relate pathname access to actual directory entries using file identity."""
    found = {}
    root = os.fsencode(cwd)
    for name in NAMES:
        path = os.path.join(root, name)
        try:
            with open(path, "rb") as stream:
                entry = os.fstat(stream.fileno())
                data = stream.read(128)
        except FileNotFoundError:
            continue
        matches = [n for n in direct if os.path.samestat(entry, os.stat(os.path.join(root, n)))]
        require(len(matches) == 1 and data == base.line(direct[matches[0]]), "unaccounted loose lookup")
        found[name] = matches[0]
    return found


def symbolic(response, target):
    if target is None:
        require(response == (1, b"", b""), "unexpected symbolic response")
        return None
    require(response == (0, target+b"\n", b""), "unexpected symbolic target or diagnostic")
    return target.hex()


def trial(git, cwd, modern, section, ids, setting, order, result, retain_loose, apple):
    fmt = cwd.name
    commands = result["commands"] = []
    intended = {}
    aliases = {}
    snapshots = result["snapshots"] = {}
    writers = result["writers"] = []

    def run(*args, data=b""):
        row = {}
        commands.append(row)
        return base.invoke(row, git, cwd, list(args), data)

    def clean(*args, data=b""):
        code, out, err = run(*args, data=data)
        require(code == 0 and not err, repr(args))
        return out

    def settings():
        values = {}
        for key in (PRE, CASE):
            code, out, err = run("config", "--type=bool", "--get", key)
            require(not err and (code, out) in ((1, b""), (0, b"true\n"), (0, b"false\n")),
                    "invalid config response")
            values[key] = None if code else out == b"true\n"
        return values

    def write(name, target):
        symbolic = name in aliases
        args = ("symbolic-ref", name, target) if symbolic else ("update-ref", "--no-deref", name, target)
        code, out, err = run(*args)
        require((code, out, err) == (0, b"", b""), "unestablished writer response")
        arg = commands[-1]["argv_hex"][-1 if symbolic else -2]
        wanted = target if symbolic else name
        writers.append(dict(command=len(commands)-1, symbolic=symbolic, requested=wanted.hex(),
                            argv=arg, exact=arg == wanted.hex(), accepted=code == 0))

    def observe(label):
        packing = label in ("retained", "pruned")
        pruned = label == "pruned"
        snap = snapshots[label] = dict(command_start=len(commands))
        loose = {b"refs/"+k: v for k, v in base.entries(cwd/"refs").items()}
        expected_files = {n: base.line(t) for n, t in aliases.items()}
        if not pruned:
            expected_files.update({n: base.line(v) for n, v in intended.items()})
        snap.update(loose=base.hexmap(loose), expected_loose=base.hexmap(expected_files))
        path = cwd/"packed-refs"
        require(path.exists() == packing, "packed file presence")
        tips = {}
        if packing:
            require(path.stat().st_size <= 8192, "packed file budget")
            raw = path.read_bytes()
            snap["packed_hex"] = raw.hex()
            tips = packed_tips(raw, intended.values())
        snap["packed"] = {n.hex(): oid.decode() for n, oid in tips.items()}
        snap["expected_packed"] = {n.hex(): oid.decode() for n, oid in intended.items()} if packing else {}
        direct = {n: data[:-1] for n, data in loose.items() if n in NAMES}
        require(set(loose) == set(direct) | set(aliases), "unexpected loose inventory")
        paths = loose_paths(cwd, direct)
        snap["path_to_entry"] = base.hexmap(paths)
        targets = {}
        for alias in aliases:
            data = loose[alias]
            require(data in [base.line(n) for n in NAMES], "invalid physical symbolic target")
            targets[alias] = data[5:-1]
        snap.update(targets=base.hexmap(targets), expected_targets=base.hexmap(aliases))
        checks = snap["checks"] = dict(loose=loose == expected_files, targets=targets == aliases,
                                       packed=snap["packed"] == snap["expected_packed"])
        if packing:
            before = snapshots["symbolic"]
            checks["symbolic_bytes_unchanged"] = all(
                loose[a].hex() == before["loose"][a.hex()] for a in aliases)
            snap["changed_targets"] = [a.hex() for a in aliases
                                       if loose[a].hex() != before["loose"][a.hex()]]
        expected = {n: (oid, "commit") for n, oid in intended.items()}
        expected.update({a: expected[t] for a, t in aliases.items()})
        snap["expected"] = base.endpoints(expected)

        # Gather all raw responses before assessing any one reader.
        enum = run("for-each-ref", base.FIELDS)
        responses = {}
        indexes = snap["reader_commands"] = {}
        for name in (*NAMES, *ALIASES):
            indexes[name.hex()] = dict(zip(("nonrecursive", "recursive", "revision", "verification"),
                                           range(len(commands), len(commands)+4)))
            responses[name] = (
                run("symbolic-ref", "-q", "--no-recurse", name),
                run("symbolic-ref", "-q", "--recurse", name),
                run("rev-parse", "--verify", "--quiet", "--end-of-options", name),
                run("show-ref", "--verify", "--quiet", name))
        snap["command_end_exclusive"] = len(commands)
        require(enum[0] == 0 and not enum[2], "enumeration status or diagnostics")
        observed = base.inventory(enum[1], base.WIDTH[fmt])
        snap["enumerated"] = base.endpoints(observed)
        snap["omitted_symbolic"] = sorted(a.hex() for a in aliases if a not in observed)
        checks["enumeration"] = observed == expected

        # Constrain physical alternatives to a known single-file collision or
        # the exact graph. The second successful direct write carries C.
        physical = {**tips, **direct}
        collapsed = len(physical) == 1
        if collapsed:
            survivor, oid = next(iter(physical.items()))
            require(survivor in NAMES and oid == intended[order[len(intended)-1]],
                    "unexpected surviving commit")
            if len(intended) == 2:
                require(set(snapshots["direct"]["path_to_entry"]) == {n.hex() for n in NAMES},
                        "unestablished collision")
        else:
            require(physical == intended, "unaccounted physical tips")
        require(all(loose[n] == base.line(oid) for n, oid in direct.items()), "loose framing")
        require(direct == ({} if pruned else physical) and tips == (physical if packing else {}),
                "unexpected packing transition")
        if packing:
            require(snapshots["symbolic"]["physical_tips"] == snap["packed"],
                    "packing changed direct tips")
        snap["physical_tips"] = {n.hex(): oid.decode() for n, oid in physical.items()}
        require((cwd/"HEAD").read_bytes() == base.line(base.MAIN), "HEAD changed")
        precompose = result["effective"][PRE] is True
        for a, t in targets.items():
            require(t == aliases[a] or (precompose and t == NAMES[0]), "unestablished target change")
        snap["normalized_targets"] = [a.hex() for a in targets if targets[a] != aliases[a]]

        queries = snap["queries"] = {}
        for name, (single, recursive, rev, show) in responses.items():
            target = targets.get(name)
            lookup = target or name
            entry = paths.get(lookup, lookup)
            endpoint = physical.get(entry)
            state = "exact vertex" if lookup in physical else "exact name absent"
            if entry != lookup:
                state = "filesystem alias"
            if target and endpoint is None:
                state = "unresolved symbolic target"
            dangling = pruned and lost_alias(
                name, order, target, pruned, tips, paths, intended[order[1]],
                snapshots["symbolic"]["queries"][name.hex()]["state"],
                checks["symbolic_bytes_unchanged"])
            q = queries[name.hex()] = dict(state=state, physical_target=target.hex() if target else None,
                                           exact_vertex=name in physical or name in targets,
                                           exact_lookup_name=lookup in physical,
                                           expected_endpoint=expected[name][0].decode() if name in expected else None)
            q.update(enumerated=name in observed, enumerated_oid=observed[name][0].decode()
                     if name in observed else None, loose_path=name in paths or name in targets,
                     lookup_path=lookup in paths, lookup_entry=paths[lookup].hex() if lookup in paths else None)
            q.update(read_pair(name, rev, show, direct=direct, paths=paths, tips=tips,
                               targets=targets, observed=observed, commit=ids["C"].encode(),
                               pruned=pruned, config=result["effective"], setting=setting,
                               apple=apple, dangling=dangling))
            q["nonrecursive"] = symbolic(single, target)
            # Recursive output for a dangling target was never collected in v1.
            q["recursive"] = symbolic(recursive, None if dangling and recursive[0] == 1 else target)
            q["exact"] = (not q["reader_disagreement"] and target == aliases.get(name)
                          and q["resolved"] == q["expected_endpoint"]
                          and state in ("exact vertex", "exact name absent"))
            if name in observed:
                require(endpoint is not None and observed[name] == (endpoint, "commit"),
                        "unexpected enumeration endpoint")
        require(set(observed) <= set(physical) | set(aliases), "unknown enumeration name")
        checks["queries"] = all(q["exact"] for q in queries.values())
        snap["reader_disagreements"] = [n for n, q in queries.items() if q["reader_disagreement"]]
        require(set(observed) == set(physical) | {a for a in aliases
                if queries[a.hex()]["state"] != "unresolved symbolic target"}, "unestablished omission")

    require(not clean("init", "-q", "--bare", "--template=", "--initial-branch=main",
                      "--object-format="+fmt, *(["--ref-format=files"] if modern else [])), "init")
    initial = result["initialized"] = settings()
    wanted = dict(initial)
    if setting != "default":
        require(not clean("config", "--local", PRE, setting), "config write")
        wanted[PRE] = setting == "true"
    result["effective"] = settings()
    require(result["effective"] == wanted, "configuration mismatch")
    if modern:
        require(clean("rev-parse", "--show-ref-format") == b"files\n", "backend")
    require(clean("rev-parse", "--show-object-format") == fmt.encode()+b"\n", "object format")
    objects = section["objects"]
    for oid, obj in objects.items():
        require(clean("hash-object", "-w", "--stdin", "-t", obj["kind"],
                      data=base.payload(obj)) == oid.encode()+b"\n", "object write")
    data = b"".join(oid.encode()+b"\n" for oid in objects)
    raw = clean("cat-file", "--batch", data=data)
    base.batch(fmt, objects, list(objects), raw, commands[-1])
    for name in NAMES:
        require(base.admitted(name, "commit") and not clean("check-ref-format", name), "grammar")
    for i, name in enumerate(order):
        intended[name] = ids[("P", "C")[i]].encode()
        write(name, intended[name])
        observe(("first", "direct")[i])
    for alias, name in zip(ALIASES, order):
        aliases[alias] = name
        write(alias, name)
    observe("symbolic")
    if retain_loose:
        require(not clean("pack-refs", "--all", "--no-prune"), "retained pack output")
        observe("retained")
    require(not clean("pack-refs", "--all"), "pruned pack output")
    observe("pruned")
    exact = (all(w["exact"] and w["accepted"] for w in writers)
             and all(all(s["checks"].values()) for s in snapshots.values()))
    result.update(execution="PASS", candidate="exact" if exact else "blocked")


def replay_scenario(archive, streams, fmt, ids, key, scenario, summary):
    """Replay only recorded calls. Do not synthesize missing readers or inode probes."""
    setting, fixture = key.split("/")
    order = prior.ORDERS[fixture]
    rows = scenario["commands"]
    snapshots = scenario["snapshots"]
    commit = ids["C"].encode()
    counts = summary["commands"]

    def response(index, *args):
        row = rows[index]
        require([bytes.fromhex(x) for x in row["argv_hex"]] == [b"/usr/bin/git", *args],
                "archived reader arguments")
        require(streams[row["stdin"]] == b"", "archived input")
        for field in ("stdout", "stderr"):
            require(row[field] == row[field+"_sha512"]
                    and len(streams[row[field]]) == row[field+"_length"], "archived stream")
        counts[args[0].decode()] += 1
        return row["observed_status"], streams[row["stdout"]], streams[row["stderr"]]

    config = {}
    for start in (1, 3 if setting == "default" else 4):
        for offset, option in enumerate((PRE, CASE)):
            data = response(start+offset, b"config", b"--type=bool", b"--get", option.encode())
            require(data in ((0, b"true\n", b""), (0, b"false\n", b"")), "archive config")
            config[option] = data[1] == b"true\n"
        require(config == {PRE: start == 1 or setting != "false", CASE: True}, "archive settings")
    prior_state = {}
    for label in sorted(snapshots, key=lambda k: snapshots[k]["command_start"]):
        snap = snapshots[label]
        packed = label == "packed"
        files = {bytes.fromhex(n): bytes.fromhex(v) for n, v in snap["loose"].items()}
        direct = {n: v[:-1] for n, v in files.items() if n in NAMES}
        targets = {a: files[a][5:-1] for a in ALIASES if a in files}
        require(set(files) == set(direct) | set(targets), "archive physical names")
        for a, t in targets.items():
            require(t in NAMES and files[a] == base.line(t), "archive alias bytes")
        tips = packed_tips(bytes.fromhex(snap["packed_hex"]), [commit]) if packed else {}
        expected_oid = ids["P"].encode() if label == "first" else commit
        require((tips if packed else direct) == {
            NAMES[0] if config[PRE] else order[0]: expected_oid}, "archive physical tip")
        require(not packed or not direct, "archive loose survivor")
        # v1 did not stat the two paths. Use the separate single-file control
        # only to model possible access, then validate the actual lookup bytes.
        paths = {}
        for entry, oid in direct.items():
            require(files[entry] == base.line(oid), "archive direct bytes")
            control = archive["single_file_controls"][entry.hex()]
            paths = {n: entry for n in NAMES if control["lookup"][n.hex()]}
        i = snap["command_start"]
        status, raw, err = response(i, b"for-each-ref", base.FIELDS.encode())
        require(status == 0 and not err, "archived enumeration")
        observed = base.inventory(raw, base.WIDTH[fmt])
        physical = {**tips, **direct}
        graph = dict(physical)
        for a, t in targets.items():
            entry = paths.get(t, t)
            if entry in physical:
                graph[a] = physical[entry]
        require(observed == {n: (v, "commit") for n, v in graph.items()}, "archived inventory")
        i += 1
        for name in (*NAMES, *targets):
            target = targets.get(name)
            dangling = packed and lost_alias(
                name, order, target, packed, tips, paths, commit, prior_state.get(name),
                snap["loose"] == {a.hex(): snapshots["loose"]["loose"][a.hex()] for a in targets})
            rev = response(i, b"rev-parse", b"--verify", b"--quiet", b"--end-of-options", name)
            show = None if i+1 == len(rows) else response(i+1, b"show-ref", b"--verify", b"--quiet", name)
            pair = read_pair(name, rev, show, direct=direct, paths=paths, tips=tips,
                             targets=targets, observed=observed, commit=commit, pruned=packed,
                             config=config, setting=setting, apple=True, dangling=dangling)
            if label == "loose" and target in paths and paths[target] != target and pair["resolved"]:
                prior_state[name] = "filesystem alias"
            if pair["reader_disagreement"] or pair["revision"] == "dangling warning":
                group = ("dangling" if show is None else
                         "paired" if fixture in ORDERS else "single")
                summary[group].append(dict(format=fmt, scenario=key, stage=label, name_hex=name.hex(),
                                           revision_index=i, verification_index=i+1 if show else None,
                                           packed={n.hex(): v.decode() for n, v in tips.items()}, **pair))
            i += 1 if show is None else 2
        if i < len(rows):
            for a, t in targets.items():
                symbolic(response(i, b"symbolic-ref", b"-q", b"--no-recurse", a), t)
                i += 1
        require(not packed or i == len(rows), "unconsumed packed commands")


def replay(path):
    with path.open("rb") as source:
        raw = source.read(2*1024**2)
    require(base.digest(raw) == ARCHIVE_SHA512, "unexpected archive digest")
    archive = json.loads(raw)
    require(archive["system"] == "Darwin" and archive["version"] == APPLE
            and archive["schema"] == "reference-unicode-v1", "archive identity")
    streams = {k: zlib.decompress(base64.b64decode(v)) for k, v in archive["streams"].items()}
    require(all(base.digest(v) == k for k, v in streams.items()), "archive stream digest")
    summary = dict(source=path.name, sha512=ARCHIVE_SHA512, paired=[], single=[], dangling=[],
                   commands=dict.fromkeys(("config", "rev-parse", "show-ref", "for-each-ref", "symbolic-ref"), 0))
    for fmt in base.WIDTH:
        _, ids = base.catalog(fmt)
        for key, scenario in archive["formats"][fmt]["scenarios"].items():
            replay_scenario(archive, streams, fmt, ids, key, scenario, summary)
    require([len(summary[k]) for k in ("paired", "single", "dangling")] == [8, 8, 4],
            "archive event coverage")
    require(summary["commands"] == {"config": 96, "rev-parse": 240, "show-ref": 236,
                                    "for-each-ref": 84, "symbolic-ref": 64}, "archive reader coverage")
    return summary


def plans():
    for key, order in ORDERS.items():
        yield key, order, True
        yield key+"-fresh", order, False


def compare_tracks(left, right):
    agreement = {}
    for label, snap in right["snapshots"].items():
        other = left["snapshots"][label]
        offsets = {"command_start", "command_end_exclusive", "reader_commands"}
        agreement[label] = all(other.get(k) == snap.get(k) for k in (other.keys() | snap.keys()) - offsets)
    return agreement


def summarize(report):
    differences, incomplete, readers, warnings = {}, [], [], []
    matches = 0
    for fmt in base.WIDTH:
        section = report["formats"].get(fmt, {})
        for setting in ("default", "true", "false"):
            for key in ORDERS:
                name = setting+"/"+key
                pair = fmt+"/"+name
                comparison = section.get("pruning_controls", {}).get(name)
                if comparison is None:
                    incomplete.append(pair)
                elif all(comparison.values()):
                    matches += 1
                else:
                    differences[pair] = [stage for stage, ok in comparison.items() if not ok]
        for key, scenario in section.get("scenarios", {}).items():
            for stage, snap in scenario.get("snapshots", {}).items():
                for name, q in snap.get("queries", {}).items():
                    event = dict(format=fmt, scenario=key, stage=stage, name_hex=name)
                    if q.get("reader_disagreement"):
                        readers.append(event)
                    if q.get("revision") == "dangling warning":
                        warnings.append(event)
    return dict(matching_tracks=matches, compared_tracks=matches+len(differences), differing_tracks=differences, incomplete_tracks=incomplete,
                reader_disagreements=readers, dangling_warnings=warnings)


def display(report):
    summary = report["live_summary"]
    print("Live pruning comparisons:", summary["matching_tracks"], "matched,",
          len(summary["differing_tracks"]), "DIFFERED,", len(summary["incomplete_tracks"]), "incomplete")
    for pair, stages in summary["differing_tracks"].items():
        print("TRACK DIFFERENCE", pair, *stages)
    for pair in summary["incomplete_tracks"]:
        print("INCOMPLETE", pair)
    print("Live reader disagreements:", len(summary["reader_disagreements"]),
          "dangling warnings:", len(summary["dangling_warnings"]))
    if "archive_replay" in report:
        saved = report["archive_replay"]
        print("MacBook archive replay only:", len(saved["paired"]), "paired and",
              len(saved["single"]), "single-name disagreements,", len(saved["dangling"]), "warnings")


def comparison_tests():
    # Changing command offsets alone must not count as a storage difference.
    left = {"snapshots": {"pruned": {"command_start": 100, "verified": True}}}
    right = {"snapshots": {"pruned": {"command_start": 80, "verified": True}}}
    require(compare_tracks(left, right) == {"pruned": True}, "track offsets")
    right["snapshots"]["pruned"]["verified"] = False
    controls = {"true/C02-0": compare_tracks(left, right)}
    summary = summarize({"formats": {"sha1": {"pruning_controls": controls}}})
    require(summary["differing_tracks"] == {"sha1/true/C02-0": ["pruned"]}
            and len(summary["incomplete_tracks"]) == 11, "track summary")


def collect(report, executable, archive):
    report["synthetic_rejections"] = response_tests()
    base.calls = base.volume = 0
    base.deadline = time.monotonic()+base.STAGE
    base.streams = report["streams"] = {}
    comparison_tests()
    report["synthetic_rejections"].extend(disagreement_tests())
    report["synthetic_positive_controls"] = ["dangling tuple", "dangling physical gate",
        "default and true reader disagreement in both formats", "quiet absence in both formats",
        "track offsets, discrepancy and incomplete comparisons"]
    if archive:
        report["archive_replay"] = replay(archive)
    path = shutil.which(executable)
    require(path, "Git unavailable")
    git = Path(path).resolve(strict=True)
    base.identity = base.fingerprint(git)
    report.update(git=str(git), git_sha512=base.file_digest(git), commands={})
    try:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            meta = root/"metadata"
            meta.mkdir()
            report["filesystem"] = base.storage(root)
            report["single_file_controls"] = filesystem_control(root)
            for name, args in (("version", ["--version"]), ("build", ["version", "--build-options"])):
                row = report["commands"][name] = {}
                code, out, err = base.invoke(row, git, meta, args)
                if name == "build" and (code or out.count(b"\n") < 2):
                    report[name] = "UNAVAILABLE"
                    continue
                require(not code and not err and out.startswith(b"git version "), "version")
                report[name] = out.decode("ascii")
            apple = report["system"] == "Darwin" and report["version"] == APPLE
            modern = report["version"].startswith("git version 2.50.1")
            require(modern or report["version"].startswith("git version 2.43.0"), "unprofiled Git")
            report["backend"] = "files query" if modern else "inferred from files layout"
            for fmt in base.WIDTH:
                section, ids = base.catalog(fmt)
                report["formats"][fmt] = section
                scenarios = section["scenarios"] = {}
                for setting in ("default", "true", "false"):
                    for key, order, retain in plans():
                        result = scenarios[setting+"/"+key] = dict(
                            order=[n.hex() for n in order], setting=setting, no_prune_first=retain,
                            execution="FAIL", candidate="unavailable")
                        try:
                            with tempfile.TemporaryDirectory(dir=root) as folder:
                                cwd = Path(folder)/fmt
                                cwd.mkdir()
                                trial(git, cwd, modern, section, ids, setting, order, result, retain, apple)
                        except Exception as exc:
                            result.update(execution="FAIL", candidate="unavailable",
                                          outcome="unestablished", diagnostic=repr(exc))
                            print(fmt, setting, key, exc, file=sys.stderr)
                comparisons = section["pruning_controls"] = {}
                for setting in ("default", "true", "false"):
                    for key in ORDERS:
                        name = setting+"/"+key
                        left, right = (scenarios[name+suffix] for suffix in ("", "-fresh"))
                        if left["execution"] == right["execution"] == "PASS":
                            comparisons[name] = compare_tracks(left, right)
                            if not all(comparisons[name].values()):
                                left["candidate"] = right["candidate"] = "blocked"
                section["counts"] = {k: sum(r["candidate"] == k for r in scenarios.values())
                                     for k in ("exact", "blocked", "unavailable")}
    finally:
        report.update(processes=base.calls, evidence_bytes=base.volume,
                      git_final_sha512=base.file_digest(git))
        require(report["git_sha512"] == report["git_final_sha512"]
                and base.identity == base.fingerprint(git), "Git changed")
    for key, value in base.streams.items():
        require(base.digest(zlib.decompress(base64.b64decode(value))) == key, "evidence digest")
    require(all(len(s["scenarios"]) == 12 and not s["counts"]["unavailable"]
                for s in report["formats"].values()), "incomplete run")


def main():
    if base.ADDRESS_LIMIT:
        soft, hard = resource.getrlimit(resource.RLIMIT_AS)
        limit = min(soft, base.ADDRESS_LIMIT) if soft > 0 else base.ADDRESS_LIMIT
        resource.setrlimit(resource.RLIMIT_AS, (limit, hard))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--git", default="git")
    parser.add_argument("--replay-macos", type=Path, help="pinned reference-unicode-v1 MacBook JSON")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    report = dict(requirement="RCT-007", schema="reference-unicode-followup-v2", scope="exploratory",
                  execution="FAIL", started=base.now(), formats={}, system=platform.system(),
                  archive_replay_requested=args.replay_macos is not None,
                  machine=platform.machine(), release=platform.release(), python=sys.version,
                  environment=base.ENV, repository_environment={"GIT_DIR": "."},
                  program_sha512=base.file_digest(Path(__file__)),
                  reference_representation_sha512=base.file_digest(Path(base.__file__)),
                  reference_unicode_sha512=base.file_digest(Path(prior.__file__)),
                  stage_seconds=base.STAGE, process_limit=6000, timeout_seconds=base.TIMEOUT,
                  temporary_limit=base.TEMP_LIMIT, temporary_entries=base.TEMP_ENTRIES,
                  stream_limit=base.LIMIT, evidence_limit=16777216, file_limit=base.FILE_LIMIT,
                  address_limit=base.ADDRESS_LIMIT, stream_encoding="SHA512 -> base64(zlib(bytes))")
    with args.output.open("x", encoding="utf8") as output:
        try:
            collect(report, args.git, args.replay_macos)
            report["execution"] = "PASS"
        except Exception as exc:
            report["diagnostic"] = repr(exc)
            print(exc, file=sys.stderr)
        report["live_summary"] = summarize(report)
        report["completed"] = base.now()
        json.dump(report, output, indent=2, sort_keys=True)
        output.write("\n")
    display(report)
    print("Experimental execution", report["execution"], args.output)
    return int(report["execution"] != "PASS")


if __name__ == "__main__":
    sys.exit(main())
