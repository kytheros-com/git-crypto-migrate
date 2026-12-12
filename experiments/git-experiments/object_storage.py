"""Explore native Git object storage and binary retrieval in disposable repositories."""

import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import io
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
from typing import NamedTuple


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


@contextmanager
def check(section, name, *references):
    row = dict(id=name, references=references, outcome="UNAVAILABLE")
    section["tests"].append(row)
    try:
        yield row
    except (ValueError, OSError) as exc:
        row["outcome"] = "FAIL" if isinstance(exc, ValueError) else "UNAVAILABLE"
        row["diagnostic"] = str(exc)
        print(name, exc, file=sys.stderr)
        raise
    else:
        row["outcome"] = "PASS"


def invoke(row, git, cwd, args, data=b"", expected_status=0):
    """Feed fixed input from a file so only the two output pipes can block."""
    argv = [str(git), *args]
    row.update(argv=argv, expected_status=expected_status, observed_status=None)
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
                if err:
                    row["stderr"] = err.decode("utf8", "replace").replace(str(cwd), "<cwd>")
    if proc.returncode and any(marker in err for marker in
                               (b"unknown option", b"unknown hash algorithm",
                                b"unsupported object format", b"unknown hash")):
        raise OSError(f"unsupported Git invocation: {row.get('stderr')}")
    if expected_status is not None:
        require(proc.returncode == expected_status,
                f"Git exited {proc.returncode}: {row.get('stderr', '')}")
    else:
        require(proc.returncode >= 0, "Git terminated by signal")
    require(not err, "unexpected Git stderr")
    return bytes(out)


def frame(kind, payload):
    return kind.encode("ascii") + b" " + str(len(payload)).encode("ascii") + b"\0" + payload


def identifier(fmt, kind, payload):
    oid = hashlib.new(fmt, frame(kind, payload)).hexdigest()
    require(re.fullmatch("[0-9a-f]{%d}" % WIDTH[fmt], oid), "invalid independent ID")
    return oid


class Fixture(NamedTuple):
    name: str
    kind: str
    payload: bytes
    oid: str


def fixtures(fmt):
    items = []

    def add(name, kind, payload):
        oid = identifier(fmt, kind, payload)
        items.append(Fixture(name, kind, payload, oid))
        return oid

    add("blob-empty", "blob", b"")
    binary = add("blob-binary", "blob", b"\x00\xff\r\n")
    add("blob-all-bytes", "blob", bytes(range(256)))
    add("blob-text-unterminated", "blob", b"hello")
    add("blob-text-terminated", "blob", b"hello\n")
    tree = add("tree", "tree", b"100644 binary.dat\0" + bytes.fromhex(binary))
    commit = add("commit", "commit", (
        f"tree {tree}\n"
        "author Experiment Author <author@example.invalid> 1700000000 +0000\n"
        "committer Experiment Committer <committer@example.invalid> 1700000000 +0000\n"
        "\nExperimental root commit\n").encode("ascii"))
    add("tag", "tag", (
        f"object {commit}\ntype commit\ntag experimental-tag\n"
        "tagger Experiment Tagger <tagger@example.invalid> 1700000000 +0000\n"
        "\nExperimental annotated tag\n").encode("ascii"))
    require(len({x.oid for x in items}) == 8, "fixture ID collision")
    return items


def response(x):
    if x.kind == "missing":
        return x.oid.encode("ascii") + b" missing\n"
    return (f"{x.oid} {x.kind} {len(x.payload)}\n".encode("ascii")
            + x.payload + b"\n")


def parse(raw, requests):
    stream = io.BytesIO(raw)
    for x in requests:
        line = stream.readline(128)
        if x.kind == "missing":
            require(line == x.oid.encode("ascii") + b" missing\n", "bad missing record")
            continue
        match = re.fullmatch(rb"([0-9a-f]+) (blob|tree|commit|tag) (0|[1-9][0-9]*)\n", line)
        require(match, "invalid information line")
        oid, kind, size = match.groups()
        require(oid == x.oid.encode("ascii"), "unexpected ID")
        require(kind == x.kind.encode("ascii"), "unexpected type")
        count = int(size)
        require(count == len(x.payload), "unexpected size")
        payload = stream.read(count)
        require(len(payload) == count, "truncated payload")
        require(payload == x.payload, "different payload")
        require(stream.read(1) == b"\n", "missing payload delimiter")
    require(not stream.read(1), "trailing bytes")


def synthetic(section, x, other):
    good = response(x)
    head, body = good.split(b"\n", 1)
    cases = {
        "invalid-line": b"?\n" + body,
        "wrong-id": good.replace(x.oid.encode(), other.oid.encode(), 1),
        "wrong-type": good.replace(b"blob", b"tree", 1),
        "invalid-size": head[:-1] + b"-1\n" + body,
        "excessive-size": head[:-1] + b"999999999999\n" + body,
        "truncated": good[:-2],
        "no-delimiter": good[:-1],
        "trailing": good + b"x",
        "wrong-content": good[:-2] + b"x\n",
    }
    for name, raw in cases.items():
        with check(section, "synthetic/" + name, "RCT-003") as row:
            row.update(response_hex=raw.hex(), fixture=x.name)
            try:
                parse(raw, [x])
            except ValueError as exc:
                row["rejection"] = str(exc)
            else:
                raise ValueError("accepted malformed record")


def batch(section, git, cwd, name, requests):
    with check(section, name, "RCT-002", "RCT-003") as row:
        expected = b"".join(map(response, requests))
        data = b"".join(x.oid.encode("ascii") + b"\n" for x in requests)
        negative = any(x.kind == "missing" for x in requests)
        row.update(requests=[x.name for x in requests], expected_length=len(expected),
                   expected_sha512=digest(expected))
        if negative:
            row["expected_hex"] = expected.hex()
        raw = invoke(row, git, cwd, ["cat-file", "--batch"], data, None if negative else 0)
        row["exact"] = raw == expected
        if negative or not row["exact"]:
            row["observed_hex"] = raw.hex()
        parse(raw, requests)
        require(row["exact"], "batch bytes differ")


def experiment(section, git, cwd):
    fmt = section["requested"]
    with check(section, "reference", "RCT-002", "OCV-001") as row:
        items = fixtures(fmt)
        row.update(expected_ids=VECTORS[fmt], calculated_ids=[x.oid for x in items[:2]])
        require(frame("blob", b"").hex() == "626c6f62203000", "empty frame mismatch")
        require(tuple(row["calculated_ids"]) == VECTORS[fmt], "OCV-001 mismatch")
    synthetic(section, items[1], items[0])
    with check(section, "init", "RCT-001") as row:
        cwd.mkdir()
        raw = invoke(row, git, cwd, ["-c", "init.defaultBranch=main", "init", "--bare",
                                     "--template=", "--object-format=" + fmt])
        row["normalized_stdout"] = raw.replace(os.fsencode(cwd), b"<cwd>").decode("ascii")
        require(raw == b"Initialized empty Git repository in " + os.fsencode(cwd) + b"/\n",
                "unexpected initialization message")
        require(not (cwd / "hooks").exists() and not (cwd / "info").exists(),
                "unexpected template directories")
    with check(section, "format", "RCT-001") as row:
        raw = invoke(row, git, cwd, ["rev-parse", "--show-object-format"])
        section["observed"] = raw.removesuffix(b"\n").decode("ascii")
        if raw == b"--show-object-format\n":
            raise OSError("unsupported --show-object-format echoed by Git")
        require(raw == fmt.encode("ascii") + b"\n", "unsupported or mismatched format query")
    with check(section, "bare", "RCT-001") as row:
        require(invoke(row, git, cwd, ["rev-parse", "--is-bare-repository"]) == b"true\n",
                "not a bare repository")
    with check(section, "empty", "RCT-001") as row:
        require(invoke(row, git, cwd, ["cat-file", "--batch-all-objects", "--batch-check"])
                == b"", "nonempty initial inventory")
    for x in items:
        with check(section, "write/" + x.name, "RCT-002") as row:
            row.update(kind=x.kind, length=len(x.payload), payload_hex=x.payload.hex(),
                       expected_id=x.oid)
            raw = invoke(row, git, cwd, ["hash-object", "-w", "--stdin", "--literally",
                                         "-t", x.kind], x.payload)
            row["observed_hex"] = raw.hex()
            require(re.fullmatch(rb"[0-9a-f]{%d}\n" % WIDTH[fmt], raw), "bad ID framing")
            row["observed_id"] = raw[:-1].decode("ascii")
            require(row["observed_id"] == x.oid, "write ID mismatch")
        batch(section, git, cwd, "read/" + x.name, [x])
    batch(section, git, cwd, "ordered", items)
    batch(section, git, cwd, "reverse-repeat", items[::-1] + [items[2]])
    missing = Fixture("missing", "missing", b"", "1" * WIDTH[fmt])
    require(missing.oid not in {x.oid for x in items}, "missing ID collision")
    section["missing_id"] = missing.oid
    batch(section, git, cwd, "missing", [missing])
    batch(section, git, cwd, "mixed", [items[0], missing, items[1]])


def collect(report, executable):
    path = shutil.which(executable)
    if not path:
        raise FileNotFoundError("Git executable unavailable")
    git = Path(path).resolve(strict=True)
    report["git"] = str(git)
    report["git_sha512"] = file_digest(git)
    try:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            metadata = root / "metadata"
            metadata.mkdir()
            for name, args in [("version", ["--version"]), ("build", ["version", "--build-options"])]:
                try:
                    with check(report, name) as row:
                        raw = invoke(row, git, metadata, args)
                        require(raw.startswith(b"git version ") and raw.endswith(b"\n"),
                                "unexpected version output")
                        if name == "build":
                            require(raw.count(b"\n") > 1, "no build details returned")
                        report[name] = raw.decode("utf8")
                except (OSError, ValueError):
                    if name == "build":
                        row["outcome"] = "UNAVAILABLE"
                    else:
                        report["outcome"] = row["outcome"]
            for section in report["formats"]:
                try:
                    experiment(section, git, root / section["requested"])
                except (OSError, ValueError) as exc:
                    section["diagnostic"] = str(exc)
                    section["outcome"] = "FAIL" if isinstance(exc, ValueError) else "UNAVAILABLE"
                else:
                    section["outcome"] = "PASS"
    finally:
        with check(report, "executable-recheck") as row:
            report["git_final_sha512"] = file_digest(git)
            require(report["git_final_sha512"] == report["git_sha512"], "Git digest changed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="new JSON file")
    parser.add_argument("--git", default="git", help="Git executable (default search PATH)")
    args = parser.parse_args()
    try:
        with args.output.open("x", encoding="utf8") as target:
            report = dict(
                schema="object-storage-v1", started=now(), tests=[], outcome="PASS",
                system=platform.system(), release=platform.release(), machine=platform.machine(),
                python=sys.version, implementation=platform.python_implementation(),
                environment=ENV, repository_environment={"GIT_DIR": "."},
                timeout_seconds=TIMEOUT, stream_limit=LIMIT,
                documentation=[f"https://github.com/git/git/blob/v2.43.0/Documentation/git-{cmd}.txt"
                               for cmd in ("init", "rev-parse", "hash-object", "cat-file")],
                limitations=["Git 2.43.0 reference only. Other versions require separate review.",
                             "Finite canonical loose fixtures only. No qualification or sandbox.",
                             "Digest endpoints do not bind intervening changes or dependencies.",
                             "Empty template semantics, init text, ID LF and missing status are empirical."],
                git=None, git_sha512=None, git_final_sha512=None, version=None, build=None,
                formats=[dict(requested=fmt, observed=None, outcome="UNAVAILABLE", tests=[])
                         for fmt in WIDTH])
            try:
                if sys.platform == "linux" and hasattr(platform, "freedesktop_os_release"):
                    try:
                        report["distribution"] = platform.freedesktop_os_release()["PRETTY_NAME"]
                    except (KeyError, OSError):
                        report["distribution"] = "UNAVAILABLE"
                report["program_sha512"] = file_digest(Path(__file__))
                collect(report, args.git)
            except (OSError, ValueError) as exc:
                report["diagnostic"] = str(exc)
                report["outcome"] = "FAIL" if isinstance(exc, ValueError) else "UNAVAILABLE"
                print(exc, file=sys.stderr)
            for section in report["formats"]:
                print(section["requested"], section["outcome"])
                if section["outcome"] != "PASS" and report["outcome"] != "FAIL":
                    report["outcome"] = section["outcome"]
            report["completed"] = now()
            json.dump(report, target, indent=2, sort_keys=True)
            target.write("\n")
    except OSError as exc:
        parser.error(str(exc))
    print(report["outcome"], args.output)
    return int(report["outcome"] != "PASS")


if __name__ == "__main__":
    sys.exit(main())
