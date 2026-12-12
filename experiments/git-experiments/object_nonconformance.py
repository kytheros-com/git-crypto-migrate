"""Observe historical and malformed Git objects in disposable repositories."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import selectors
import shutil
import subprocess
import sys
import tempfile
import time


TIMEOUT = 10
LIMIT = 16384
WIDTH = {"sha1": 40, "sha256": 64}
VECTORS = {
    "sha1": ("e69de29bb2d1d6434b8b29ae775ad8c2e48c5391",
             "00822ce7dfc6f27759b94e2c7dfd26f25afbac9d"),
    "sha256": ("473a0f4c3be8a93681a267e3b1e9a7dcda1185436fe141f7749120a303721813",
               "c91e299ceb108a892b1bc9df9571128d27f635aa72356ce213c715189460e2ea"),
}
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
    row.update(argv=argv, stdin_hex=data.hex(), observed_status=None)
    env = {k: str(cwd.parent) if v == "<root>" else v for k, v in ENV.items()}
    if cwd.name in WIDTH:
        env["GIT_DIR"] = "."
    with tempfile.TemporaryFile(dir=cwd.parent) as source, selectors.DefaultSelector() as sel:
        source.write(data)
        source.seek(0)
        end = time.monotonic() + TIMEOUT
        with subprocess.Popen(argv, cwd=cwd, env=env, shell=False, stdin=source,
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
                if proc.poll() is None:
                    proc.kill()
                    proc.wait()
                row.update(observed_status=proc.returncode, stdout_length=len(out),
                           stdout_sha512=digest(out), stderr_length=len(err))
                row.update(stdout_hex=out.hex(), stderr_hex=err.hex(), stderr_sha512=digest(err))
    require(not re.search(rb"out of memory|No space left on device|Permission denied|"
                          rb"Input/output error|Too many open files|unable to fork", err, re.I),
            "Git resource or operating system error")
    require(proc.returncode >= 0, f"Git terminated by signal {-proc.returncode}")
    if args != ["version", "--build-options"]:
        require(proc.returncode not in (126, 127, 129), "command unavailable or usage error")
    return proc.returncode, bytes(out), bytes(err)


def native(fmt, kind, payload):
    framed = f"{kind} {len(payload)}".encode("ascii") + b"\0" + payload
    oid = hashlib.new(fmt, framed).hexdigest()
    require(re.fullmatch("[a-f0-9]{%d}" % WIDTH[fmt], oid), "invalid ID width")
    return dict(kind=kind, payload_hex=payload.hex(), length=len(payload), oid=oid)


AUTHOR = b"author Example <a@example.invalid> 1700000000 +0000\n"
COMMITTER = b"committer Example <c@example.invalid> 1700000000 +0000\n"
TAGGER = b"tagger Example <t@example.invalid> 1700000000 +0000\n"
IDENTITY = AUTHOR + COMMITTER
CONTROL = "CONFORMING"
PRESERVE = "NONCONFORMING_TRANSFORMABLE subject to OC-003"
UNSUPPORTED = "PARSEABLE_UNSUPPORTED"
MALFORMED = "UNPARSEABLE"
BLOCK = "block"


def spelling(oid, mixed):
    changed = re.sub(rb"[a-f]", lambda m: m[0].upper(), oid, count=1) if mixed else oid.upper()
    require(changed != oid and changed.lower() == oid, "ineffective case mutation")
    require(not mixed or changed != oid.upper(), "mixed case needs two letters")
    return changed


def catalog(fmt):
    base, cases = {}, []

    def add(name, kind, payload, *needs):
        base[name] = dict(native(fmt, kind, payload), needs=needs)
        return base[name]["oid"].encode("ascii")

    add("X", "blob", b"X\n")
    add("Y", "blob", b"Y")
    empty = add("E", "tree", b"")
    tree = b"tree " + empty + b"\n"
    p = add("P", "commit", tree + IDENTITY + b"\nP\n", "E")
    q = add("Q", "commit", tree + IDENTITY + b"\nQ\n", "E")
    add("I", "tag", b"object " + p + b"\ntype commit\ntag inner\n" + TAGGER + b"\ninner\n", "P")
    require(len({v["oid"] for v in base.values()}) == len(base), "prerequisite collision")

    def case(key, recipe, disposition, kind, payload, needs, edges):
        rule = {"tree": "OC-005", "commit": "OC-006/007", "tag": "OC-006/008"}[kind]
        obj = native(fmt, kind, payload)
        require(obj["oid"] not in {v["oid"] for v in base.values()}, "fixture collision")
        cases.append(dict(obj, id=key, rule=rule, recipe=recipe, disposition=disposition,
                          needs=sorted(set(needs)), relationships=edges))

    def entries(key, recipe, disposition, *parts):
        payload = b""
        edges = []
        for mode, name, target in parts:
            obj = base[target]
            raw = bytes.fromhex(obj["oid"])
            if key == "T12":
                require(b"\0" not in raw, "ambiguous missing delimiter")
            payload += mode + b" " + name + (b"" if key == "T12" else b"\0")
            payload += raw[:-1] if key == "T13" else raw
            edges.append(dict(mode=mode.decode(), name_hex=name.hex(), target=target,
                              oid=obj["oid"], actual_type=obj["kind"]))
        case(key, recipe, disposition, "tree", payload, [x[2] for x in parts], edges)

    a = (b"100644", b"a", "X")
    other = (b"100644", b"a", "Y")
    z = (b"100755", b"z", "X")
    entries("K01", "ordered files", CONTROL, a, z)
    entries("T01", "leading zero", PRESERVE, (b"0100644", b"a", "X"))
    entries("T02", "OCV-002 padded directory", PRESERVE, (b"00040000", b"\xff", "E"))
    entries("T03", "raw filename", CONTROL, (b"100644", b"\xff", "X"))
    entries("T04", "reverse order", PRESERVE, z, other)
    entries("T05", "duplicate name, distinct targets", PRESERVE, a, other)
    entries("T06", "duplicate name, distinct modes", PRESERVE, a, (b"100755", b"a", "X"))
    entries("T07", "OCV-003 order and duplicates", PRESERVE, z, other, (b"120000", b"a", "X"))
    for key, mode, target, why, policy in [
        ("T08", b"000040000", "E", "mode exceeds eight bytes", MALFORMED),
        ("T09", b"100648", "X", "invalid octal digit", MALFORMED),
        ("T10", b"100664", "X", "unsupported mode", UNSUPPORTED),
        ("T11", b"160000", "P", "external Gitlink despite local commit", BLOCK),
        ("T12", b"100644", "X", "omit NUL", MALFORMED),
        ("T13", b"100644", "X", "omit final ID byte", MALFORMED),
        ("T14", b"100644", "E", "file points to tree", BLOCK),
    ]:
        entries(key, why, policy, (mode, b"a", target))

    parent = b"parent " + p + b"\n"
    pair = parent + b"parent " + q + b"\n"

    def commit(key, recipe, policy, headers, parents=(), trees=("E",), separator=b"\n"):
        edges = dict(trees=[base[t]["oid"] for t in trees],
                     parents=[base[t]["oid"] for t in parents])
        case(key, recipe, policy, "commit", headers + separator + b"fixture\n",
             (*trees, *parents), edges)

    commit("K02", "root", CONTROL, tree + IDENTITY)
    commit("K03", "two parents", CONTROL, tree + pair + IDENTITY, "PQ")
    commit("C01", "repeat first parent", PRESERVE, tree + pair + parent + IDENTITY, "PQP")
    for key, recipe, identity in [
        ("C02", "no author", COMMITTER), ("C03", "no committer", AUTHOR),
        ("C04", "neither identity", b""), ("C05", "repeat author", AUTHOR + IDENTITY),
        ("C06", "repeat committer", IDENTITY + COMMITTER),
        ("C07", "UUCP bang path", IDENTITY.replace(b"a@example.invalid", b"host!user")),
        ("C08", "non-UTF-8 author", IDENTITY.replace(b"Example", b"Ex\xff", 1)),
        ("C09", "empty author continuation", AUTHOR + b" \n" + COMMITTER),
    ]:
        commit(key, recipe, PRESERVE, tree + identity)
    commit("O05", "combined OCV-005", PRESERVE, tree + pair + parent + b"author opaque\n \n", "PQP")
    commit("C10", "second tree", BLOCK, tree + tree + IDENTITY, trees=("E", "E"))
    commit("C11", "late parent", BLOCK, tree + AUTHOR + parent + COMMITTER, "P")
    commit("C12", "12-digit tree prefix", BLOCK, b"tree " + empty[:12] + b"\n" + IDENTITY)
    commit("C13", "split tree after 12 digits", BLOCK, tree[:17] + b"\n " + tree[17:] + IDENTITY)
    for key, line, policy in [("C14", b"unknown value", UNSUPPORTED),
                              ("C15", b"x_extra value", UNSUPPORTED),
                              ("C16", b"x_extra", MALFORMED)]:
        commit(key, "extra header " + repr(line), policy, tree + IDENTITY + line + b"\n")
    commit("C17", "orphan continuation", MALFORMED, b" orphan\n" + tree + IDENTITY)
    commit("C18", "omit empty separator", MALFORMED, tree + IDENTITY, separator=b"")

    def tag(key, recipe, policy, target="P", identity=TAGGER, token=None):
        obj = base[target]
        declared = "blob" if key == "A05" else obj["kind"]
        ref = b"object " + (token or obj["oid"].encode()) + b"\n"
        kind = b"type " + declared.encode() + b"\n"
        headers = kind + ref if key == "A04" else ref + kind
        edges = dict(immediate=obj["oid"], actual_type=obj["kind"], declared_type=declared,
                     peeled=p.decode())
        case(key, recipe, policy, "tag", headers + b"tag outer\n" + identity + b"\nfixture\n",
             [target], edges)

    tag("K04", "direct commit", CONTROL)
    tag("K05", "nested tag", CONTROL, "I")
    tag("A01", "OCV-014 nested without tagger", PRESERVE, "I", b"")
    tag("A02", "repeat tagger", PRESERVE, identity=TAGGER * 2)
    tag("A03", "opaque tagger", PRESERVE, identity=b"tagger opaque!\xff\n")
    tag("A04", "type precedes object", BLOCK)
    tag("A05", "declare commit as blob", BLOCK)
    for mixed in (False, True):
        style = "mixed" if mixed else "uppercase"
        policy = "block pending OC-007/008 qualification"
        commit("H02" if mixed else "H01", style + " tree", policy,
               tree.replace(empty, spelling(empty, mixed)) + IDENTITY)
        commit("H04" if mixed else "H03", style + " parent", policy,
               tree + parent.replace(p, spelling(p, mixed)) + IDENTITY, "P")
        tag("H06" if mixed else "H05", style + " object", policy, token=spelling(p, mixed))
    return base, cases


class Run:
    def __init__(self, git, cwd, record):
        self.git, self.cwd = git, cwd
        self.commands = record["commands"] = {}

    def call(self, key, args, data=b""):
        row = self.commands[key] = {}
        return invoke(row, self.git, self.cwd, args, data)

    def exact(self, key, args, expected=b"", data=b""):
        status, out, err = self.call(key, args, data)
        require((status, out, err) == (0, expected, b""), key + " unexpected response")

    def store(self, name, obj, result):
        payload = bytes.fromhex(obj["payload_hex"])
        oid, kind = obj["oid"].encode(), obj["kind"]
        status, out, err = self.call(name + "/write",
                                     ["hash-object", "-w", "--stdin", "--literally", "-t", kind],
                                     payload)
        result["storage"] = "rejected" if status else "accepted"
        if status:
            require(err and not out, "unexplained write failure")
            return
        result["returned_hex"] = out.hex()
        require(re.fullmatch(rb"[0-9a-f]{%d}\n" % len(oid), out), "invalid write response")
        result["returned_id"] = out[:-1].decode()
        result["identifier"] = "agreement" if out == oid + b"\n" else "disagreement"
        status, out, err_read = self.call(name + "/read", ["cat-file", "--batch"], oid + b"\n")
        expected = oid + b" " + kind.encode() + b" %d\n" % len(payload) + payload + b"\n"
        result["expected_batch_sha512"] = digest(expected)
        if status:
            require(err_read and not out, "unexplained read failure")
            result["retrieval"] = "rejected"
        else:
            result["retrieval"] = "agreement" if out == expected else "disagreement"
            header, _, body = out.partition(b"\n")
            parts = header.split(b" ")
            result["comparisons"] = dict(
                oid=parts[0] == oid, kind=parts[1:2] == [kind.encode()],
                length=parts[2:] == [str(len(payload)).encode()],
                payload=body[:-1] == payload, delimiter=body.endswith(b"\n"))
        require(not err and (status or not err_read), "unexpected storage or read diagnostics")
        require(result["identifier"] == "agreement", "identifier mismatch")
        require(result["retrieval"] != "disagreement", "physical response mismatch")


def fsck(run, key, roots):
    args = ["fsck", "--full", "--strict", "--no-reflogs", "--no-dangling", "--no-progress"]
    status, out, err = run.call(key, args + roots)
    findings = []
    for line in (out + b"\n" + err).splitlines():
        if not line:
            continue
        match = re.search(rb"^.* [0-9a-f]{40,64}: ([A-Za-z][A-Za-z0-9]+): ", line)
        findings.append(dict(line_hex=line.hex(), diagnostic=match[1].decode() if match else None,
                             context="reachability" if line.startswith(
                                 (b"dangling ", b"unreachable ", b"missing ", b"broken link"))
                             else "root" if roots[0].encode() in line else "other"))
    require(status < 128, "fatal fsck failure")
    require(not status or findings, "unexplained fsck failure")
    return dict(status=status, findings=findings)


def structural(run, item, width):
    oid, edges = item["oid"], item["relationships"]
    views = item["views"] = {}
    full = rb"[a-f0-9]{%d}" % width

    def observe(key, args, expected, grammar):
        status, out, err = run.call(key, args)
        view = views[key] = dict(expected_hex=expected.hex(), result="unavailable")
        if status:
            require(err, key + " failed without diagnostic")
            return
        require(re.fullmatch(grammar, out), key + " malformed response")
        view["result"] = "established" if out == expected else "different"
        if err:
            view["diagnostics"] = True

    if item["kind"] == "tree":
        expected = b""
        for entry in edges:
            mode = entry["mode"].lstrip("0").zfill(6)
            expected += (f'{mode} {entry["actual_type"]} {entry["oid"]}\t'.encode()
                         + bytes.fromhex(entry["name_hex"]) + b"\0")
        observe("entries", ["ls-tree", "-z", oid], expected,
                rb"(?:[0-7]+ (?:blob|tree|commit) " + full + rb"\t[^\0]+\0)*")
        if views["entries"]["result"] != "unavailable":
            output = bytes.fromhex(run.commands["entries"]["stdout_hex"])
            actual = []
            for record in output.split(b"\0")[:-1]:
                header, name = record.split(b"\t", 1)
                mode, kind, target = header.decode("ascii").split()
                actual.append(dict(mode=mode, actual_type=kind, oid=target, name_hex=name.hex()))
            views["entries"].update(
                observed=actual, same_count=len(actual) == len(edges),
                ordered_fields={k: [a[k] for a in actual] == [e[k] for e in edges]
                                for k in ("name_hex", "oid", "actual_type", "mode")})
    elif item["kind"] == "commit":
        observe("tree", ["rev-parse", "--verify", oid + "^{tree}"],
                edges["trees"][0].encode() + b"\n", full + b"\n")
        observe("parents", ["rev-list", "--parents", "--no-walk", oid],
                " ".join([oid] + edges["parents"]).encode() + b"\n",
                full + rb"(?: " + full + rb")*\n")
        if len(edges["trees"]) > 1 and views["tree"]["result"] == "established":
            views["tree"]["result"] = "insufficient"
    else:
        observe("peel", ["rev-parse", "--verify", oid + "^{}"],
                edges["peeled"].encode() + b"\n", full + b"\n")
        ref = "refs/tags/probe"
        status, out, err = run.call("ref", ["update-ref", "--no-deref", ref, oid])
        if status:
            require(err, "unexplained ref failure")
            views["immediate"] = dict(result="unavailable")
        else:
            require(not out and not err, "unexpected update-ref output")
            observe("immediate", ["for-each-ref", "--format=%(objectname) %(*objectname) %(*objecttype)", ref],
                    f'{oid} {edges["immediate"]} {edges["actual_type"]}\n'.encode(),
                    full + b" " + full + rb" (?:blob|commit|tree|tag)\n")
    results = [v["result"] for v in views.values()]
    if "different" in results:
        return "different"
    if all(r == "unavailable" for r in results):
        return "unavailable"
    if set(results) != {"established"} or item["id"] in ("T12", "T13"):
        return "insufficient"
    return "established"


def exercise(run, fmt, base, item):
    key = item["id"]
    run.exact("init", ["init", "--quiet", "--bare", "--template=", "--object-format=" + fmt])
    run.exact("format", ["rev-parse", "--show-object-format"], fmt.encode() + b"\n")
    run.exact("bare", ["rev-parse", "--is-bare-repository"], b"true\n")
    run.exact("empty", ["cat-file", "--batch-all-objects", "--batch-check"])
    ready = item["prerequisites"] = {}

    def prepare(name):
        if name in ready:
            return
        for child in base[name]["needs"]:
            prepare(child)
        ready[name] = {}
        run.store(name, base[name], ready[name])
        require(ready[name].get("retrieval") == "agreement", "prerequisite failure")

    for name in item["needs"]:
        prepare(name)
    baseline = item["baseline"] = fsck(run, "baseline", [base[n]["oid"] for n in ready])
    require(not baseline["status"] and not baseline["findings"], "unexpected prerequisite diagnostics")
    run.store("fixture", item, item)
    accepted = item["storage"] == "accepted"
    roots = [item["oid"]] if accepted else [base[n]["oid"] for n in ready]
    item["fsck"] = fsck(run, "fsck", roots)
    if accepted:
        item["structural"] = structural(run, item, WIDTH[fmt])
    exact = item["retrieval"] == "agreement" and item["structural"] == "established"
    if key.startswith("K"):
        require(exact and not item["fsck"]["status"] and not item["fsck"]["findings"],
                "canonical control failed")
        item["candidate"] = "control confirmed"
    elif key.startswith("H"):
        item["candidate"] = "unqualified regardless of Git behavior"
    elif item["disposition"] in (PRESERVE, CONTROL):
        item["candidate"] = "observed agreement only" if exact else "review interoperability gap"
    else:
        item["candidate"] = "blocked by application"
    item["question"] = {
        "H": "Does documented Git semantics support this exact embedded spelling across builds?",
        "T": "Does this ordered diagnostic view generalize beyond these specific physical bytes?",
        "C": "Do other builds expose the same edges despite parent rewriting and opaque headers?",
        "A": "Do other builds expose the same immediate target independently of recursive peeling?",
    }.get(key[0], "Is this observation reproducible across supported builds?")
    if item["retrieval"] == "rejected":
        raise ValueError("stored object could not be read back")
    item["execution"] = "PASS"


def collect(report, executable):
    path = shutil.which(executable)
    require(path, "Git unavailable")
    git = Path(path).resolve(strict=True)
    report.update(git=str(git), git_sha512=file_digest(git))
    try:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            meta = root / "metadata"
            meta.mkdir()
            runner = Run(git, meta, report)
            for key, args in [("version", ["--version"]), ("build", ["version", "--build-options"])]:
                status, out, err = runner.call(key, args)
                if key == "build" and (status or out.count(b"\n") < 2):
                    report[key] = "UNAVAILABLE"
                    continue
                require(not status and not err and out.startswith(b"git version "), "version unavailable")
                report[key] = out.decode("ascii", "backslashreplace")
            for fmt in WIDTH:
                section = report["formats"][fmt] = dict(execution="FAIL")
                try:
                    require(tuple(native(fmt, "blob", b)["oid"] for b in (b"", b"\x00\xff\r\n"))
                            == VECTORS[fmt], "OCV-001 mismatch")
                    base, cases = catalog(fmt)
                    ids = {f"{prefix}{i:02d}" for prefix, total in
                           [("K", 5), ("T", 14), ("C", 18), ("A", 5), ("H", 6)]
                           for i in range(1, total + 1)} | {"O05"}
                    require(len(cases) == len(ids) and {x["id"] for x in cases} == ids,
                            "incomplete catalog")
                    section.update(prerequisites=base, fixtures=cases)
                    for item in cases:
                        item.update(execution="FAIL", storage="unavailable", identifier="unavailable",
                                    retrieval="unavailable", structural="unavailable", candidate="unavailable")
                        try:
                            with tempfile.TemporaryDirectory(dir=root) as directory:
                                cwd = Path(directory) / fmt
                                cwd.mkdir()
                                exercise(Run(git, cwd, item), fmt, base, item)
                        except Exception as exc:
                            item.update(execution="FAIL", diagnostic=repr(exc))
                            print(fmt, item["id"], exc, file=sys.stderr)
                    if all(x["execution"] == "PASS" for x in cases):
                        section["execution"] = "PASS"
                    print(fmt, len(cases), section["execution"])
                except Exception as exc:
                    section["diagnostic"] = repr(exc)
                    print(fmt, exc, file=sys.stderr)
    finally:
        report["git_final_sha512"] = file_digest(git)
        require(report["git_final_sha512"] == report["git_sha512"], "Git digest changed")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--git", default="git", help="Git executable")
    cli.add_argument("--output", type=Path, required=True, help="new JSON file")
    args = cli.parse_args()
    docs = ["git-" + name for name in ("init", "hash-object", "cat-file", "ls-tree", "rev-list",
                                      "rev-parse", "fsck", "update-ref", "for-each-ref")]
    report = dict(requirement="RCT-004", scope="exploratory", schema="object-nonconformance-v1", started=now(), execution="FAIL", formats={},
                  git=None, version=None, build=None, git_sha512=None, git_final_sha512=None,
                  system=platform.system(), release=platform.release(), machine=platform.machine(),
                  python=sys.version, implementation=platform.python_implementation(),
                  environment=ENV, repository_environment={"GIT_DIR": "."},
                  timeout_seconds=TIMEOUT, stream_limit=LIMIT, program_sha512=file_digest(Path(__file__)),
                  documentation=[f"https://github.com/git/git/blob/v2.43.0/Documentation/{name}.txt"
                                 for name in docs + ["revisions", "rev-list-options"]],
                  limitations=["RCT-004 exploration only. No admission or qualification.",
                               "Rendered modes and rewritten parents may hide physical details.",
                               "Peeling alone cannot establish immediate targets.",
                               "Case semantics and portability beyond Git 2.43.0 remain open.",
                               "No OS sandbox or dependency binding. Only loose unsigned synthetic objects."])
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
