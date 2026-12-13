"""Observe loose direct and symbolic Git reference state (RCT-006)."""

import argparse
import base64
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import resource
import selectors
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import zlib


TIMEOUT = 10
LIMIT = 512 * 1024
FILE_LIMIT = 4 * LIMIT
STAGE = 300
TEMP_ENTRIES = 512
TEMP_LIMIT = 8 * 1024**2
ADDRESS_LIMIT = 512 * 1024**2 if sys.platform == "linux" else None
WIDTH = {"sha1": 40, "sha256": 64}
ENV = {
    "HOME": "<root>", "TMPDIR": "<root>", "GIT_CEILING_DIRECTORIES": "<root>",
    "LC_ALL": "C", "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_NO_REPLACE_OBJECTS": "1", "GIT_TERMINAL_PROMPT": "0",
    "GIT_ALLOW_PROTOCOL": "", "GIT_ATTR_NOSYSTEM": "1",
}


def now():
    return datetime.now(timezone.utc).isoformat()


def digest(data):
    return hashlib.sha512(data).hexdigest()


def file_digest(path):
    with path.open("rb") as stream:
        h = hashlib.sha512()
        for block in iter(lambda: stream.read(65536), b""):
            h.update(block)
        return h.hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def invoke(row, git, cwd, args, data=b""):
    """Feed fixed input from a file so only the two output pipes can block."""
    argv = [str(git), *args]
    require(len(data) <= LIMIT, "input limit")
    row.update(argv=argv, stdin=retain(data), observed_status=None)
    env = {k: str(cwd.parent) if v == "<root>" else v for k, v in ENV.items()}
    if cwd.name in WIDTH:
        env["GIT_DIR"] = "."
    with tempfile.TemporaryFile(dir=cwd.parent) as source, selectors.DefaultSelector() as sel:
        source.write(data)
        source.seek(0)
        end = min(deadline, time.monotonic() + TIMEOUT)
        require(time.monotonic() < end, "stage deadline")
        with subprocess.Popen(argv, cwd=cwd, env=env, shell=False, start_new_session=True,
                              preexec_fn=bound_child, stdin=source,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE) as proc:
            out, err = bytearray(), bytearray()
            try:
                sel.register(proc.stdout, selectors.EVENT_READ, out)
                sel.register(proc.stderr, selectors.EVENT_READ, err)
                while sel.get_map():
                    ready = sel.select(end - time.monotonic())
                    if not ready or time.monotonic() >= end:
                        raise TimeoutError("Git output timed out")
                    for key, _ in ready:
                        chunk = os.read(key.fd, LIMIT + 1 - len(key.data))
                        if not chunk:
                            sel.unregister(key.fd)
                        key.data.extend(chunk)
                        require(len(key.data) <= LIMIT, "Git output exceeds stream limit")
                proc.wait(timeout=max(0, end - time.monotonic()))
            except subprocess.TimeoutExpired as exc:
                raise TimeoutError("Git exit timed out") from exc
            finally:
                if proc.returncode is None:
                    try:
                        os.killpg(proc.pid, 9)
                    except ProcessLookupError:
                        pass
                    proc.wait(timeout=2)
                row.update(observed_status=proc.returncode, stdout_length=len(out),
                           stdout_sha512=digest(out), stderr_length=len(err))
                row.update(stdout=retain(out), stderr=retain(err), stderr_sha512=digest(err))
    check_storage(cwd.parent, row)
    require(not re.search(rb"out of memory|No space left on device|Permission denied|"
                          rb"Input/output error|Too many open files|unable to fork", err, re.I),
            "Git resource or operating system error")
    require(proc.returncode >= 0, f"Git terminated by signal {-proc.returncode}")
    if args != ["version", "--build-options"]:
        require(proc.returncode not in (126, 127, 129), "command unavailable or usage error")
    return proc.returncode, bytes(out), bytes(err)


def check_storage(root, row):
    total = 0
    for count, path in enumerate(root.rglob("*"), 1):
        require(count <= TEMP_ENTRIES, "temporary entry limit")
        total += path.lstat().st_size
        require(total <= TEMP_LIMIT, "temporary storage limit")
    row["temporary_bytes"] = total


def bound_child():
    if ADDRESS_LIMIT:
        resource.setrlimit(resource.RLIMIT_AS, (ADDRESS_LIMIT, ADDRESS_LIMIT))
    resource.setrlimit(resource.RLIMIT_FSIZE, (FILE_LIMIT, FILE_LIMIT))


def retain(data):
    key = digest(data)
    if key not in streams:
        streams[key] = base64.b64encode(zlib.compress(data, 9)).decode()
    return key


def frame(kind, payload):
    return f"{kind} {len(payload)}".encode() + b"\0" + payload


def payload(obj):
    return zlib.decompress(base64.b64decode(streams[obj["payload_sha512"]]))


def batch(fmt, objects, requests, raw, row):
    pos = 0
    checked = row["verified_ids"] = []
    for oid in requests:
        obj = objects[oid]
        header = f"{oid} {obj['kind']} {obj['length']}\n".encode()
        require(raw.startswith(header, pos), "batch header " + oid)
        pos += len(header)
        body = raw[pos:pos+obj["length"]]
        pos += len(body)
        require(body == payload(obj) and raw[pos:pos+1] == b"\n", "batch payload " + oid)
        require(hashlib.new(fmt, frame(obj["kind"], body)).hexdigest() == oid, "rehash " + oid)
        checked.append(oid)
        pos += 1
    require(pos == len(raw), "trailing batch data")


MAIN = "refs/heads/main"
A = "refs/heads/alias-a"
B = "refs/heads/alias-b"
BOUND = 8
FORMAT = "--format=%(refname)%00%(objectname)%00%(objecttype)%00%(symref)"


def catalog(fmt):
    objects, ids = {}, {}

    def add(label, kind, data, *edges):
        oid = hashlib.new(fmt, frame(kind, data)).hexdigest()
        require(oid not in objects, "object collision")
        objects[oid] = dict(label=label, kind=kind, length=len(data),
                            payload_sha512=retain(data), edges=edges)
        ids[label] = oid
        return oid

    x = add("x", "blob", b"X\n")
    y = add("y", "blob", b"\x00\xff\r\n")
    tree = add("tree", "tree", b"100644 x\0"+bytes.fromhex(x)+b"100644 y\0"+bytes.fromhex(y), x, y)
    ident = "Example <user@example.invalid> 1700000000 +0000\n"
    headers = f"author {ident}committer {ident}\n"
    p = add("P", "commit", f"tree {tree}\n{headers}P\n".encode(), tree)
    c = add("C", "commit", f"tree {tree}\nparent {p}\n{headers}C\n".encode(), tree, p)
    inner = add("inner", "tag", f"object {c}\ntype commit\ntag inner\ntagger {ident}\ninner\n".encode(), c)
    add("outer", "tag", f"object {inner}\ntype tag\ntag outer\ntagger {ident}\nouter\n".encode(), inner)
    return dict(objects=objects), ids


def resolve(graph, name, limit=BOUND):
    seen = set()
    while name in graph:
        require(name not in seen, "cycle")
        value = graph[name]
        if not value.startswith("refs/"):
            return name, value, len(seen)
        require(len(seen) < limit, "symbolic edge bound")
        seen.add(name)
        name = value
    raise ValueError("missing target")


def model(objects, graph, start):
    records = {}
    for name, value in graph.items():
        terminal, oid, depth = resolve(graph, name, 10)
        peeled = oid
        while objects[peeled]["kind"] == "tag":
            peeled, = objects[peeled]["edges"]
        records[name] = dict(kind="SYMBOLIC" if depth else "DIRECT",
                             immediate=value if depth else None, direct=None if depth else oid,
                             endpoint=oid, endpoint_type=objects[oid]["kind"], terminal=terminal,
                             edges=depth, peeled=peeled)
        if depth <= BOUND:
            resolve(graph, name)
    within = all(r["edges"] <= BOUND for r in records.values())
    depth = records[start]["edges"]
    head = records.pop("HEAD")
    return dict(start=start, depth=depth, head=head, named=records, within_bound=within)


def scenarios(objects, ids):
    c = ids["C"]
    remote = "refs/remotes/origin/"
    chain = {B: MAIN, A: B}
    cases = [
        ("R01", MAIN, {}),
        ("R02", MAIN, {"refs/heads/other": c, remote+"main": c, remote+"old": ids["P"]}),
        ("R03", "refs/tags/file", {"refs/tags/file": ids["x"], "refs/tags/tree": ids["tree"],
                                  "refs/tags/commit": c}),
        ("R04", "refs/tags/inner", {"refs/tags/inner": ids["inner"]}),
        ("R05", "refs/tags/outer", {"refs/tags/outer": ids["outer"]}),
        ("R06", remote+"HEAD", {remote+"main": c, remote+"HEAD": remote+"main"}),
        ("R07", "refs/heads/alias", {"refs/heads/alias": MAIN}),
        ("R08", A, chain),
        ("R09", "HEAD", dict(chain, HEAD=A)),
    ]
    for key, start, extra in cases:
        yield key, model(objects, {MAIN: c, "HEAD": MAIN, **extra}, start)
    for depth in range(11):
        for family in (["named", "head"] if depth else ["named"]):
            graph = {MAIN: c, "HEAD": MAIN}
            target = MAIN
            for i in range(1, depth+1):
                name = "HEAD" if family == "head" and i == depth else f"refs/heads/link-{i:02}"
                graph[name] = target
                target = name
            plan = model(objects, graph, target)
            require(plan["depth"] == depth, "chain recipe")
            yield f"D{depth:02}-{family}", plan


def physical(cwd, name, value, evidence):
    require(name == "HEAD" or re.fullmatch(r"refs/(heads|tags|remotes)/[A-Za-z0-9-]+(/[A-Za-z0-9-]+)*",
                                           name), "unsafe name")
    path = cwd
    for component in name.split("/")[:-1]:
        path /= component
        require(stat.S_ISDIR(path.lstat().st_mode), "unsafe directory")
    path /= name.split("/")[-1]
    info = path.lstat()
    require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_size <= 256,
            "unsafe loose file")
    with path.open("rb") as f:
        raw = f.read(257)
    evidence[name] = raw.hex()
    prefix = "ref: " if value.startswith("refs/") else ""
    require(raw == (prefix+value+"\n").encode(), "physical mismatch "+name)


def exact(raw, value):
    require(raw == (value+"\n").encode(), "unexpected response for "+value)


def enumeration(raw, expected, allow_missing=False):
    rows = {}
    require(raw.endswith(b"\n"), "enumeration LF")
    for line in raw[:-1].split(b"\n"):
        name, oid, kind, sym = line.decode("ascii").split("\0")
        require(name in expected and name not in rows, "unknown or duplicate "+name)
        rec = expected[name]
        require(oid == rec["endpoint"] and kind == rec["endpoint_type"], "endpoint "+name)
        options = {"direct": ""} if rec["direct"] else {
            "immediate": rec["immediate"], "terminal": rec["terminal"]}
        matches = [key for key, val in options.items() if sym == val]
        require(matches, "unexpected symref "+name)
        rows[name] = dict(symref=sym, matches=matches)
    missing = sorted(set(expected)-set(rows))
    require(not missing or allow_missing, "missing names")
    return dict(rows=rows, omitted=missing, complete=not missing)


def query(call, name, rec):
    result = {}
    oid = rec["endpoint"]
    tests = [
        ("immediate", ["symbolic-ref", "-q", "--no-recurse"], rec["immediate"]),
        ("recursive", ["symbolic-ref", "-q"], rec["terminal"] if rec["edges"] else None),
        ("show", ["show-ref", "--verify"], oid+" "+name),
        ("rev", ["rev-parse", "--verify"], oid),
    ]
    for label, args, value in tests:
        status, out, err = call(label+"/"+name, args+[name])
        if value is None:
            require((status, out, err) == (1, b"", b""), "direct classification "+name)
            result[label] = "non-symbolic"
        elif status:
            diagnostics = {
                "recursive": [f"fatal: No such ref: {name}\n"],
                "show": [f"fatal: '{name}' - not a valid ref\n"],
                "rev": ["fatal: Needed a single revision\n",
                        f"warning: ignoring dangling symref {name}\nfatal: Needed a single revision\n"],
            }
            require(rec["edges"] and status == 128 and not out and
                    err.decode("ascii") in diagnostics.get(label, []), "unexpected rejection "+name)
            result[label] = "rejected"
        else:
            require(not err, "query diagnostics "+name)
            exact(out, value)
            result[label] = value
    return result


def exercise(git, cwd, fmt, objects, plan, result, modern):
    commands = result["commands"] = {}

    def call(key, args, data=b""):
        require(key not in commands, "duplicate command key")
        row = commands[key] = {}
        return invoke(row, git, cwd, args, data)

    def clean(key, args, data=b""):
        status, out, err = call(key, args, data)
        require(not status and not err, key+" failed or emitted diagnostics")
        return out

    require(not clean("init", ["init", "-q", "--bare", "--template=", "--initial-branch=main",
                               "--object-format="+fmt]), "init output")
    exact(clean("format", ["rev-parse", "--show-object-format"]), fmt)
    if modern:
        exact(clean("backend", ["rev-parse", "--show-ref-format"]), "files")
        result["backend"] = "files"
    else:
        result["backend"] = "loose layout only, backend query not selected"
    for oid, obj in objects.items():
        exact(clean("write/"+obj["label"], ["hash-object", "-w", "--stdin", "--literally",
                                           "-t", obj["kind"]], payload(obj)), oid)
        key = "read/"+obj["label"]
        batch(fmt, objects, [oid], clean(key, ["cat-file", "--batch"], (oid+"\n").encode()),
              commands[key])
    result["catalog"] = "verified"
    graph = dict(plan["named"], HEAD=plan["head"])
    result["bound_check"] = "within" if plan["within_bound"] else "reject"
    result["construction"] = "unavailable"
    for name in sorted(graph, key=lambda n: (n == "HEAD", graph[n]["edges"])):
        rec = graph[name]
        args = (["update-ref", "--no-deref", name, rec["direct"]] if rec["direct"] else
                ["symbolic-ref", name, rec["immediate"]])
        status, out, err = call("create/"+name, args)
        if status:
            result.update(construction="rejected", rejected_name=name)
            require(rec["edges"] and status in (1, 128) and not out and
                    re.search(rb"too (many|deep)|recursion|depth", err, re.I), "unexplained refusal")
            result.update(execution="PASS", candidate="blocked" if plan["within_bound"]
                          else "reject-over-bound")
            return
        require(not out and not err, "writer output")
    evidence = result["physical_hex"] = {}
    require(not os.path.lexists(cwd/"packed-refs"), "packed refs present")
    for name, rec in graph.items():
        physical(cwd, name, rec["direct"] or rec["immediate"], evidence)
    result.update(physical="agreement", construction="established")
    views = result["views"] = {}
    for name, rec in graph.items():
        views[name] = query(call, name, rec)
    observed = {n: (v["show"].split()[0] if v["immediate"] == "non-symbolic" else v["immediate"])
                for n, v in views.items()}
    for name, rec in graph.items():
        terminal, oid, depth = resolve(observed, name, 10)
        require((terminal, oid, depth) == (rec["terminal"], rec["endpoint"], rec["edges"]),
                "reconstruction mismatch")
        views[name].update(observed_edges=depth, reconstructed=oid, physical_type=objects[oid]["kind"])
    result.update(immediate="agreement", direct="agreement", endpoint_types="agreement")
    if not plan["within_bound"]:
        try:
            resolve(observed, plan["start"])
        except ValueError as exc:
            require(str(exc) == "symbolic edge bound", "wrong rejection")
        else:
            raise ValueError("over-bound chain admitted")
    result["enumeration"] = enumeration(clean("list", ["for-each-ref", FORMAT]), plan["named"], True)
    listed = clean("show-head", ["show-ref", "--head"])
    names = set()
    require(listed.endswith(b"\n"), "show-ref LF")
    for line in listed[:-1].decode("ascii").split("\n"):
        oid, name = line.split(" ")
        require(name in graph and name not in names and oid == graph[name]["endpoint"],
                "show-ref --head mismatch")
        names.add(name)
    result["show_head_omitted"] = sorted(set(graph)-names)
    if modern:
        result["including_root"] = enumeration(
            clean("roots", ["for-each-ref", "--include-root-refs", FORMAT]), graph, True)
    for label in ("recursive", "rev", "show"):
        result[label] = [n for n, v in views.items() if v[label] == "rejected"]
    omissions = result["enumeration"]["omitted"]
    require(all(graph[n]["edges"] for n in omissions), "omitted direct ref")
    result["coverage"] = not any([omissions, result["recursive"], result["rev"], result["show"]])
    require(set(omissions) <= set(result["recursive"] + result["rev"] + result["show"]),
            "enumeration omitted a fully resolvable name")
    if result["id"].startswith("R") or plan["depth"] == 0:
        require(result["coverage"] and not result["show_head_omitted"], "incomplete control")
    result["candidate"] = ("reject-over-bound" if not plan["within_bound"] else
                           "agreement" if result["coverage"] else "blocked")
    if plan["start"] in ("refs/tags/inner", "refs/tags/outer"):
        name = plan["start"]
        exact(clean("peel", ["rev-parse", "--verify", name+"^{}"]), graph[name]["peeled"])
    # Destructive writer control only after all R01 observations.
    if result["id"] == "R01":
        missing = "refs/heads/absent"
        for option in ([], ["--no-recurse"]):
            reply = call("missing"+str(len(option)), ["symbolic-ref", "-q", *option, missing])
            require(reply == (1, b"", b""), "missing control")
        require(not clean("alias", ["symbolic-ref", A, MAIN]), "alias creation")
        other = next(x for x, obj in objects.items() if obj["label"] == "P")
        control = result["writer_control"] = {}
        for label, options, primary, alias in [
            ("follow", [], other, MAIN), ("replace", ["--no-deref"], other, graph[MAIN]["direct"])
        ]:
            target = other if not options else alias
            require(not clean(label, ["update-ref", *options, A, target]), "update control")
            state = control[label] = {}
            physical(cwd, MAIN, primary, state)
            physical(cwd, A, alias, state)
            exact(clean(label+"/verify", ["show-ref", "--verify", A]), target+" "+A)
    result["execution"] = "PASS"


def negative_checks():
    passed = []
    for fmt in WIDTH:
        section, ids = catalog(fmt)
        rec = model(section["objects"], {MAIN: ids["C"], A: MAIN, "HEAD": MAIN}, A)
        first = f"{MAIN}\0{ids['C']}\0commit\0\n".encode()
        second = f"{A}\0{ids['C']}\0commit\0{MAIN}\n".encode()
        raw = first+second
        enumeration(raw, rec["named"])
        oid = ids["C"].encode()
        for key, data in {
            "missing": first, "duplicate": raw+first, "unexpected": raw.replace(A.encode(), b"bad"),
            "wrong target": first+second.replace(MAIN.encode(), B.encode()),
            "wrong id": raw.replace(oid, ids["P"].encode()), "short": raw.replace(oid, oid[:8]),
            "invalid": raw.replace(oid, b"g"*len(oid)), "type": raw.replace(b"commit", b"tag"),
            "delimiter": raw.replace(b"\0", b" "), "trailing": raw+b"\n", "LF": raw[:-1]
        }.items():
            try:
                enumeration(data, rec["named"])
            except ValueError:
                passed.append(fmt+"/"+key)
            else:
                raise AssertionError(key)
        for key, bad in [("immediate", B+"\n"), ("extra", MAIN+"\nextra")]:
            try:
                exact(bad.encode(), MAIN)
            except ValueError:
                passed.append(fmt+"/"+key)
            else:
                raise AssertionError(key)
        chain = {MAIN: ids["C"]}
        target = MAIN
        for i in range(1, 11):
            name = f"refs/heads/a{i}"
            chain[name] = target
            target = name
            try:
                resolve(chain, name)
            except ValueError:
                require(i > BOUND, "early rejection")
                passed.append(fmt+"/bound"+str(i))
            else:
                require(i <= BOUND, "late rejection")
    return passed


def summarize(results, family):
    # Record all successful depths so a gap cannot be hidden by a maximum.
    depths = {key: [] for key in ("construction", "immediate", "recursive", "rev", "show",
                                  "ordinary_named_set", "show_head_set", "coverage")}
    for depth in range(1, 11):
        row = results[f"D{depth:02}-{family}"]
        if row["execution"] != "PASS" or row["construction"] != "established":
            continue
        for key in depths:
            if key in ("construction", "immediate"):
                passed = True
            elif key == "ordinary_named_set":
                passed = row["enumeration"]["complete"]
            elif key == "show_head_set":
                passed = not row["show_head_omitted"]
            elif key == "coverage":
                passed = row[key]
            else:
                passed = not row[key]
            if passed:
                depths[key].append(depth)
    return depths


def collect(report, executable):
    global streams, deadline
    deadline = time.monotonic()+STAGE
    streams = report["streams"] = {}
    report["negative_checks"] = negative_checks()
    plans = {fmt: catalog(fmt) for fmt in WIDTH}
    for fmt, (section, _) in plans.items():
        report["formats"][fmt] = section
    path = shutil.which(executable)
    require(path, "Git unavailable")
    git = Path(path).resolve(strict=True)
    report.update(git=str(git), git_sha512=file_digest(git))
    try:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            meta = root / "metadata"
            meta.mkdir()
            report["commands"] = {}
            for key, args in [("version", ["--version"]), ("build", ["version", "--build-options"])]:
                row = report["commands"][key] = {}
                status, out, err = invoke(row, git, meta, args)
                if key == "build" and (status or out.count(b"\n") < 2):
                    report[key] = "UNAVAILABLE"
                    continue
                require(not status and not err and out.startswith(b"git version "), "version")
                report[key] = out.decode("ascii")
            for fmt, (section, ids) in plans.items():
                results = section["scenarios"] = {}
                fixtures = list(scenarios(section["objects"], ids))
                require(len(fixtures) == len(dict(fixtures)) == 30, "fixture count")
                for key, plan in fixtures:
                    result = results[key] = dict(id=key, expected=plan, execution="FAIL", candidate="unavailable")
                    try:
                        with tempfile.TemporaryDirectory(dir=root) as directory:
                            cwd = Path(directory) / fmt
                            cwd.mkdir()
                            exercise(git, cwd, fmt, section["objects"], plan, result,
                                     bool(re.match(r"git version 2[.]50[.]1\b", report["version"])))
                    except Exception as exc:
                        result.update(execution="FAIL", diagnostic=repr(exc))
                        print(fmt, key, exc, file=sys.stderr)
                section["successful_depths"] = {f: summarize(results, f) for f in ("named", "head")}
                section["execution"] = ("PASS" if all(r["execution"] == "PASS"
                                                     for r in results.values()) else "FAIL")
    finally:
        report["git_final_sha512"] = file_digest(git)
        require(report["git_final_sha512"] == report["git_sha512"], "Git digest changed")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--git", default="git", help="Git executable")
    cli.add_argument("--output", type=Path, required=True, help="new JSON file")
    args = cli.parse_args()
    docs = ["git-"+n for n in ("init", "config", "cat-file", "hash-object", "symbolic-ref",
                                "for-each-ref", "show-ref", "rev-parse", "update-ref", "version")]
    report = dict(requirement="RCT-006", scope="exploratory", schema="reference-state-v1",
                  started=now(), execution="FAIL", formats={}, stage_seconds=STAGE,
                  git_file_limit=FILE_LIMIT, git_address_limit=ADDRESS_LIMIT,
                  temporary_limit=TEMP_LIMIT, temporary_entries=TEMP_ENTRIES, stream_encoding="SHA512 -> base64(zlib(bytes))",
                  git=None, version=None, build=None, git_sha512=None, git_final_sha512=None,
                  system=platform.system(), release=platform.release(), machine=platform.machine(),
                  python=sys.version, implementation=platform.python_implementation(),
                  environment=ENV, repository_environment={"GIT_DIR": "."},
                  timeout_seconds=TIMEOUT, stream_limit=LIMIT, program_sha512=file_digest(Path(__file__)),
                  documentation=[f"https://github.com/git/git/blob/v2.43.0/Documentation/{name}.txt"
                                 for name in docs + ["gitrepository-layout", "revisions"]],
                  application_edge_limit=BOUND,
                  additional_manuals=[f"https://github.com/git/git/blob/v2.50.1/Documentation/{name}.adoc"
                                      for name in docs + ["gitrepository-layout", "revisions"]],
                  limitations=["Exploratory only. No admission or qualification.",
                               "Trusted Git, no OS sandbox, aggregate quota or dependency binding.",
                               "Known loose paths only. Physical discovery and other backends remain open.",
                               "Unsigned local fixtures only. No alternate stores or live changes."])
    try:
        with args.output.open("x", encoding="utf8") as target:
            try:
                if sys.platform == "linux" and hasattr(platform, "freedesktop_os_release"):
                    try:
                        report["distribution"] = platform.freedesktop_os_release().get("PRETTY_NAME")
                    except OSError:
                        report["distribution"] = "UNAVAILABLE"
                collect(report, args.git)
                if all(report["formats"][fmt]["execution"] == "PASS" for fmt in WIDTH):
                    for key, encoded in streams.items():
                        require(digest(zlib.decompress(base64.b64decode(encoded))) == key,
                                "evidence digest mismatch")
                    report["execution"] = "PASS"
            except Exception as exc:
                report["diagnostic"] = repr(exc)
                print(exc, file=sys.stderr)
            report["completed"] = now()
            json.dump(report, target, indent=2, sort_keys=True)
            target.write("\n")
    except OSError as exc:
        cli.error(str(exc))
    print(report["execution"], args.output)
    return int(report["execution"] != "PASS")


if __name__ == "__main__":
    sys.exit(main())
