"""Offline RCT-012 oracle. No runner imports, child creation or evidence-directed paths."""
import base64
import copy
import hashlib
import json
from pathlib import Path
import re
import sys
import zlib

GIT = "85c02d849dca27bef5e3afc80477c85616b33860330778c0b00a16358dec3dbc1469817d7227734c700e7d8ea5363ba71976fea64b1be8a2286899e025c5c7e6"
PYTHON = "43ea514fa157df6e2b3bb2310f6b1564dbe9acac96c4d355f556e781dd58d55447fc1ff4043c52409510c38d8614d6faf2402168952f47b7819759c1164aad77"
VERSION = b"git version 2.43.0\n"
BUILD = VERSION+b"cpu: x86_64\nno commit associated with this build\nsizeof-long: 8\nsizeof-size_t: 8\nshell-path: /bin/sh\n"
FLAGS = ["/usr/bin/git", "--no-pager", "--no-replace-objects", "-c", "core.logAllRefUpdates=false",
         "-c", "core.hooksPath=/dev/null"]
LIMITS = dict(stage_ns=180000000000, child_ns=500000000, cleanup_ns=2000000000,
              git_seconds=10, stream=524288, total=33554432, commands=256, address=536870912,
              file=2097152, temporary=8388608, entries=512, report=33554432, reduced=4096, descriptors=12)


def check(ok, label):
    if not ok:
        raise ValueError(label)


def same(actual, expected, label):
    check(json.dumps(actual, sort_keys=True) == json.dumps(expected, sort_keys=True), label)


def digest(data):
    return hashlib.sha512(data).hexdigest()


def ns(value):
    check(type(value) is int and value > 0, "positive integer nanoseconds")
    return value


def audit(r):
    check(set(r) == set("""authority bytes child_peak_kib cleanup_ns commands distribution execution
          faults fixtures gates git_sha512 interpreter interpreter_digest isolation_prerequisites
          kernel landlock_abi late_cleanup limits modules parent_peak_kib probe_after probe_before
          probes processes python root schema streams substage watchdog watchdog_control worker_peak_kib""".split()),
          "evidence fields")
    same(r["processes"], dict(preflight=6, git=28, synthetic=69, watchdog_children=2), "processes")
    same(r["limits"], LIMITS, "limits")
    check(r["schema"] == "subprocess-failures-v1" and r["authority"] is False
          and r["execution"] == "PASS" and r["git_sha512"] == GIT
          and r["distribution"] == "Ubuntu 24.04.5 LTS" and r["landlock_abi"] >= 5
          and r["interpreter_digest"] == PYTHON and r["interpreter"] == "/usr/bin/python3"
          and r["python"].startswith("3.12.3 ") and r["kernel"]
          and r["isolation_prerequisites"] == "measured subset established", "profile")
    modules = ("execution_capture", "execution_isolation", "object_inventory",
               "object_isolation", "subprocess_failures")
    same(r["modules"], {m+".py": digest(Path(__file__).with_name(m+".py").read_bytes())
                        for m in modules}, "modules")
    check(re.fullmatch(r"/tmp/tmp[a-z0-9_]{8}", r["root"]), "root")
    check(all(0 < r[k+"_peak_kib"] for k in ("parent", "worker", "child")), "memory")
    elapsed = ns(r["watchdog"]["elapsed_ns"])
    control = ns(r["watchdog_control"]["elapsed_ns"])
    same(r["watchdog"], dict(elapsed_ns=elapsed, wait=0, killed=False), "watch")
    same(r["watchdog_control"], dict(elapsed_ns=control, wait=9, killed=True), "watch test")
    check(500000000 <= control < 2500000000 and elapsed < 180000000000
          and ns(r["cleanup_ns"]) < 2000000000, "deadline")
    outside_ns = r["cleanup_ns"]
    inside_ns = 0
    same(r["probes"], dict(inside=0, outside=768, write=768, execute=768, socket=159, fork=159), "probes")
    streams = {}
    expanded = 0
    for key, encoded in r["streams"].items():
        z = zlib.decompressobj()
        raw = z.decompress(base64.b64decode(encoded, validate=True), 524289)
        check(z.eof and not z.unused_data and len(raw) <= 524288 and digest(raw) == key, "stream")
        expanded += len(raw)
        check(expanded <= 33554432, "expansion")
        streams[key] = raw
    used = set()

    def ref(raw):
        key = digest(raw)
        check(streams[key] == raw, "raw")
        used.add(key)
        return key

    probe = dict(inert=[0o100700, ref(b"inert\n")], inside=[0o100600, ref(b"test")])
    check(probe == r["probe_before"] == r["probe_after"], "preflight")
    fixtures = {}
    commands = []
    faults = []
    total = 0
    storage = 4096+14

    fds = ["0", "1", "2", "3"]

    def command(folder, args, stdin, stdout, name=None, result=None):
        nonlocal total, outside_ns
        cwd = r["root"]+"/"+folder
        snap = fixtures[folder]["snapshot"] if folder != "metadata" else {}
        env = dict(HOME=cwd, TMPDIR=cwd, GIT_CEILING_DIRECTORIES=cwd, LC_ALL="C",
                   GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_SYSTEM="/dev/null",
                   GIT_NO_REPLACE_OBJECTS="1", GIT_TERMINAL_PROMPT="0", GIT_ALLOW_PROTOCOL="",
                   GIT_ATTR_NOSYSTEM="1", GIT_NO_LAZY_FETCH="1", GIT_OPTIONAL_LOCKS="0", PATH="/nonexistent",
                   GIT_COMMITTER_NAME="Fixture", GIT_COMMITTER_EMAIL="fixture@example.invalid",
                   GIT_COMMITTER_DATE="1700000000 +0000", GIT_ASKPASS="", GIT_PAGER="cat")
        t = ns(r["commands"][len(commands)]["elapsed_ns"])
        check(0 < t < 10**10, "Git duration")
        outside_ns += t
        row = dict(argv=FLAGS+args, sequence=len(commands)+1, environment=env, before=snap, after=snap,
                   cwd=cwd, profile="candidate", writable=False, observation="no fatal trap observed",
                   observed_status=0, stdin=ref(stdin), stdout=ref(stdout), stderr=ref(b""),
                   stdout_length=len(stdout), stdout_sha512=digest(stdout), stderr_length=0,
                   stderr_sha512=digest(b""), temporary_bytes=storage, elapsed_ns=t,
                   descriptors=fds, descriptors_after=fds)
        if name:
            row.update(case=name, expected=result, result=result)
        same(r["commands"][len(commands)], row, (folder, args, name))
        commands.append(row)
        total += len(stdin)+len(stdout)

    def fault(name, result, out=b"", err=b"", mode="send", size=0, files=None, status=0):
        nonlocal total, outside_ns, inside_ns
        f = r["faults"][len(faults)]
        limit = 65536 if mode == "dual" else 4096
        stop = None
        eof = [True, True]
        if mode.startswith("stall"):
            stop = "timeout"
            status = 9
            eof = [mode == "stall-exit"]*2
        if max(len(out), len(err)) > limit:
            stop = "overflow"
            check(f["wait"] in (0, 9) and f["eof"][int(bool(err))] is False, "overflow")
            status, eof = f["wait"], f["eof"]
            check(len(eof) == 2 and all(type(x) is bool for x in eof), "EOF")
        duration = ns(f["elapsed_ns"])
        check(ns(f["spawn_ns"]) <= duration and (duration >= 500000000) == (stop == "timeout")
              and ns(f["reap_ns"])+ns(f["cleanup_ns"]) < 2000000000, "fault timing")
        # Spawn is inside elapsed. Reap and directory removal follow it.
        trial_ns = duration+f["reap_ns"]+f["cleanup_ns"]
        if name in ("sum0", "sum1", "sum2"):
            inside_ns += trial_ns
        else:
            outside_ns += trial_ns
        files = files or {}
        snapshot = {k: [0o100600, ref(b"x"*n)] for k, n in files.items()}

        same(f, dict(name=name, expected=result, result=result, stdout=ref(out), stderr=ref(err),
                     mode=mode, size=size, limit=limit, files=snapshot, used=sum(files.values()),
                     stdout_length=len(out), stderr_length=len(err),
                     temporary_bytes=storage+4096+sum(files.values()), wait=status, stop=stop, eof=eof, kill_sent=bool(stop), removed=True,
                     descriptors=fds, after=fds, spawn_ns=f["spawn_ns"], elapsed_ns=duration,
                     reap_ns=f["reap_ns"], cleanup_ns=f["cleanup_ns"]), name)
        faults.append(name)
        total += len(out)+len(err)

    storage += 4096
    command("metadata", ["--version"], b"", VERSION)
    command("metadata", ["version", "--build-options"], b"", BUILD)
    for fmt in ("sha1", "sha256"):
        def native(frame):
            return hashlib.new(fmt, frame).hexdigest()

        absent = native(b"blob 6\0absent")
        keys = {native(b"blob 3\0x\0\n"): b"x\0\n", native(b"blob 6\0second"): b"second"}
        ids = sorted(keys)
        headers = [k.encode()+b" blob %d\n" % len(keys[k]) for k in ids]
        first, second = [h+keys[k]+b"\n" for h, k in zip(headers, ids)]
        pair = first+second
        miss = absent.encode()
        for style in ("empty", "pair", "dangling", "alternate"):
            folder = fmt+"-"+style
            config = b"[core]\n\trepositoryformatversion = %d\n\tfilemode = true\n\tbare = true\n" % (fmt == "sha256")
            if fmt == "sha256":
                config += b"[extensions]\n\tobjectformat = sha256\n"
            files = dict(config=config, HEAD=b"ref: refs/heads/unborn\n")
            frames = {}
            if style == "pair":
                frames = {k: b"blob %d\0" % len(v)+v for k, v in keys.items()}
            if style == "dangling":
                tree = b"100644 lost\0"+bytes.fromhex(absent)
                frame = b"tree %d\0" % len(tree)+tree
                frames[native(frame)] = frame
            if style == "alternate":
                files["objects/info/alternates"] = b"../unused\n"
            for k, frame in frames.items():
                files["objects/"+k[:2]+"/"+k[2:]] = zlib.compress(frame)
            dirs = {"objects", "refs"} | {p.rsplit("/", 1)[0] for p in files if "/" in p}
            snap = {k: [0o40700, None] for k in dirs}
            snap.update({k: [0o100600, ref(v)] for k, v in files.items()})
            storage += 4096*(1+len(dirs))+sum(map(len, files.values()))
            verdict = {"alternate": "unsupported", "dangling": "inconsistent"}.get(style, "equal")
            fixture = fixtures[folder] = dict(snapshot=snap, expected=verdict, result=verdict)
            if style == "alternate":
                fixture["reason"] = "unsupported storage"
                continue
            fixture["copies"] = dict.fromkeys(frames, 1)
            if style == "dangling":
                fixture["missing"] = [absent]
                continue
            batch = ["cat-file", "--batch"]
            stdin = "".join(k+"\n" for k in ids).encode() if frames else b""
            command(folder, ["cat-file", "--batch-all-objects", "--batch-check"], b"",
                    b"".join(headers) if frames else b"")
            command(folder, batch, stdin, pair if frames else b"", "inventory", "complete")
            command(folder, batch, miss+b"\n", miss+b" missing\n", "absent", "negative")
            if frames:
                command(folder, batch, stdin+miss+b"\n", pair+miss+b" missing\n",
                        "injected-required", "disagreement")
                for name, token in dict(short=miss[:-1], long=miss+b"a", nonhex=b"g"+miss[1:],
                                        blank=b"", extra=miss+b" extra",
                                        **{"wrong-format": b"a"*(64 if fmt == "sha1" else 40)}).items():
                    command(folder, batch, token+b"\n", token+b" missing\n", name, "invalid")
        h = headers[0]
        a = ids[0].encode()
        for name, raw in dict(header=h[:-2], payload=first[:-2], framing=first[:-1]+second,
                              surplus=pair+b"\n", identity=b"0"*len(a)+pair[len(a):],
                              kind=pair.replace(b"blob", b"tree", 1), duplicate=first*2,
                              omitted=first, reordered=second+first, extra=pair+first,
                              conversion=h+b"!"+pair[len(h)+1:], partial_missing=a+b" missing").items():
            fault(fmt+"/"+name, "protocol", raw)
        for name, field in zip(("length", "numeric", "huge"), (b"2", b"+3", str(2**64).encode())):
            fault(fmt+"/"+name, "protocol", h[:-2]+field+pair[len(h)-1:])
        fault(fmt+"/send", "complete", pair)
        fault(fmt+"/stderr", "indeterminate", pair, b"warning", "stderr")
        fault(fmt+"/nonzero", "execution", pair, b"secondary diagnostic", "nonzero", status=1792)
        fault(fmt+"/failed-negative", "execution", a+b" missing\n"+second, mode="failed-negative", status=1792)
        fault(fmt+"/early", "execution", first, mode="early", status=9)
        fault(fmt+"/stall-output", "resource", h[:-1], mode="stall-output")
        fault(fmt+"/stall-exit", "resource", pair, mode="stall-exit")
        fault(fmt+"/dual", "indeterminate", b"x"*65536, b"y"*65536, "dual")
    same(r["fixtures"], fixtures, "fixtures")
    fault("blocked", "isolation", mode="blocked", status=159)
    for channel in ("stdout", "stderr", "storage", "file", "fds"):
        for d in (-1, 0, 1):
            n = (12 if channel == "fds" else 4096)+d
            files = {}
            out = b"x"*n if channel == "stdout" else b""
            err = b"y"*n if channel == "stderr" else b""
            if channel == "storage":
                files = dict(a=2048, b=n-2048)
            if channel == "file":
                files = dict(data=min(n, 4096))
            failure = d > 0 and channel in ("file", "fds")
            if failure:
                err = b"27" if channel == "file" else b"24"
            fault(channel+str(d), "resource" if d > 0 else "completed", out, err,
                  "meter" if out or channel == "stderr" else channel, n, files, 2304 if failure else 0)
    fault("memory1", "completed", mode="memory", size=1048576)
    fault("memory65", "resource", err=b"12", mode="memory", size=68157440, status=2304)
    gates = []
    for i, n in enumerate((4095, 1, 1)):
        fault("sum"+str(i), "completed", b"s"*n)
        gates.append(dict(kind="aggregate", observed=4095+i, limit=4096,
                          result="resource" if i == 2 else "continue"))
    for n in (1, 2):
        fault("count"+str(n), "completed")
    for kind in ("input", "retained", "commands", "individual-clock", "stage-clock", "cleanup-clock"):
        bound = 2 if kind == "commands" else 4096
        for delta in (-1, 0, 1):
            n = bound+delta
            fail = delta == 1 or (delta == 0 and kind.endswith("clock"))
            result = "cleanup" if kind == "cleanup-clock" else "resource"
            row = dict(kind=kind, observed=n, limit=bound, result=result if fail else "continue")
            if kind in ("input", "retained"):
                row["stream"] = ref(b"i"*n if kind == "input" else b'"'+b"r"*(n-3)+b'"\n')
                if not fail:
                    if kind == "input":
                        row["written"] = n
                    else:
                        row["retained"] = row["stream"]
            gates.append(row)
    same(r["gates"], gates, "gate")
    late = ns(r["late_cleanup"]["elapsed_ns"])
    check(late == r["faults"][faults.index("sha1/nonzero")]["cleanup_ns"], "paired delay")
    stage = ns(r["substage"]["elapsed_ns"])
    same(r["late_cleanup"], dict(primary="execution", secondary="cleanup", command="sha1/nonzero",
                                 limit_ns=10000000, elapsed_ns=late, removed=True), "cleanup")
    same(r["substage"], dict(elapsed_ns=stage, limit_ns=10000000, result="resource"), "substage")
    # The cleanup delay is already inside sha1/nonzero. The substage
    # sleep follows all three trials. Only the whole substage enters watch.
    check(late >= 12000000, "cleanup delay")
    check(stage >= inside_ns + 12000000, "substage containment")
    check(elapsed >= outside_ns + stage, "watchdog containment")
    check(len(commands) == len(r["commands"]) and len(faults) == len(r["faults"])
          and len(commands)+len(faults) < 256 and total == r["bytes"] <= 33554432, "accounting")
    check(used == set(streams), "unused evidence")


def controls(r):
    # Compute test cutoffs independently from the flat list of intervals.
    intervals = {f["name"]: sum(f[k] for k in ("elapsed_ns", "reap_ns", "cleanup_ns"))
                 for f in r["faults"]}
    nested = sum(intervals["sum"+str(i)] for i in range(3))
    flat = r["cleanup_ns"] + sum(intervals.values()) + sum(c["elapsed_ns"] for c in r["commands"])
    stage_min = nested + 12000000
    watch_min = flat - nested + r["substage"]["elapsed_ns"]
    for key, bound in (("substage", stage_min), ("watchdog", watch_min)):
        edge = copy.deepcopy(r)
        edge[key]["elapsed_ns"] = bound
        audit(edge)  # No invented overhead or double counting.
    mutations = [
        ("substage", "elapsed_ns", 12000000), ("substage", "elapsed_ns", stage_min-1),
        ("watchdog", "elapsed_ns", flat+1), ("watchdog", "elapsed_ns", watch_min-1),
        ("faults", 0, "spawn_ns", r["faults"][0]["elapsed_ns"]+1),
        ("faults", 0, "reap_ns", 2000000000-r["faults"][0]["cleanup_ns"]),
        ("late_cleanup", "elapsed_ns", r["late_cleanup"]["elapsed_ns"]+1),
        ("commands", 0, "elapsed_ns", 0.5),
        ("commands", 4, "result", "complete"), ("commands", 3, "observed_status", 1),
        ("commands", 2, "temporary_bytes", 0), ("commands", 1, "sequence", 7),
        ("faults", 0, "result", "complete"), ("faults", 0, "removed", False),
        ("gates", 1, "observed", 4097), ("gates", 2, "result", "continue"),
        ("limits", "stream", 524289), ("watchdog_control", "wait", 0),
        ("probes", "fork", 0), ("authority", True), ("bytes", 0),
        ("fixtures", "sha1-pair", "copies", {}), ("late_cleanup", "secondary", "success"),
        ("streams", digest(b""), r["streams"][digest(b"test")]),
    ]
    for name, field, value in [("sha1/stall-output", "kill_sent", False),
                               ("sha256/stall-exit", "wait", 0), ("file1", "used", 4097),
                               ("memory65", "stderr", digest(b"")), ("fds1", "after", []),
                               ("sha1/failed-negative", "result", "negative")]:
        mutations.append(("faults", next(i for i, f in enumerate(r["faults"]) if f["name"] == name),
                          field, value))
    mutations.append(("commands", r["commands"][:-1]))
    for *path, key, value in mutations:
        bad = copy.deepcopy(r)
        target = bad
        for step in path:
            target = target[step]
        target[key] = value
        try:
            audit(bad)
        except (ValueError, KeyError, IndexError):
            continue
        raise ValueError(("mutation accepted", path, key))
    return len(mutations)


if __name__ == "__main__":
    with Path(sys.argv[1]).open("rb") as f:
        data = f.read(33554433)
    check(len(data) <= 33554432, "size")
    report = json.loads(data)
    check(data == (json.dumps(report, sort_keys=True, indent=2)+"\n").encode(), "serialization")
    audit(report)
    print("PASS", digest(data), controls(report), "mutations rejected")
