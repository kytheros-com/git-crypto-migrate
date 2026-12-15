"""RCT-012. Fixed Ubuntu synthetic fixtures and supervised fault injection."""
import argparse
import json
import mmap
import os
from pathlib import Path
import platform
import re
import resource
import selectors
import signal
import sys
import tempfile
import time
import traceback
import zlib

import execution_capture as cap

iso, inv, require = cap.iso, cap.inv, cap.require
clock = time.monotonic_ns
SECOND = 10**9
DEADLINE = SECOND // 2
CLEAN = 2 * SECOND
N = 4096
LIMITS = dict(stage_ns=iso.STAGE*SECOND, child_ns=DEADLINE, cleanup_ns=CLEAN,
              git_seconds=inv.TIMEOUT, stream=inv.LIMIT, total=iso.BUDGET, commands=iso.CAP,
              address=inv.ADDRESS_LIMIT, file=inv.FILE_LIMIT, temporary=inv.TEMP_LIMIT,
              entries=inv.TEMP_ENTRIES, report=32 << 20, reduced=N, descriptors=12)
MODULES = (__file__, cap.__file__, iso.__file__, cap.physical.__file__, inv.__file__)


def oid(fmt, body, kind="blob"):
    return cap.physical.native(fmt, kind, body)


def reply(key, body):
    return f"{key} blob {len(body)}\n".encode()+body+b"\n"


def classify(fmt, requests, expected, raw, required):
    if not all(re.fullmatch(rb"[0-9a-f]{%d}" % inv.WIDTH[fmt], k) for k in requests):
        return "invalid"
    negative = False
    for key in requests:
        head, lf, raw = raw.partition(b"\n")
        if not lf:
            return "protocol"
        if head == key+b" missing":
            negative = True
            continue
        body = expected.get(key.decode())
        if body is None or head != f"{key.decode()} blob {len(body)}".encode():
            return "protocol"
        if raw[:len(body)+1] != body+b"\n" or oid(fmt, body) != key.decode():
            return "protocol"
        raw = raw[len(body)+1:]
    if raw:
        return "protocol"
    if negative:
        return "disagreement" if required else "negative"
    return "complete"


def git(report, cwd, args, data=b""):
    before = sorted(os.listdir("/proc/self/fd"))
    start = clock()
    out = iso.run(report, cwd, args, data)
    elapsed = clock()-start
    require(elapsed < inv.TIMEOUT*SECOND, "Git envelope")
    after = sorted(os.listdir("/proc/self/fd"))
    require(before == after, "Git descriptor leak")
    report["commands"][-1].update(elapsed_ns=elapsed, descriptors=before, descriptors_after=after)
    return out


def live(report, root, fmt):
    blobs = {oid(fmt, b): b for b in (b"x\0\n", b"second")}
    absent = oid(fmt, b"absent")
    require(absent not in blobs, "collision")
    for style in ("empty", "pair", "dangling", "alternate"):
        cwd = root/(fmt+"-"+style)
        files = dict(HEAD=cap.PLACEHOLDER, config=iso.config(fmt, True))
        if style == "pair":
            files.update({iso.loose(k): zlib.compress(inv.frame("blob", v)) for k, v in blobs.items()})
        if style == "dangling":
            tree = b"100644 lost\0"+bytes.fromhex(absent)
            files[iso.loose(oid(fmt, tree, "tree"))] = zlib.compress(inv.frame("tree", tree))
        if style == "alternate":
            files["objects/info/alternates"] = b"../unused\n"
        cap.install(cwd, files)
        record = report["fixtures"][cwd.name] = dict(snapshot=iso.snapshot(cwd))
        store = cap.contents(cwd)
        del store["config"], store["HEAD"]
        try:
            evidence, bodies = cap.inspect_store(fmt, store)
        except ValueError as exc:
            require(style == "alternate" and str(exc) == "unsupported storage", "inspection")
            record.update(expected="unsupported", result="unsupported", reason=str(exc))
            continue
        record["copies"] = evidence["copies"]
        missing = sorted({e["oid"] for kind, body in bodies.values()
                          for e in cap.physical.edges(fmt, kind, body)} - bodies.keys())
        if style == "dangling":
            require(missing == [absent], "missing target")
            record.update(expected="inconsistent", result="inconsistent", missing=missing)
            continue
        oracle = blobs if style == "pair" else {}
        require(not missing and bodies == {k: ("blob", v) for k, v in oracle.items()}, "fixture")
        listing = git(report, cwd, ["cat-file", "--batch-all-objects", "--batch-check"])
        require(listing == b"".join(reply(k, oracle[k]).split(b"\n")[0]+b"\n"
                                    for k in sorted(oracle)), "E != L")
        ids = [k.encode() for k in sorted(bodies)]
        bad = absent.encode()
        cases = [("inventory", ids, "complete"), ("absent", [bad], "negative")]
        if ids:
            cases.append(("injected-required", ids+[bad], "disagreement"))
            for name, token in zip(("short", "long", "nonhex", "blank", "extra", "wrong-format"),
                                   (bad[:-1], bad+b"a", b"g"+bad[1:], b"", bad+b" extra",
                                    b"a"*(104-len(bad)))):
                require(classify(fmt, [token], oracle, b"", False) == "invalid", name)
                cases.append((name, [token], "invalid"))
        for name, keys, wanted in cases:
            raw = git(report, cwd, ["cat-file", "--batch"], b"".join(k+b"\n" for k in keys))
            result = classify(fmt, keys, oracle, raw, name != "absent")
            require(result == wanted, name)
            if result == "invalid":
                require(raw == keys[0]+b" missing\n", name)
            report["commands"][-1].update(case=name, expected=wanted, result=result)
        record.update(expected="equal", result="equal")
    return blobs


def write(fd, data):
    while data:
        data = data[os.write(fd, data):]


def emit(mode, size, out, err):
    if mode == "file":
        signal.signal(signal.SIGXFSZ, signal.SIG_IGN)
        resource.setrlimit(resource.RLIMIT_FSIZE, (N, N))
        write(os.open("data", os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), b"x"*size)
    elif mode == "storage":
        for name, count in (("a", 2048), ("b", size-2048)):
            Path(name).write_bytes(b"x"*count)
    elif mode == "fds":
        resource.setrlimit(resource.RLIMIT_NOFILE, (12, 12))
        for i in range(3, size):
            require(os.open("/dev/null", os.O_RDONLY) == i, "descriptor")
    elif mode == "memory":
        resource.setrlimit(resource.RLIMIT_AS, (64 << 20,)*2)
        with mmap.mmap(-1, size) as area:
            area[0] = 1
    elif mode == "blocked":
        iso.libc.socket(0, 1, 0)
        os._exit(121)
    for i in range(0, max(len(out), len(err)), 1024):
        write(1, out[i:i+1024])
        write(2, err[i:i+1024])
    if mode == "early":
        os.kill(os.getpid(), signal.SIGKILL)
    if mode == "stall-exit":
        os.close(1)
        os.close(2)
    if mode.startswith("stall"):
        time.sleep(4)
    os._exit(7 if mode in ("nonzero", "failed-negative") else 0)


def spawn(cwd, mode, size, out, err):
    pipes = [os.pipe(), os.pipe()]
    pid = os.fork()
    if not pid:
        try:
            os.chdir(cwd)
            os.dup2(os.open("/dev/null", os.O_RDONLY), 0)
            for i, (_, w) in enumerate(pipes, 1):
                os.dup2(w, i)
            os.closerange(3, resource.getrlimit(resource.RLIMIT_NOFILE)[0])
            iso.restrict(cwd, mode in ("file", "storage"))
            try:
                emit(mode, size, out, err)
            except OSError as exc:
                write(2, str(exc.errno).encode())
                os._exit(9)
        except BaseException:
            os._exit(120)
    for _, w in pipes:
        os.close(w)
    return pid, [r for r, _ in pipes]


def observe(cwd, mode, size, out, err, limit):
    start = clock()
    pid, readers = spawn(cwd, mode, size, out, err)
    born = clock()-start
    data = [bytearray(), bytearray()]
    eof = [False, False]
    stop = None
    done = 0
    with selectors.DefaultSelector() as sel:
        try:
            for i, fd in enumerate(readers):
                sel.register(fd, selectors.EVENT_READ, i)
            while True:
                left = DEADLINE-(clock()-start)
                if left <= 0:
                    stop = "timeout"
                    break
                if not sel.get_map():
                    done, status = os.waitpid(pid, os.WNOHANG)
                    if done:
                        break
                    time.sleep(.001)
                    continue
                for key, _ in sel.select(left/SECOND):
                    i = key.data
                    chunk = os.read(key.fd, limit+1-len(data[i]))
                    if not chunk:
                        sel.unregister(key.fd)
                        eof[i] = True
                    data[i].extend(chunk)
                    if len(data[i]) > limit:
                        stop = "overflow"
                        break
                if stop:
                    break
        finally:
            elapsed = clock()-start
            for fd in readers:
                os.close(fd)
            if not done:
                os.kill(pid, signal.SIGKILL)
                while True:
                    done, status = os.waitpid(pid, os.WNOHANG)
                    if done:
                        break
                    require(clock()-start-elapsed < CLEAN, "bounded reap failed")
                    time.sleep(.001)
    return dict(spawn_ns=born, elapsed_ns=elapsed, reap_ns=clock()-start-elapsed,
                stdout=inv.retain(data[0]), stderr=inv.retain(data[1]), eof=eof,
                stop=stop, kill_sent=bool(stop), wait=status), bytes(data[0]), bytes(data[1])


def trial(report, root, name, wanted, out=b"", err=b"", mode="send", size=0,
          fmt=None, blobs=None, limit=N):
    rows = report["faults"]
    require(len(rows)+len(report["commands"])+8 < iso.CAP and time.monotonic() < inv.deadline, "stage")
    descriptors = sorted(os.listdir("/proc/self/fd"))
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        cwd = Path(tmp)
        row, raw, diagnostic = observe(cwd, mode, size, out, err, limit)
        report["bytes"] += len(raw)+len(diagnostic)
        require(report["bytes"] <= iso.BUDGET, "total")
        sample = {}
        inv.check_storage(root, sample)
        files = iso.snapshot(cwd)
        used = sum(p.stat().st_size for p in cwd.iterdir())
        status = os.waitstatus_to_exitcode(row["wait"])
        if row["stop"] or used > N:
            result = "resource"
        elif status == -signal.SIGSYS:
            result = "isolation"
        elif status == 9 and diagnostic in (b"27", b"24", b"12"):
            result = "resource"
        elif status:
            result = "execution"
        elif diagnostic and mode != "meter":
            result = "indeterminate"
        elif fmt:
            result = classify(fmt, [k.encode() for k in sorted(blobs)], blobs, raw, True)
        else:
            result = "completed"
        cleanup = clock()
        if name == "sha1/nonzero":
            # Inject cleanup delay after a real primary error.
            time.sleep(.012)
    duration = clock()-cleanup
    if name == "sha1/nonzero":
        require(duration > 10**7, "late cleanup")
        report["late_cleanup"] = dict(primary=result, command=name, secondary="cleanup",
                                      elapsed_ns=duration, limit_ns=10**7, removed=not cwd.exists())
    after = sorted(os.listdir("/proc/self/fd"))
    require(not cwd.exists() and duration+row["reap_ns"] < CLEAN and
            after == descriptors, "cleanup")
    require(result == wanted and (row["stop"] == "timeout" or row["elapsed_ns"] < DEADLINE),
            (name, result, row))
    rows.append(dict(row, **sample, name=name, mode=mode, size=size, limit=limit, files=files, used=used,
                     stdout_length=len(raw), stderr_length=len(diagnostic),
                     cleanup_ns=duration, descriptors=descriptors, removed=True, after=after,
                     expected=wanted, result=result))


def protocol(report, root, fmt, blobs):
    a, b = sorted(blobs)
    first, second = reply(a, blobs[a]), reply(b, blobs[b])
    raw = first+second
    head, body = first.split(b"\n", 1)
    prefix = head.rsplit(b" ", 1)[0]+b" "
    faults = dict(header=head[:-1], payload=head+b"\n"+body[:-2],
                  framing=first[:-1]+second, surplus=raw+b"\n",
                  identity=b"0"*len(a)+raw[len(a):], kind=raw.replace(b"blob", b"tree", 1),
                  duplicate=first+first, omitted=first, reordered=second+first, extra=raw+first,
                  conversion=head+b"\n!"+body[1:]+second, partial_missing=a.encode()+b" missing")
    for name, number in (("length", b"2"), ("numeric", b"+3"), ("huge", b"18446744073709551616")):
        faults[name] = prefix+number+b"\n"+body+second
    for name, data in faults.items():
        trial(report, root, fmt+"/"+name, "protocol", data, fmt=fmt, blobs=blobs)
    for mode, wanted, data, err in (
            ("send", "complete", raw, b""), ("stderr", "indeterminate", raw, b"warning"),
            ("nonzero", "execution", raw, b"secondary diagnostic"),
            ("failed-negative", "execution", a.encode()+b" missing\n"+second, b""),
            ("early", "execution", first, b""), ("stall-output", "resource", head, b""),
            ("stall-exit", "resource", raw, b""), ("dual", "indeterminate", b"x"*65536, b"y"*65536)):
        trial(report, root, fmt+"/"+mode, wanted, data, err, mode, fmt=fmt, blobs=blobs,
              limit=65536 if mode == "dual" else N)


def budgets(r, root):
    trial(r, root, "blocked", "isolation", mode="blocked")
    for mode in ("stdout", "stderr", "storage", "file", "fds"):
        for d in (-1, 0, 1):
            size = (12 if mode == "fds" else N)+d
            trial(r, root, mode+str(d), "resource" if d > 0 else "completed",
                  b"x"*size if mode == "stdout" else b"", b"y"*size if mode == "stderr" else b"",
                  "meter" if mode in ("stdout", "stderr") else mode, size)
    for mib in (1, 65):
        trial(r, root, "memory"+str(mib), "resource" if mib > 1 else "completed",
              mode="memory", size=mib << 20)
    start = clock()
    total = 0
    for i, n in enumerate((N-1, 1, 1)):
        trial(r, root, "sum"+str(i), "completed", b"s"*n)
        total += r["faults"][-1]["stdout_length"]
        r["gates"].append(dict(kind="aggregate", observed=total, limit=N,
                               result="resource" if total > N else "continue"))
    # Deliberate delay in a smaller substage, entirely inside the outer watchdog.
    time.sleep(.012)
    elapsed = clock()-start
    require(elapsed > 10**7, "substage deadline")
    r["substage"] = dict(limit_ns=10**7, elapsed_ns=elapsed, result="resource")
    for kind in ("input", "retained", "commands", "individual-clock", "stage-clock", "cleanup-clock"):
        bound = 2 if kind == "commands" else N
        for value in range(bound-1, bound+2):
            row = dict(kind=kind, limit=bound, observed=value)
            if kind in ("input", "retained"):
                data = (b"i"*value if kind == "input" else
                        json.dumps("r"*(value-3)).encode()+b"\n")
                row["stream"] = inv.retain(data)
                value = len(data)
                if kind == "input" and value <= bound:
                    # Exercise an actual input write only after the reduced gate.
                    with tempfile.TemporaryFile(dir=root) as f:
                        f.write(data)
                        row["written"] = f.tell()
                if kind == "retained":
                    try:
                        row["retained"] = inv.retain(encode("r"*(value-3), bound))
                    except ValueError as exc:
                        require(str(exc) == "report" and value > bound, "retention")
            if kind == "commands" and value <= bound:
                trial(r, root, "count"+str(value), "completed")
            # Byte and count limits are inclusive. Deadline expiry blocks at equality.
            allowed = value < bound if kind.endswith("-clock") else value <= bound
            row["result"] = ("continue" if allowed else
                             "cleanup" if kind == "cleanup-clock" else "resource")
            r["gates"].append(row)


def run(root):
    os.umask(0o077)
    inv.deadline = time.monotonic()+iso.STAGE
    inv.streams = {}
    r = dict(schema="subprocess-failures-v1", root=str(root), limits=LIMITS, streams=inv.streams,
             commands=[], probes={}, faults=[], fixtures={}, gates=[], bytes=0, authority=False,
             distribution=platform.freedesktop_os_release()["PRETTY_NAME"], kernel=platform.release(),
             python=sys.version, interpreter=sys.executable, interpreter_digest=inv.file_digest(Path(sys.executable)),
             modules={Path(m).name: inv.file_digest(Path(m)) for m in MODULES},
             git_sha512=inv.file_digest(iso.GIT))
    require(r["distribution"] == "Ubuntu 24.04.5 LTS" and iso.GIT.resolve(strict=True) == iso.GIT
            and r["git_sha512"] == iso.IDENTITY, "profile")
    iso.preflight(r, root)
    parent = os.getpid()
    original = iso.bound

    def bound():
        original()
        iso.checked(iso.libc.prctl(1, signal.SIGKILL, 0, 0, 0))
        require(os.getppid() == parent, "supervisor lost")

    iso.bound = bound
    meta = root/"metadata"
    meta.mkdir()
    require(git(r, meta, ["--version"]).decode() == cap.physical.UBUNTU[1], "version")
    git(r, meta, ["version", "--build-options"])
    for fmt in inv.WIDTH:
        protocol(r, root, fmt, live(r, root, fmt))
    budgets(r, root)
    r["processes"] = dict(preflight=len(r["probes"]), git=len(r["commands"]),
                          synthetic=len(r["faults"]), watchdog_children=2)
    require(sum(r["processes"].values()) <= iso.CAP, "process budget")
    require(all(iso.snapshot(root/name) == rec["snapshot"] for name, rec in r["fixtures"].items()),
            "fixture changed")
    r["worker_peak_kib"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    r["child_peak_kib"] = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    r["execution"] = "PASS"
    return r


def encode(data, bound=LIMITS["report"]):
    raw = json.dumps(data, sort_keys=True, indent=2).encode()+b"\n"
    require(len(raw) <= bound, "report")
    return raw


def watch(path, test):
    start = clock()
    limit = DEADLINE if test else LIMITS["stage_ns"]
    pid = os.fork()
    if not pid:
        try:
            os.setsid()
            os.closerange(3, resource.getrlimit(resource.RLIMIT_NOFILE)[0])
            if test:
                time.sleep(4)
                os._exit(1)
            with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
                report = run(Path(tmp))
                cleanup = clock()
            report["cleanup_ns"] = clock()-cleanup
            require(not Path(tmp).exists() and report["cleanup_ns"] < CLEAN, "worker cleanup")
            with path.open("xb") as f:
                f.write(encode(report))
            os._exit(0)
        except BaseException:
            traceback.print_exc()
            os._exit(2)
    killed = False
    while True:
        done, status = os.waitpid(pid, os.WNOHANG)
        elapsed = clock()-start
        if done:
            require((killed and status == signal.SIGKILL) if test else
                    (not killed and not status and elapsed < limit), "watchdog status")
            return dict(elapsed_ns=elapsed, wait=status, killed=killed)
        if elapsed >= limit and not killed:
            try:
                os.killpg(pid, signal.SIGKILL)
            except ProcessLookupError:
                os.kill(pid, signal.SIGKILL)
            killed = True
        require(elapsed < limit+CLEAN, "outer reap")
        time.sleep(.005)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    dest = parser.parse_args().output
    with tempfile.TemporaryDirectory(dir="/tmp") as folder:
        path = Path(folder)/"report"
        test = watch(path, True)
        normal = watch(path, False)
        require(path.stat().st_size <= LIMITS["report"], "intermediate")
        result = json.loads(path.read_bytes())
    result.update(watchdog_control=test, watchdog=normal, parent_peak_kib=resource.getrusage(0).ru_maxrss)
    raw = encode(result)
    with dest.open("xb") as f:
        f.write(raw)
    print(len(raw), len(result["commands"]), len(result["faults"]))
