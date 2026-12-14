"""RCT-007 supplement comparing Unicode reference bytes across Git settings."""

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


PRE = "core.precomposeUnicode"
CASE = "core.ignoreCase"
NAMES = tuple(base.LOCAL + suffix for suffix in base.PAIRS["C02"])
ORDERS = {"N03": NAMES[:1], "N04": NAMES[1:], "C02-0": NAMES, "C02-1": NAMES[::-1]}


def filesystem_control(root):
    """Try both paths with only one file present, outside Git."""
    controls = {}
    for name in NAMES:
        with tempfile.TemporaryDirectory(dir=root) as directory:
            folder = os.fsencode(directory)
            leaf = os.path.basename(name)
            with open(os.path.join(folder, leaf), "xb") as out:
                out.write(leaf)
            entries = base.entries(folder)
            require(list(entries.values()) == [leaf], "control content")
            lookups = {}
            for other in NAMES:
                path = os.path.join(folder, os.path.basename(other))
                try:
                    with open(path, "rb") as source:
                        require(source.read(32) == leaf, "control lookup")
                    lookups[other.hex()] = True
                except FileNotFoundError:
                    lookups[other.hex()] = False
            controls[name.hex()] = dict(entries=base.hexmap(entries), lookup=lookups)
    return controls


def packed_tips(raw, ids):
    """Allow spelling changes while validating the complete commit-only file."""
    tips = {}
    for record in raw.split(b"\n")[1:-1]:
        oid, name = record.split(b" ")
        require(oid in ids and name not in tips and base.grammar(name), "packed tip")
        tips[name] = oid
    base.packed(raw, tips, {})
    return tips


def trial(git, cwd, modern, section, ids, setting, order, result, controls):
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
        require(not out and ((not code and not err) or (code in (1, 128) and b"cannot lock ref" in err)),
                "unexpected writer response")
        arg = commands[-1]["argv_hex"][-1 if symbolic else -2]
        wanted = target if symbolic else name
        writers.append(dict(command=len(commands)-1, symbolic=symbolic, requested=wanted.hex(),
                            argv=arg, exact=arg == wanted.hex(), accepted=code == 0))
        return code == 0

    def observe(label, packed=False):
        snap = snapshots[label] = dict(command_start=len(commands))
        loose = {b"refs/"+k: v for k, v in base.entries(cwd/"refs").items()}
        alias_files = {n: base.line(t) for n, t in aliases.items()}
        expected_files = dict(alias_files)
        if not packed:
            expected_files.update({n: base.line(oid) for n, oid in intended.items()})
        snap.update(loose=base.hexmap(loose), expected_loose=base.hexmap(expected_files))
        checks = snap["checks"] = dict(loose=loose == expected_files)
        path = cwd/"packed-refs"
        tips = {}
        if path.exists():
            require(packed and path.stat().st_size <= 8192, "unexpected packed file")
            raw = path.read_bytes()
            snap["packed_hex"] = raw.hex()
            tips = packed_tips(raw, intended.values())
        snap["packed"] = {n.hex(): oid.decode() for n, oid in tips.items()}
        checks["packed"] = tips == (intended if packed else {})
        expected = dict(intended)
        expected.update({alias: intended[target] for alias, target in aliases.items()})
        expected = {n: (oid, "commit") for n, oid in expected.items()}
        code, raw, err = run("for-each-ref", base.FIELDS)
        require(not code and all(line.startswith(b"warning: ignoring broken ref ")
                                 for line in err.splitlines()), "enumeration")
        checks["clean_enumeration"] = not err
        observed = base.inventory(raw, base.WIDTH[fmt])
        snap.update(expected=base.endpoints(expected), enumerated=base.endpoints(observed))
        checks["enumeration"] = expected == observed
        lookups = snap["lookups"] = {}
        for name in (*NAMES, *aliases):
            code, out, err = run("rev-parse", "--verify", "--quiet", "--end-of-options", name)
            require(not err and ((code == 1 and not out) or
                    (not code and out in [oid+b"\n" for oid in intended.values()])), "lookup")
            oid = None if code else out[:-1]
            code, out, err = run("show-ref", "--verify", "--quiet", name)
            require(code in (0, 1) and not out and not err, "show-ref")
            wanted = expected.get(name, (None, None))[0]
            lookups[name.hex()] = dict(oid=oid.decode() if oid else None, exists=code == 0,
                                      exact=oid == wanted and (code == 0) == bool(wanted))
        checks["lookup"] = all(v["exact"] for v in lookups.values())
        targets = snap["symbolic"] = {}
        for alias, target in aliases.items():
            code, out, err = run("symbolic-ref", "-q", "--no-recurse", alias)
            require(not err and ((code == 1 and not out) or
                    (not code and out.endswith(b"\n") and base.grammar(out[:-1]))), "symbolic")
            file = loose.get(alias, b"")
            physical = file[5:-1] if file.startswith(b"ref: ") and file.endswith(b"\n") else None
            targets[alias.hex()] = dict(expected=target.hex(), physical=physical.hex() if physical else None,
                                        observed=None if code else out[:-1].hex(),
                                        exact=file == base.line(target) and out == target+b"\n")
        checks["symbolic"] = all(v["exact"] for v in targets.values())
        require((cwd/"HEAD").read_bytes() == base.line(base.MAIN), "HEAD changed")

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
        intended[name] = ids["P" if len(order) == 2 and i == 0 else "C"].encode()
        write(name, intended[name])
        if len(order) == 2 and not i:
            observe("first")
    # Only create symbolic dependents for targets that Git can resolve.
    observe("direct")
    for i, name in enumerate(order):
        if snapshots["direct"]["lookups"][name.hex()]["oid"]:
            alias = base.ALIAS+str(i).encode()
            aliases[alias] = name
            write(alias, name)
    observe("loose")
    loose = snapshots["loose"]
    if loose["enumerated"]:
        require(not clean("pack-refs", "--all"), "packing")
        observe("packed", True)
        packed = snapshots["packed"]
        result["unchanged"] = {k: loose[k] == packed[k] for k in ("enumerated", "lookups", "symbolic")}
        alias_names = {name.hex() for name in aliases}
        direct = {n: v for n, v in loose["enumerated"].items() if n not in alias_names}
        result["unchanged"]["enumerated_tips_to_packed"] = (
            {n: v[0] for n, v in direct.items()} == packed["packed"])
        result["unchanged"]["directory_to_packed"] = (
            sorted(n for n in loose["loose"] if n not in alias_names) == sorted(packed["packed"]))
    if len(order) == 1:
        control = controls[order[0].hex()]
        entries = [base.LOCAL+bytes.fromhex(n) for n in control["entries"]]
        result["matches_filesystem"] = dict(
            directory=sorted(n.hex() for n in entries) == sorted(snapshots["direct"]["loose"]),
            lookup={label: all(snap["lookups"][n]["exists"] == hit
                               for n, hit in control["lookup"].items())
                    for label, snap in snapshots.items()})
    exact = (len(aliases) == len(order) and "packed" in snapshots
             and all(w["exact"] and w["accepted"] for w in writers)
             and all(all(s["checks"].values()) for s in snapshots.values()))
    result.update(execution="PASS", candidate="exact" if exact else "blocked")


def boundaries(result):
    # Compare observable bytes even when both configurations are inexact.
    values = {"argv": [w["argv"] for w in result["writers"]]}
    for label, snap in result["snapshots"].items():
        for field in ("loose", "packed", "enumerated", "lookups", "symbolic"):
            values[label+"/"+field] = snap[field]
    return values


def collect(report, executable):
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
            controls = report["single_file_controls"] = filesystem_control(root)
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
                    for key, order in ORDERS.items():
                        result = scenarios[setting+"/"+key] = dict(
                            order=[n.hex() for n in order], setting=setting,
                            execution="FAIL", candidate="unavailable")
                        try:
                            with tempfile.TemporaryDirectory(dir=root) as folder:
                                cwd = Path(folder)/fmt
                                cwd.mkdir()
                                trial(git, cwd, modern, section, ids, setting, order, result, controls)
                        except Exception as exc:
                            result.update(execution="FAIL", candidate="unavailable", diagnostic=repr(exc))
                            print(fmt, setting, key, exc, file=sys.stderr)
                comparisons = section["compared_to_initialized"] = {}
                for key in ORDERS:
                    default = scenarios["default/"+key]
                    for setting in ("true", "false"):
                        name = setting+"/"+key
                        trial_result = scenarios[name]
                        if default["execution"] == trial_result["execution"] == "PASS":
                            a, b = boundaries(default), boundaries(trial_result)
                            comparisons[name] = {field: a.get(field) == b.get(field)
                                                 for field in a.keys() | b.keys()}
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
    report = dict(requirement="RCT-007", schema="reference-unicode-v1", scope="exploratory",
                  execution="FAIL", started=base.now(), formats={}, system=platform.system(),
                  machine=platform.machine(), release=platform.release(), python=sys.version,
                  environment=base.ENV, repository_environment={"GIT_DIR": "."},
                  program_sha512=base.file_digest(Path(__file__)),
                  reference_representation_sha512=base.file_digest(Path(base.__file__)),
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
