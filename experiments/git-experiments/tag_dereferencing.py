"""Compare immediate and recursive Git tag observations in disposable repositories."""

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


def spelling(oid, mixed):
    changed = re.sub(rb"[a-f]", lambda m: m[0].upper(), oid, count=1) if mixed else oid.upper()
    require(changed != oid and changed.lower() == oid, "ineffective case mutation")
    require(not mixed or changed != oid.upper(), "mixed case needs two letters")
    return changed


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


REF = "refs/tags/probe"
STAR = "%(objectname) %(*objectname) %(*objecttype)"
FIELDS = "%(objectname) %(object) %(type)"
CHANGE = "188782ecb1d326ff724e41a77ea8ccb72f21ad44"


def fixture(fmt, key, depth):
    """Build a linear chain from the empty tree outward, before Git runs."""
    tree = native(fmt, "tree", b"")
    commit = native(fmt, "commit", b"tree " + tree["oid"].encode() + b"\n" + IDENTITY + b"\nP\n")
    objects = [tree, commit]
    for name in ("inner", "middle")[:depth-1] + ("outer",):
        target = objects[-1]
        token = target["oid"].encode()
        declared = target["kind"]
        tagger, message = TAGGER, name.encode()
        if name == "outer":
            message = b"fixture"
            if key == "A01":
                tagger = b""
            if key == "A05":
                declared = "blob"
            if key in ("H05", "H06", "upper-nested", "mixed-nested"):
                token = spelling(token, key in ("H06", "mixed-nested"))
        payload = (b"object " + token + b"\ntype " + declared.encode() + b"\ntag "
                   + name.encode() + b"\n" + tagger + b"\n" + message + b"\n")
        objects.append(native(fmt, "tag", payload))
    require(len({o["oid"] for o in objects}) == len(objects), "fixture collision")
    return dict(id=key, depth=depth, objects=objects, immediate=target["oid"],
                actual_type=target["kind"], declared_type=declared, header_id=token.decode(),
                physical_endpoint=commit["oid"], valid_type=declared == target["kind"],
                execution="FAIL")


def catalog(fmt):
    return [fixture(fmt, key, depth) for key, depth in (
        ("K04", 1), ("K05", 2), ("triple", 3), ("A01", 2), ("A05", 1),
        ("H05", 1), ("H06", 1), ("upper-nested", 2), ("mixed-nested", 2))]


def exercise(run, fmt, item):
    run.exact("init", ["init", "--quiet", "--bare", "--template=", "--object-format=" + fmt])
    run.exact("format", ["rev-parse", "--show-object-format"], fmt.encode() + b"\n")
    run.exact("bare", ["rev-parse", "--is-bare-repository"], b"true\n")
    run.exact("empty", ["cat-file", "--batch-all-objects", "--batch-check"])
    objects = item["objects"]
    for i, obj in enumerate(objects):
        oid, kind = obj["oid"], obj["kind"]
        payload = bytes.fromhex(obj["payload_hex"])
        request = oid.encode() + b"\n"
        batch = f"{oid} {kind} {len(payload)}\n".encode() + payload + b"\n"
        obj["expected_batch_sha512"] = digest(batch)
        run.exact(f"write/{i}", ["hash-object", "-w", "--stdin", "--literally", "-t", kind],
                  request, payload)
        run.exact(f"read/{i}", ["cat-file", "--batch"], batch, request)
        obj["physical"] = "exact"

    outer = objects[-1]["oid"]
    endpoint = item["physical_endpoint"]
    views = item["views"] = {}

    def compare(key, args, alternatives):
        status, out, err = run.call(key, args)
        matches = [label for label, data in alternatives.items() if data == out]
        views[key] = dict(expected_hex={k: v.hex() for k, v in alternatives.items()},
                          matches=matches if not status else [],
                          outcome="rejected" if status else "matched" if matches else "different")
        if status:
            require(err and not out, key + " unexplained rejection")
        else:
            require(not err, key + " unexpected diagnostics")

    def line(target, kind):
        return f"{outer} {target} {kind}\n".encode()

    run.exact("ref", ["update-ref", "--no-deref", REF, outer])
    compare("star", ["for-each-ref", "--format=" + STAR, REF], {
        "immediate": line(item["immediate"], item["actual_type"]),
        "endpoint": line(endpoint, "commit")})
    compare("headers", ["for-each-ref", "--format=" + FIELDS, REF], {
        "literal": line(item["header_id"], item["declared_type"]),
        "lowercase": line(item["immediate"], item["declared_type"])})
    compare("peel", ["rev-parse", "--verify", outer + "^{}"],
            {"physical_endpoint": endpoint.encode() + b"\n"})

    # Reachability has no ordering contract. Check each suffix independently.
    for i in range(2, len(objects)):
        key = f"walk/{i}"
        status, out, err = run.call(key, ["rev-list", "--objects", "--no-object-names",
                                          objects[i]["oid"]])
        expected = sorted(o["oid"] for o in objects[:i + 1])
        view = views[key] = dict(expected_ids=expected, outcome="rejected")
        if status:
            require(err, "unexplained traversal failure")
            continue
        require(not err and re.fullmatch(rb"(?:[0-9a-f]{%d}\n)+" % WIDTH[fmt], out),
                "malformed traversal response")
        observed = out.decode("ascii").splitlines()
        view.update(observed_ids=observed, outcome="matched" if sorted(observed) == expected
                    else "different")

    item["walks_match"] = all(view["outcome"] == "matched" for key, view in views.items()
                              if key.startswith("walk/"))
    for key, view in views.items():
        negative = item["id"] == "A05" and key != "headers"
        require(view["outcome"] == "matched" or (negative and view["outcome"] == "rejected"),
                key + " unexpected observation")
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
                    cases = section["fixtures"] = catalog(fmt)
                    for item in cases:
                        try:
                            with tempfile.TemporaryDirectory(dir=root) as directory:
                                cwd = Path(directory) / fmt
                                cwd.mkdir()
                                exercise(Run(git, cwd, item), fmt, item)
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
    docs = ["git-" + name for name in ("init", "hash-object", "cat-file", "rev-list",
                                      "rev-parse", "update-ref", "for-each-ref")]
    report = dict(requirement="RCT-004", scope="exploratory", schema="tag-dereferencing-v1",
                  upstream_change=CHANGE, first_candidate="2.44.0-rc0", first_stable="2.44.0",
                  started=now(), execution="FAIL", formats={},
                  git=None, version=None, build=None, git_sha512=None, git_final_sha512=None,
                  system=platform.system(), release=platform.release(), machine=platform.machine(),
                  python=sys.version, implementation=platform.python_implementation(),
                  environment=ENV, repository_environment={"GIT_DIR": "."},
                  timeout_seconds=TIMEOUT, stream_limit=LIMIT, program_sha512=file_digest(Path(__file__)),
                  documentation=[f"https://github.com/git/git/blob/v{version}/Documentation/{name}.{ext}"
                                 for version, ext in (("2.43.0", "txt"), ("2.50.1", "adoc"))
                                 for name in docs + ["revisions", "rev-list-options"]],
                  limitations=["RCT-004 exploration only. No admission or qualification.",
                               "Header extraction alone does not establish native interpretation.",
                               "Peeling alone cannot establish immediate targets.",
                               "Reachability sets are not edge lists. Non-lowercase IDs remain blocked.",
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
