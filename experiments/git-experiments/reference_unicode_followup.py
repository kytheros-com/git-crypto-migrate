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


def trial(git, cwd, modern, section, ids, setting, order, result, retain_loose):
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
            elif endpoint is None and precompose and lookup == NAMES[1] and NAMES[0] in tips:
                # A packed-only success cannot come from a loose pathname.
                state = "byte-distinct packed lookup"
                endpoint = tips[NAMES[0]]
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
            q["enumerated"] = name in observed
            q["show_status"] = show[0]
            q["revision_status"] = rev[0]
            q["nonrecursive"] = symbolic(single, target)
            q["recursive"] = symbolic(recursive, target)
            q["revision"] = revision(rev, name, endpoint, dangling)
            require(show in ((0, b"", b""), (1, b"", b"")), "unexpected show-ref response")
            q["verified"] = show[0] == 0
            q["verification_agrees"] = q["verified"] == (endpoint is not None)
            q["exact"] = (q["verification_agrees"] and target == aliases.get(name)
                          and endpoint == expected.get(name, (None,))[0]
                          and state in ("exact vertex", "exact name absent"))
            if name in observed:
                require(endpoint is not None and observed[name] == (endpoint, "commit"),
                        "unexpected enumeration endpoint")
        require(set(observed) <= set(physical) | set(aliases), "unknown enumeration name")
        checks["queries"] = all(q["exact"] for q in queries.values())
        require(all(q["verification_agrees"] for q in queries.values()), "unestablished verification")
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


def plans():
    for key, order in ORDERS.items():
        yield key, order, True
        yield key+"-fresh", order, False


def compare_tracks(left, right):
    agreement = {}
    for label, snap in right["snapshots"].items():
        other = left["snapshots"][label]
        agreement[label] = all(other[k] == v for k, v in snap.items()
                               if k not in ("command_start", "command_end_exclusive", "reader_commands"))
    return agreement


def collect(report, executable):
    report["synthetic_rejections"] = response_tests()
    base.calls = base.volume = 0
    base.deadline = time.monotonic()+base.STAGE
    base.streams = report["streams"] = {}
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
                                trial(git, cwd, modern, section, ids, setting, order, result, retain)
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
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    report = dict(requirement="RCT-007", schema="reference-unicode-followup-v1", scope="exploratory",
                  execution="FAIL", started=base.now(), formats={}, system=platform.system(),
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
            collect(report, args.git)
            report["execution"] = "PASS"
        except Exception as exc:
            report["diagnostic"] = repr(exc)
            print(exc, file=sys.stderr)
        report["completed"] = base.now()
        json.dump(report, output, indent=2, sort_keys=True)
        output.write("\n")
    print(report["execution"], args.output)
    return int(report["execution"] != "PASS")


if __name__ == "__main__":
    sys.exit(main())
