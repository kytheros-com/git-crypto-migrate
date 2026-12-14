"""Investigate HEAD, exact names and the files backend (RCT-007)."""

import argparse
import base64
import errno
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


def fingerprint(path):
    st = path.stat()
    return st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns


def invoke(row, git, cwd, args, data=b""):
    """Feed fixed input from a file so only the two output pipes can block."""
    global calls
    calls += 1
    require(calls <= 6000 and fingerprint(git) == identity, "process budget or executable change")
    argv = [os.fsencode(git), *map(os.fsencode, args)]
    require(len(data) <= LIMIT, "input limit")
    row.update(argv_hex=[v.hex() for v in argv], stdin=retain(data), observed_status=None)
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
    global volume
    volume += len(data)
    require(volume <= 16 * 1024**2, "aggregate evidence limit")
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


HEAD = b"HEAD"
LOCAL = b"refs/heads/"
MAIN = LOCAL + b"main"
ALT = LOCAL + b"future"
ALIAS = LOCAL + b"alias"
REMOTE = b"refs/remotes/origin/"
TAG = b"refs/tags/"
PAIRS = {
    "C01": (b"Alpha", b"alpha"),
    "C02": (b"caf\xc3\xa9", b"cafe\xcc\x81"),
    "C03": (b"topic", b"topic/sub"),
}
RAW = (b"raw-\x80", b"raw-\xff")
NAMES = {"N01": [LOCAL+b"group/topic", REMOTE+b"group/topic", TAG+b"group/light",
                 b"refs/notes/group/test"],
         "N02": [LOCAL+b"\xe9\x9b\xaa"], "N03": [LOCAL+PAIRS["C02"][0]],
         "N04": [LOCAL+PAIRS["C02"][1]], "N05-80": [LOCAL+RAW[0]],
         "N05-ff": [LOCAL+RAW[1]]}
FIELDS = "--format=%(refname)%00%(objectname)%00%(objecttype)"


def grammar(name):
    return (b"/" in name and name != b"@" and not name.endswith(b".")
            and b".." not in name and b"@{" not in name
            and all(c > 32 and c != 127 and c not in b"~^:?*[\\" for c in name)
            and all(part and not part.startswith(b".") and not part.endswith(b".lock")
                    for part in name.split(b"/")))


def admitted(name, kind):
    if not grammar(name):
        return False
    if name.startswith(TAG):
        return kind in ("commit", "tree", "blob", "tag")
    return name.startswith((LOCAL, b"refs/remotes/", b"refs/notes/")) and kind == "commit"


def negatives():
    yield from (b"main", b"/refs/heads/a", MAIN+b"/", LOCAL+b"/x", LOCAL+b".a/x",
                LOCAL+b"a.lock/x", MAIN+b".lock", MAIN+b".", LOCAL+b"a..b",
                LOCAL+b"a@{b", b"@")
    for c in b"\0\1\t\n\r\x1f\x7f ~^:?*[\\":
        yield LOCAL+b"a"+bytes([c])+b"b"


def entries(path):
    files = {}
    for base, _, names in os.walk(os.fsencode(path), onerror=raise_error):
        for name in names:
            full = os.path.join(base, name)
            require(stat.S_ISREG(os.lstat(full).st_mode), "unexpected fixture entry")
            with open(full, "rb") as source:
                data = source.read(8193)
            require(len(data) <= 8192 and len(files) < 64, "fixture file budget")
            files[os.path.relpath(full, os.fsencode(path))] = data
    return files


def raise_error(error):
    raise error


def hexmap(mapping):
    return {k.hex(): v.hex() for k, v in mapping.items()}


def storage(root):
    info = dict(root_hex=os.fsencode(root).hex(), device=root.stat().st_dev, probes={})
    for key in ("PC_NAME_MAX", "PC_PATH_MAX"):
        try:
            info[key] = os.pathconf(root, key)
        except (ValueError, OSError):
            info[key] = None
    fs = os.statvfs(root)
    info.update(block_size=fs.f_bsize, mount_flags=fs.f_flag)
    if sys.platform == "linux" and os.access("/proc/self/mountinfo", os.R_OK):
        with open("/proc/self/mountinfo", "rb") as mounts:
            rows = mounts.read(LIMIT).splitlines()
        matches = [line.split(b" - ")[1].split()[0] for line in rows
                   if line.split()[2] == b"%d:%d" % (os.major(info["device"]), os.minor(info["device"]))
                   and b" - " in line]
        info["mount_types_for_device"] = sorted(set(x.decode("ascii") for x in matches))
    for key, names in [("case", PAIRS["C01"]), ("unicode", PAIRS["C02"]), ("raw", RAW)]:
        for index, order in enumerate((names, names[::-1])):
            with tempfile.TemporaryDirectory(dir=root) as directory:
                trial = info["probes"][key+str(index)] = []
                wanted = {}
                for i, name in enumerate(order):
                    path = os.path.join(os.fsencode(directory), name)
                    wanted[name] = bytes([65+i])
                    rec = dict(request_hex=name.hex(), expected=hexmap(wanted))
                    trial.append(rec)
                    try:
                        with open(path, "xb") as dest:
                            dest.write(wanted[name])
                        rec["created"] = True
                    except OSError as exc:
                        require(exc.errno in NAME_ERRORS, "filesystem probe error")
                        rec.update(created=False, errno=exc.errno)
                    actual = entries(directory)
                    rec.update(actual=hexmap(actual), exact=actual == wanted)
    return info


NAME_ERRORS = (errno.EEXIST, errno.EINVAL, errno.EILSEQ, errno.ENAMETOOLONG)


def inventory(raw, width):
    records = {}
    if raw:
        require(raw.endswith(b"\n"), "missing LF")
        for line in raw[:-1].split(b"\n"):
            name, oid, kind = line.split(b"\0")
            require(name not in records and (name == HEAD or grammar(name)), "duplicate or invalid")
            require(len(oid) == width and re.fullmatch(b"[0-9a-f]+", oid), "object ID")
            records[name] = (oid, kind.decode("ascii"))
    return records


def packed(raw, expected, peels):
    """Strict fixture comparison only, including order, spacing and terminal LF."""
    lines = raw.split(b"\n")
    require(lines[0] == b"# pack-refs with: peeled fully-peeled sorted " and lines[-1] == b"",
            "packed header or LF")
    records = []
    pos = 1
    for name, oid in sorted(expected.items()):
        require(lines[pos] == oid+b" "+name, "packed record")
        pos += 1
        item = dict(name_hex=name.hex(), direct=oid.decode())
        if oid in peels:
            require(lines[pos] == b"^"+peels[oid], "peeled record")
            item["peeled"] = peels[oid].decode()
            pos += 1
        records.append(item)
    require(pos == len(lines)-1, "extra packed records")
    return dict(header_hex=lines[0].hex(), traits=lines[0].decode().split()[3:], records=records)


def line(value):
    return (b"ref: " if value.startswith(b"refs/") else b"")+value+b"\n"


def model(graph, objects):
    result = {}
    for name, value in graph.items():
        oid = value
        for _ in range(8):
            if oid is None or not oid.startswith(b"refs/"):
                break
            oid = graph.get(oid)
        if oid is None:
            require(name == HEAD and value.startswith(LOCAL) and value not in graph, "invalid unborn")
            kind = None
        else:
            kind = objects[oid.decode()]["kind"]
            require(kind == "commit" if name == HEAD else admitted(name, kind), "endpoint")
        if name == HEAD and value.startswith(b"refs/"):
            require(value.startswith(LOCAL), "HEAD namespace")
        result[name] = (oid, kind)
    return result


def endpoints(records):
    return {n.hex(): [oid.decode() if oid else None, kind] for n, (oid, kind) in records.items()}


def classify(target, oid, names):
    if target is None:
        return "detached" if oid else "invalid"
    if target not in names:
        return "invalid" if oid else "unborn"
    return "symbolic" if oid else "invalid"


def fixtures():
    for key in ("H01", "H02", "H03", "H04", "H05", "H06", "H07",
                "P01", "P02", "P03", "P04", "P05", "P06-symbolic",
                "P06-detached", "P06-unborn", "N01", "N02", "N03", "N04",
                "N05-80", "N05-ff", "E"):
        yield key, None
    for source in NAMES:
        if source != "N01":
            for family in ("N06", "N07"):
                yield family+"/"+source, None
    for key, pair in PAIRS.items():
        for i, order in enumerate((pair, pair[::-1])):
            for prefix in ("", "C04-"):
                yield prefix+key+"-"+str(i), tuple(LOCAL+n for n in order)


def exercise(git, cwd, fmt, objects, ids, key, pair, result, modern, section):
    commands = result["commands"] = []
    snapshots = result["snapshots"] = []
    graph = {HEAD: MAIN}
    loose = {}
    disk = {}
    p, c, inner, outer = (ids[k].encode() for k in ("P", "C", "inner", "outer"))
    peels = {inner: c, outer: c}
    rejected = []
    result["grammar"] = {}

    def call(*args, data=b""):
        row = {}
        commands.append(row)
        return invoke(row, git, cwd, list(args), data)

    def clean(*args, data=b""):
        status, out, err = call(*args, data=data)
        require(not status and not err, repr(args)+" failed or emitted diagnostics")
        return out

    def test(name):
        if name.hex() in result["grammar"]:
            return
        valid = grammar(name)
        rec = result["grammar"][name.hex()] = dict(
            independent=valid, argv=b"\0" not in name,
            admitted_types=[k for k in ("commit", "tag", "tree", "blob") if admitted(name, k)])
        if rec["argv"]:
            try:
                status, out, err = call("check-ref-format", name)
            except OSError as exc:
                require(exc.errno in (errno.EILSEQ, errno.EINVAL) and key.startswith(("N", "C")),
                        "unexpected check-ref-format error")
                commands[-1]["errno"] = exc.errno
                rec["argv"] = False
                return
            rec["git"] = status == 0
            require(status == int(not valid) and not out and not err, "grammar disagreement")

    def write(name, value, negative=False):
        if name != HEAD:
            test(name)
        symbolic = value.startswith(b"refs/")
        if symbolic:
            test(value)
        args = ("symbolic-ref", name, value) if symbolic else ("update-ref", "--no-deref", name, value)
        if any(v != HEAD and not result["grammar"][v.hex()]["argv"]
               for v in ([name, value] if symbolic else [name])):
            rejected.append(name.hex())
            return
        try:
            status, out, err = call(*args)
        except OSError as exc:
            require(exc.errno in NAME_ERRORS and key.startswith(("N", "C")), "argument failure")
            commands[-1]["errno"] = exc.errno
            status, out, err = 128, b"", b"argument unavailable"
        require(not out and ((status == 0 and not err) or (status in (1, 128) and err)), "writer")
        if negative:
            require(status and b"bad name" in err, "expected invalid-name refusal")
            return
        graph[name] = value
        if status:
            require(key.startswith(("N", "C")), "unexpected writer refusal")
            if "C03" in key:
                require(b"exists; cannot create" in err, "unexplained directory refusal")
            rejected.append(name.hex())
        if name != HEAD:
            loose[name] = value

    def pack(keep=False):
        require(not clean("pack-refs", "--all", *(["--no-prune"] if keep else [])), "pack output")
        for name, value in graph.items():
            if name != HEAD and not value.startswith(b"refs/"):
                disk[name] = value
                if not keep:
                    loose.pop(name, None)

    def observe(label, extra=()):
        """Compare each layer separately with the intended graph, even after refusal."""
        expected = model(graph, objects)
        ordinary = {n: v for n, v in expected.items() if n != HEAD}
        physical = entries(cwd/"refs")
        actual = {b"refs/"+n: v for n, v in physical.items()}
        wanted = {n: line(v) for n, v in loose.items()}
        require((cwd/"HEAD").stat().st_size <= 512, "HEAD budget")
        head = (cwd/"HEAD").read_bytes()
        snap = dict(label=label, command_start=len(commands), expected=endpoints(expected),
                    expected_loose=hexmap(wanted), loose=hexmap(actual),
                    expected_head_hex=line(graph[HEAD]).hex(), head_hex=head.hex(),
                    expected_packed={n.hex(): v.decode() for n, v in disk.items()},
                    overlaps_hex=[n.hex() for n in sorted(loose.keys() & disk.keys())],
                    rejected_hex=list(rejected))
        snapshots.append(snap)
        file = cwd/"packed-refs"
        require(file.exists() == bool(disk), "packed presence")
        if disk:
            require(file.stat().st_size <= 8192, "packed fixture budget")
            raw = file.read_bytes()
            snap["packed_hex"] = raw.hex()
            snap["packed"] = packed(raw, disk, peels)
        observed = inventory(clean("for-each-ref", FIELDS), WIDTH[fmt])
        snap["enumerated"] = endpoints(observed)
        checks = snap["checks"] = dict(physical=actual == wanted and head == line(graph[HEAD]),
                                       names=observed.keys() == ordinary.keys(),
                                       inventory=ordinary == observed)
        if key.startswith(("H", "P06")):
            code, output, err = call("show-ref", "--head")
            listed = sorted(oid+b" "+n+b"\n" for n, (oid, _) in expected.items() if oid)
            checks["show_head"] = (not err and code == int(not listed)
                                   and sorted(output.splitlines(keepends=True)) == listed)
        if modern:
            roots = inventory(clean("for-each-ref", "--include-root-refs", FIELDS), WIDTH[fmt])
            snap["roots"] = endpoints(roots)
            checks["roots"] = roots == {n: v for n, v in expected.items() if v[0]}
        queries = snap["queries"] = {}
        names = set(expected) | set(observed) | set(extra)
        if expected[HEAD][0] is None:
            names.add(graph[HEAD])
        for name in sorted(names):
            if result["grammar"].get(name.hex(), {}).get("argv") is False:
                queries[name.hex()] = dict(resolved=None, immediate_agrees=False,
                                           endpoint_agrees=False, unavailable="argv")
                continue
            oid, kind = expected.get(name, (None, None))
            value = graph.get(name, b"")
            immediate = value if value.startswith(b"refs/") else None
            status, out, err = call("symbolic-ref", "-q", "--no-recurse", name)
            require((status == 1 and not out or status == 0 and out.endswith(b"\n")
                     and grammar(out[:-1])) and not err, "symbolic response")
            symbolic_output = out
            target = None if status else out[:-1]
            status, out, err = call("rev-parse", "--verify", "--quiet", "--end-of-options", name)
            require((status == 1 and not out or status == 0 and len(out) == WIDTH[fmt]+1
                     and re.fullmatch(rb"[a-f0-9]+\n", out)) and not err, "revision response")
            resolved = None if status else out[:-1]
            status, out, err = call("show-ref", "--verify", "--quiet", name)
            require(status in (0, 1) and not out and not err, "verification response")
            native = clean("cat-file", "-t", resolved).decode("ascii") if resolved else None
            queries[name.hex()] = dict(expected_target_hex=immediate.hex() if immediate else None,
                target_hex=target.hex() if target else None, exists=status == 0,
                resolved=resolved.decode() if resolved else None, kind=native.rstrip("\n") if native else None,
                immediate_agrees=immediate_matches(symbolic_output, immediate),
                endpoint_agrees=(resolved == oid and status == int(not oid)
                                 and native == (kind+"\n" if kind else None)))
            if name == HEAD:
                snap["head_state"] = classify(target, resolved, observed)
                snap["expected_state"] = classify(immediate, oid, ordinary)
                checks["head"] = (snap["head_state"] == snap["expected_state"] and
                                  head == line(value) and resolved == oid and target == immediate)
        checks["immediate"] = all(q["immediate_agrees"] for q in queries.values())
        checks["endpoints"] = all(q["endpoint_agrees"] for q in queries.values())
        snap["exact"] = all(checks.values()) and not rejected
        return snap["exact"]

    require(not clean("init", "-q", "--bare", "--template=", "--initial-branch=main",
                      "--object-format="+fmt, *(["--ref-format=files"] if modern else [])), "init")
    require(clean("rev-parse", "--show-object-format") == fmt.encode()+b"\n", "format")
    if modern:
        require(clean("rev-parse", "--show-ref-format") == b"files\n", "backend")
    result["backend"] = "files query" if modern else "files inferred from layout only"
    if key in ("H05", "H07"):
        require(not clean("cat-file", "--batch-all-objects", "--batch-check"), "not empty")
    else:
        for oid, obj in objects.items():
            require(clean("hash-object", "-w", "--stdin", "-t", obj["kind"],
                          data=payload(obj)) == oid.encode()+b"\n", "native write")
        order = sorted(objects)
        raw = clean("cat-file", "--batch", data=b"".join(x.encode()+b"\n" for x in order))
        batch(fmt, objects, order, raw, commands[-1])
    test(MAIN)
    if key.startswith("H"):
        if key in ("H01", "H02", "H03"):
            write(MAIN, p if key == "H03" else c)
        if key == "H02":
            write(ALIAS, MAIN)
            write(HEAD, ALIAS)
        if key in ("H03", "H04"):
            write(HEAD, c)
        if key == "H06":
            write(ALT, p)
            write(TAG+b"nested", outer)
        if key == "H07":
            require(observe("initial"), "initial HEAD")
            write(HEAD, ALT)
    elif key.startswith("P"):
        write(MAIN, p)
        write(LOCAL+b"side", c)
        write(REMOTE+b"main", c)
        write(TAG+b"light", c)
        write(TAG+b"inner", inner)
        write(TAG+b"outer", outer)
        write(ALIAS, MAIN)
        write(REMOTE+b"HEAD", REMOTE+b"main")
        if key != "P01":
            pack(key == "P05")
        if key in ("P03", "P04"):
            require(observe("before update"), "packed baseline")
            write(MAIN if key == "P04" else LOCAL+b"new", c)
            if key == "P03":
                write(TAG+b"new", p)
        if key.startswith("P06"):
            write(HEAD, {"P06-symbolic": ALIAS, "P06-detached": c, "P06-unborn": ALT}[key])
    elif pair:
        first, second = pair
        write(first, p)
        baseline = observe("first", [second])
        if key.startswith("C04") and (rejected or not snapshots[-1]["checks"]["physical"]):
            result.update(execution="PASS", candidate="blocked", construction="no exact packing baseline")
            return
        if key.startswith("C04"):
            pack()
            observe("first packed", [second])
        write(second, c)
        both = observe("both")
        pair_queries = snapshots[-1]["queries"]
        result["both_exact"] = both
        if "C03" in key:
            require(baseline and rejected == [second.hex()] and not both, "directory conflict")
            graph.pop(second)
            loose.pop(second)
            rejected.clear()
            require(observe("unchanged after rejection", [second]), "conflict mutation")
            rejected.append(second.hex())
        elif not both or not baseline:
            # Only request a writer for an existing/aliasing endpoint.
            for i, name in enumerate(pair):
                if pair_queries[name.hex()]["resolved"]:
                    write(LOCAL+b"probe"+str(i).encode(), name)
                    observe("C05-"+str(i))
    elif key == "E":
        write(MAIN, p)
        for name in (b"refs/stash", b"refs/replace/test", b"outside/topic", b"refs/notes/test"):
            test(name)
        for name in negatives():
            require(not grammar(name), "negative grammar")
            test(name)
            if (name.startswith(LOCAL+b"a") and name.endswith(b"b")
                    and b".." not in name and b"\0" not in name):
                write(name, c, negative=True)
                require(observe("rejected "+name.hex()), "invalid writer mutation")
    else:
        if key in NAMES:
            for i, name in enumerate(NAMES[key]):
                write(name, p if i % 2 else c)
        else:
            family, source = key.split("/", 1)
            if section["scenarios"][source]["candidate"] != "exact":
                result.update(candidate="blocked", execution="PASS",
                              construction="not attempted after loose limitation")
                return
            name, = NAMES[source]
            write(name, c)
            if not rejected:
                write(ALIAS, name)
            if family == "N07" and observe("loose"):
                pack()
    if not pair:
        observe("final", [MAIN] if key == "H07" else [])
    exact = all(s["exact"] for s in snapshots)
    result["construction"] = "rejected" if rejected else "accepted"
    result["candidate"] = "exact" if exact else "blocked"
    if key == "E":
        result.update(candidate="blocked", construction="invalid names rejected")
    if key.startswith("C04"):
        result["loose_sequence"] = section["scenarios"][key[4:]]["candidate"]
        if result["loose_sequence"] != "exact":
            result["candidate"] = "blocked"
    require(exact or key.startswith(("C", "N")), "unexpected disagreement")
    result["execution"] = "PASS"


def negative_checks():
    results = []
    for fmt, width in WIDTH.items():
        oid = b"a"*width
        name = LOCAL+PAIRS["C02"][0]
        row = name+b"\0"+oid+b"\0commit\n"
        expected = {name: (oid, "commit")}
        require(inventory(row, width) == expected, "positive control")
        for label, raw in {
            "missing": b"", "duplicate": row*2, "unexpected": row.replace(name, ALT),
            "wrong tip": row.replace(oid, b"b"*width), "uppercase": row.replace(oid, oid.upper()),
            "short": row.replace(oid, oid[:-1]), "missing LF": row[:-1],
            "extra separator": row.replace(b"\0", b"\0\0"),
            "normalization": row.replace(name, LOCAL+PAIRS["C02"][1]),
            "case": row.replace(b"caf", b"Caf"), "placeholder": row+row.replace(name, MAIN)
        }.items():
            try:
                same = inventory(raw, width) == expected
            except ValueError:
                same = False
            require(not same, label)
            results.append(fmt+" "+label)
        peel = b"b"*width
        raw = b"# pack-refs with: peeled fully-peeled sorted \n"+oid+b" "+name+b"\n^"+peel+b"\n"
        packed(raw, {name: oid}, {oid: peel})
        for label, bad in [("truncated", raw[:-3]), ("bad peel", raw.replace(peel, oid))]:
            try:
                packed(bad, {name: oid}, {oid: peel})
            except ValueError:
                results.append(fmt+" "+label)
            else:
                raise ValueError(label)
        require(classify(MAIN, None, {}) == "unborn" and
                classify(MAIN, None, {MAIN}) != "unborn" and
                classify(None, None, {}) != "unborn", "classification")
        require(not immediate_matches(ALT+b"\n", MAIN), "wrong immediate")
        results.extend([fmt+" wrong immediate", fmt+" false unborn"])
    return results


def immediate_matches(actual, expected):
    return actual == (expected+b"\n" if expected is not None else b"")


def collect(report, executable):
    global streams, deadline, identity, calls, volume
    calls = volume = 0
    deadline = time.monotonic()+STAGE
    streams = report["streams"] = {}
    report["negative_checks"] = negative_checks()
    report["root_enumeration"] = "unavailable in 2.43 profile"
    plans = {fmt: catalog(fmt) for fmt in WIDTH}
    for fmt, (section, _) in plans.items():
        report["formats"][fmt] = section
    path = shutil.which(executable)
    require(path, "Git unavailable")
    git = Path(path).resolve(strict=True)
    identity = fingerprint(git)
    report["git_stat_dev_ino_size_mtime_ns_ctime_ns"] = identity
    report.update(git=str(git), git_sha512=file_digest(git))
    try:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            meta = root / "metadata"
            meta.mkdir()
            report["filesystem"] = storage(root)
            report["commands"] = {}
            for key, args in [("version", ["--version"]), ("build", ["version", "--build-options"])]:
                row = report["commands"][key] = {}
                status, out, err = invoke(row, git, meta, args)
                if key == "build" and (status or out.count(b"\n") < 2):
                    report[key] = "UNAVAILABLE"
                    continue
                require(not status and not err and out.startswith(b"git version "), "version")
                report[key] = out.decode("ascii")
            modern = report["version"].startswith("git version 2.50.1")
            require(modern or report["version"].startswith("git version 2.43.0"), "unprofiled Git")
            if modern:
                report["root_enumeration"] = "--include-root-refs"
            for fmt, (section, ids) in plans.items():
                results = section["scenarios"] = {}
                for key, pair in fixtures():
                    result = results[key] = dict(execution="FAIL", candidate="unavailable")
                    try:
                        with tempfile.TemporaryDirectory(dir=root) as directory:
                            cwd = Path(directory) / fmt
                            cwd.mkdir()
                            exercise(git, cwd, fmt, section["objects"], ids, key, pair, result,
                                     modern, section)
                    except Exception as exc:
                        result.update(execution="FAIL", candidate="unavailable", diagnostic=repr(exc))
                        print(fmt, key, exc, file=sys.stderr)
                section["counts"] = {state: sum(r["candidate"] == state for r in results.values())
                                     for state in ("exact", "blocked", "unavailable")}
                section["execution"] = "PASS" if all(r["execution"] == "PASS" for r in results.values()) else "FAIL"
    finally:
        report.update(processes=calls, evidence_bytes=volume)
        report["git_final_sha512"] = file_digest(git)
        require(report["git_final_sha512"] == report["git_sha512"]
                and identity == fingerprint(git), "Git changed")


def main():
    if ADDRESS_LIMIT:
        soft, hard = resource.getrlimit(resource.RLIMIT_AS)
        resource.setrlimit(resource.RLIMIT_AS, (min(soft, ADDRESS_LIMIT) if soft > 0 else ADDRESS_LIMIT, hard))
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--git", default="git", help="Git executable")
    cli.add_argument("--output", type=Path, required=True, help="new JSON file")
    args = cli.parse_args()
    docs = ["git-"+n for n in ("init", "config", "cat-file", "hash-object", "symbolic-ref",
                                "for-each-ref", "show-ref", "rev-parse", "update-ref", "version", "pack-refs", "check-ref-format")]
    report = dict(requirement="RCT-007", scope="exploratory", schema="reference-representation-v1",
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
                  application_edge_limit=8, process_limit=6000, evidence_limit=16777216,
                  additional_manuals=[f"https://github.com/git/git/blob/v2.50.1/Documentation/{name}.adoc"
                                      for name in docs + ["gitrepository-layout", "revisions"]],
                  limitations=["Exploratory only. No admission or qualification.",
                               "Trusted Git, no OS sandbox, aggregate quota or dependency binding.",
                               "Synthetic files layout only. Temporary storage does not qualify destination. Physical discovery and other backends remain open.",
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
