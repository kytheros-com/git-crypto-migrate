"""RCT-011 exploration. Fixed trusted Linux build and synthetic data only."""
import argparse
import base64
import ctypes as ct
import hashlib
import json
import os
from pathlib import Path
import platform
import resource
import signal
import stat
import sys
import tempfile
import time
import zlib
from unittest.mock import patch

import object_isolation as physical

inv = physical.inv
require = inv.require
GIT = Path("/usr/bin/git")
IDENTITY = "85c02d849dca27bef5e3afc80477c85616b33860330778c0b00a16358dec3dbc1469817d7227734c700e7d8ea5363ba71976fea64b1be8a2286899e025c5c7e6"
LIBS = ("/lib64/ld-linux-x86-64.so.2", "/lib/x86_64-linux-gnu/libc.so.6",
        "/lib/x86_64-linux-gnu/libz.so.1", "/lib/x86_64-linux-gnu/libpcre2-8.so.0",
        "/etc/ld.so.cache")
DENY = """fork vfork clone clone3 execveat socket socketpair connect bind listen
accept accept4 sendto sendmsg sendmmsg io_uring_setup io_uring_enter io_uring_register
ptrace process_vm_writev pidfd_getfd mount unshare setns bpf""".split()
STAGE, CAP, BUDGET = 180, 256, 32 << 20
MAIN, ALIAS = physical.MAIN, "refs/heads/alias"
BASE = dict(physical.BASE, PATH="/nonexistent", GIT_CONFIG_SYSTEM=os.devnull,
            GIT_COMMITTER_NAME="Fixture", GIT_COMMITTER_EMAIL="fixture@example.invalid",
            GIT_COMMITTER_DATE="1700000000 +0000", GIT_ASKPASS="", GIT_PAGER="cat")
bound = inv.bound_child


def checked(rc):
    if rc < 0:
        raise OSError(ct.get_errno(), "isolation syscall")
    return rc


def restrict(cwd, write):
    """Single-threaded child only. x86_64 Linux Landlock and seccomp."""
    bound()
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    checked(libc.prctl(38, 1, 0, 0, 0))  # PR_SET_NO_NEW_PRIVS
    # Handle all filesystem rights through TRUNCATE and IOCTL_DEV.
    rules = checked(libc.syscall(444, ct.byref(ct.c_uint64(0xffff)), 8, 0))

    def allow(path, rights):
        fd = os.open(path, os.O_PATH | os.O_CLOEXEC)
        try:
            rule = (ct.c_uint64 * 2)(rights, fd)
            checked(libc.syscall(445, rules, 1, ct.byref(rule), 0))
        finally:
            os.close(fd)

    allow(GIT, 5)
    for path in LIBS:
        allow(path, 5 if path == LIBS[0] else 4)
    allow(os.devnull, 6)
    allow("/dev/urandom", 4)
    # read_file, read_dir and optionally write, remove, mkdir, create, truncate
    allow(cwd, 12 | (2 | 16 | 32 | 128 | 256 | 16384 if write else 0))
    checked(libc.syscall(446, rules, 0))
    os.close(rules)
    ctx = ct.c_void_p(sec.seccomp_init(0x7fff0000))  # ALLOW
    require(ctx.value, "seccomp init")
    for name in DENY:
        number = checked(sec.seccomp_syscall_resolve_name(name.encode()))
        checked(sec.seccomp_rule_add(ctx, ct.c_uint32(0x80000000), number, 0))  # KILL_PROCESS
    checked(sec.seccomp_load(ctx))


def preflight(report, root):
    global libc, sec
    require((sys.platform, platform.machine()) == ("linux", "x86_64"), "no qualified OS adapter")
    libc = ct.CDLL(None, use_errno=True)
    sec = ct.CDLL("libseccomp.so.2", use_errno=True)
    sec.seccomp_init.restype = ct.c_void_p
    abi = report["landlock_abi"] = checked(libc.syscall(444, 0, 0, 1))
    require(abi >= 5, "Landlock ABI")
    probe = root/"probe"
    probe.mkdir()
    (probe/"inside").write_bytes(b"test")
    (root/"outside").write_bytes(b"test")
    # Inert file with no valid interpreter or executable format. EACCES is
    # required before the kernel can return a format error.
    target = probe/"inert"
    target.write_bytes(b"inert\n")
    target.chmod(0o700)
    report["probe_before"] = snapshot(probe)
    for name in ("inside", "outside", "write", "execute", "socket", "fork"):
        pid = os.fork()
        if pid == 0:
            try:
                restrict(probe, False)
            except BaseException:
                os._exit(5)
            try:
                if name == "inside":
                    os._exit(0 if (probe/name).read_bytes() == b"test" else 1)
                if name == "outside":
                    (root/name).read_bytes()
                elif name == "write":
                    (probe/name).write_bytes(b"test")
                elif name == "execute":
                    os.execve(target, [str(target)], {})
                elif name == "socket":
                    libc.socket(0, 1, 0)  # AF_UNSPEC, no endpoint
                else:
                    libc.fork()
                os._exit(2)
            except PermissionError:
                os._exit(3)
            except BaseException:
                os._exit(4)
        end = time.monotonic()+inv.TIMEOUT
        while True:
            done, status = os.waitpid(pid, os.WNOHANG)
            if done:
                break
            if time.monotonic() > end:
                os.kill(pid, signal.SIGKILL)
                os.waitpid(pid, 0)
                raise TimeoutError(name)
            time.sleep(.005)
        report["probes"][name] = status
        require(os.waitstatus_to_exitcode(status) == dict(inside=0, outside=3, write=3, execute=3).get(
            name, -signal.SIGSYS), "ineffective "+name)
    report["probe_after"] = snapshot(probe)
    require(report["probe_before"] == report["probe_after"], "probe changed")
    report["isolation_prerequisites"] = "measured subset established"


def snapshot(root):
    files = {}
    inv.check_storage(root, {})
    for p in sorted(root.rglob("*")):
        s = p.lstat()
        require(stat.S_ISDIR(s.st_mode) or stat.S_ISREG(s.st_mode) and s.st_nlink == 1,
                "unsupported storage entry")
        files[str(p.relative_to(root))] = [s.st_mode, None if p.is_dir() else inv.retain(inv.bounded(p))]
    return files


def run(report, cwd, args, data=b"", *, write=False, positive=False, synthetic=None):
    rows = report["commands"]
    require(time.monotonic() < inv.deadline, "stage deadline")
    require(len(rows) < CAP and inv.file_digest(GIT) == IDENTITY, "budget or executable")
    env = {k: str(cwd) if v == "<root>" else v for k, v in BASE.items()}
    if synthetic:
        env.update(synthetic)
    row = dict(sequence=len(rows)+1, environment=env, before=snapshot(cwd),
               profile="hook control" if positive else "config control" if synthetic else "candidate",
               writable=write, cwd=str(cwd))
    rows.append(row)
    flags = ["--no-pager", "--no-replace-objects", "-c", "core.logAllRefUpdates=false"]
    if not positive:
        flags += ["-c", "core.hooksPath=/dev/null"]
    inv.bound_child = lambda: restrict(cwd, write)
    inv.ENV = env
    try:
        try:
            status, out, err = inv.invoke(row, GIT, cwd, flags+args, data)
        except ValueError:
            if not positive or row.get("observed_status") != -signal.SIGSYS:
                raise
            row["observation"] = "seccomp termination"
            return
        require(not positive and status == 0 and not err, "unexpected Git result")
        row["observation"] = "no fatal trap observed"
        return out
    finally:
        row["after"] = snapshot(cwd)
        require(inv.file_digest(GIT) == IDENTITY, "executable changed")
        if not write:
            require(row["before"] == row["after"], "read mutation")
        report["bytes"] += len(data)+sum(row.get(k+"_length", 0) for k in ("stdout", "stderr"))
        require(report["bytes"] <= BUDGET, "stream budget")
        inv.check_storage(Path(report["root"]), {})


def fixture(fmt):
    objects = {}

    def add(kind, body, edges):
        oid = physical.native(fmt, kind, body)
        require(oid not in objects and physical.edges(fmt, kind, body) == edges, "fixture")
        objects[oid] = dict(kind=kind, length=len(body), payload_sha512=inv.retain(body),
                            structure=edges, edges=[e["oid"] for e in edges])
        return oid

    files = {
        ".gitattributes": b"*.dat filter=lfs -text\n*.txt text eol=lf\n",
        ".gitmodules": b'[submodule "fixture"]\n\tpath = unused\n',
        "binary": bytes(range(256)),
        "crlf.txt": b"a\r\nb\r\n",
        "lf.txt": b"a\nb\n",
        "pointer.dat": (b"version https://git-lfs.github.com/spec/v1\noid sha256:" +
                        hashlib.sha256(b"abc").hexdigest().encode()+b"\nsize 3\n"),
    }
    raw, entries = b"", []
    for name, data in sorted(files.items()):
        oid = add("blob", data, [])
        raw += b"100644 "+name.encode()+b"\0"+bytes.fromhex(oid)
        entries.append(dict(mode="100644", name_hex=name.encode().hex(), oid=oid))
    tree = add("tree", raw, entries)

    def commit(message, parents):
        links = [dict(role="tree", oid=tree)]+[dict(role="parent", oid=p) for p in parents]
        text = "".join(e["role"]+" "+e["oid"]+"\n" for e in links)
        text += "author "+physical.IDENT+"committer "+physical.IDENT+"\n"+message+"\n"
        return add("commit", text.encode(), links)

    tip = commit("merge", [commit("left", []), commit("right", [])])
    add("blob", b"unreachable", [])
    return objects, tip


def loose(oid):
    return "objects/"+oid[:2]+"/"+oid[2:]


def config(fmt, bare, initialized=False):
    data = ("[core]\n\trepositoryformatversion = "+str(int(fmt == "sha256"))+
            "\n\tfilemode = true\n\tbare = "+str(bare).lower()+"\n")
    if initialized:
        data += "\tsymlinks = false\n"
    if fmt == "sha256":
        data += "[extensions]\n\tobjectformat = sha256\n"
    return data.encode()


def put(root, name, data):
    path = root/name
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as f:
        f.write(data)


def refs(tip):
    return {"HEAD": b"ref: "+ALIAS.encode()+b"\n", ALIAS: b"ref: "+MAIN.encode()+b"\n",
            MAIN: inv.lines([tip])}


def verify_state(repo, expected, objects):
    state = snapshot(repo)
    files = {k: v for k, (_, v) in state.items() if v is not None}
    require(set(files) == set(expected) | {loose(o) for o in objects}, "unexpected file set")
    for name, data in expected.items():
        require(files[name] == inv.digest(data), "unexpected "+name)
    for oid, obj in objects.items():
        z = zlib.decompressobj()
        raw = z.decompress(inv.bounded(repo/loose(oid)), inv.LIMIT)
        require(z.eof and not z.unused_data and raw == inv.frame(obj["kind"], inv.payload(obj)),
                "loose object mismatch")
    return state


def read_objects(call, fmt, objects, section):
    require(call(["rev-parse", "--show-object-format"]) == inv.lines([fmt]), "format")
    inv.inventory(call(physical.ALL), objects, section)
    ids = sorted(objects)
    raw = call(["cat-file", "--batch"], inv.lines(ids))
    inv.batch(fmt, objects, ids, raw, section)
    rows = physical.responses(fmt, objects, ids, raw, True)
    for row in rows:
        require(row["structure"] == objects[row["requested"]]["structure"], "structure")
    section["parsed"] = rows


def read_refs(call, tip):
    require(call(["for-each-ref", "--format=%(refname)%00%(objectname)%00%(symref)"]) ==
            inv.lines([ALIAS+"\0"+tip+"\0"+MAIN, MAIN+"\0"+tip+"\0"]), "ref list")
    require(call(["show-ref", "--verify", MAIN]) == inv.lines([tip+" "+MAIN]), "direct")
    for name, target in [("HEAD", ALIAS), (ALIAS, MAIN)]:
        require(call(["symbolic-ref", "--no-recurse", name]) == inv.lines([target]), name)


REMOTE = b'[remote "inert"]\n\turl = ./unused\n'
CANARY = b"#!/bin/sh\nexit 1\n"


def destination(report, root, fmt, bare, objects, tip, case):
    dst = root/"destination"
    dst.mkdir()
    repo = dst if bare else dst/".git"

    def call(args, data=b"", **kw):
        return run(report, dst, args, data, **kw)

    require(not call(["init", "-q", "--template=", "--initial-branch=initial",
                      "--object-format="+fmt]+["--bare"]*bare, write=True), "init")
    expected = {"config": config(fmt, bare, True), "HEAD": b"ref: refs/heads/initial\n"}
    verify_state(repo, expected, {})
    hook = "hooks/reference-transaction"
    put(repo, hook, CANARY)
    (repo/hook).chmod(0o700)
    expected[hook] = CANARY
    stored = {}
    for oid, obj in objects.items():
        data = inv.payload(obj)
        require(all(e in stored for e in obj["edges"]), "dependency")
        require(call(["hash-object", "-w", "--stdin", "--literally", "-t", obj["kind"]],
                     data, write=True) == inv.lines([oid]), "storage")
        stored[oid] = obj
        verify_state(repo, expected, stored)
        inv.batch(fmt, objects, [oid], call(["cat-file", "--batch"], inv.lines([oid])), {})
    require(not call(["check-ref-format", MAIN]), "name")
    for name, args in [(MAIN, ["update-ref", "--no-deref", MAIN, tip]),
                       (ALIAS, ["symbolic-ref", ALIAS, MAIN]),
                       ("HEAD", ["symbolic-ref", "HEAD", ALIAS])]:
        require(not call(args, write=True), "ref write")
        expected[name] = refs(tip)[name]
        verify_state(repo, expected, stored)
    read_refs(call, tip)
    read_objects(call, fmt, objects, case["destination"])
    if not bare:
        require(list(dst.iterdir()) == [repo], "worktree materialized")
    # Terminal control. Removing only the hooksPath override should trigger containment.
    call(["update-ref", "--no-deref", "refs/heads/control", tip], write=True, positive=True)
    row = report["commands"][-1]
    lock = str((repo/"refs/heads/control.lock").relative_to(dst))
    require(row["stdout_length"] == row["stderr_length"] == 0 and
            set(row["after"]) - set(row["before"]) == {lock} and
            all(row["after"].get(k) == v for k, v in row["before"].items()), "control residue")
    case["hook_control"] = dict(attempt="fatal trap observed", containment="prevented",
                                attribution="exact syscall unknown", residue=lock, admission="reject")


def inspect_source(source, fmt, bare, tip, objects):
    # Exact fixture language. Reject unknown physical entries without interpreting
    # config syntax, following alternate paths or asking Git to discover storage.
    state = snapshot(source)
    allowed = {"HEAD", MAIN, ALIAS, "config"} | {loose(oid) for oid in objects}
    dirs = {str(d) for name in allowed for d in Path(name).parents} | {"objects/info", "objects/pack"}
    for name, (_, value) in state.items():
        require(name in (dirs if value is None else allowed), "unsupported path "+name)
    require(inv.bounded(source/"config") == config(fmt, bare)+REMOTE, "unexpected config")
    for oid in inv.closure(objects, [tip]):
        require(loose(oid) in state, "missing required "+oid)
    verify_state(source, {"config": config(fmt, bare)+REMOTE, **refs(tip)}, objects)


def negative_storage(source, fmt, bare, tip, objects, case):
    base = config(fmt, bare)
    missing = objects[tip]["edges"][0]
    variants = [
        ("S-shallow", "shallow", inv.lines([tip])),
        ("S-alternate", "objects/info/alternates", b"../unused\n"),
        ("S-http", "objects/info/http-alternates", b"./unused\n"),
        ("S-linked", "gitdir", b"unused/.git\n"),
        ("S-common", "commondir", b"unused\n"),
        ("S-promisor", "objects/pack/pack-"+"0"*len(tip)+".promisor", b""),
        ("S-partial", "config", base+b"[extensions]\n partialClone = inert\n"),
        ("R-promisor", "config", base+REMOTE+b" promisor = true\n"),
        ("C-include", "config", base+b"[include]\n path = included\n"),
        ("C-hooks", "config", base+b"[core]\n hooksPath = unused\n"),
        ("R-missing", loose(missing), None),
    ]
    case["missing"] = missing
    for label, name, data in variants:
        path = source/name
        old = inv.bounded(path) if path.exists() else None
        if old is not None:
            path.unlink()
        if data is not None:
            put(source, name, data)
        before = snapshot(source)
        try:
            inspect_source(source, fmt, bare, tip, objects)
        except ValueError as exc:
            reason = ("unexpected config" if name == "config" else
                      "missing required "+missing if data is None else "unsupported path "+name)
            require(str(exc) == reason, "inspection failure "+str(exc))
            case["rejections"][label] = dict(before=before, reason=str(exc),
                                              storage="unsupported or incomplete", git_calls=0,
                                              admission="reject", after=snapshot(source))
            require(before == case["rejections"][label]["after"], "inspection mutation")
        else:
            raise ValueError("accepted "+label)
        if data is not None:
            path.unlink()
        if old is not None:
            put(source, name, old)


def capture(report, root, fmt, bare, objects, tip, case):
    src = root/"source"
    source = src if bare else src/".git"
    dst = root/"capture"
    for repo in (source, dst):
        (repo/"refs").mkdir(parents=True)
    expected = {"config": config(fmt, bare)+REMOTE, **refs(tip)}
    for name, data in expected.items():
        put(source, name, data)
    for oid, obj in objects.items():
        put(source, loose(oid), zlib.compress(inv.frame(obj["kind"], inv.payload(obj))))
    negative_storage(source, fmt, bare, tip, objects, case)
    case["source_before"] = snapshot(src)
    try:
        inspect_source(source, fmt, bare, tip, objects)
        minimal = {"config": config(fmt, True), "HEAD": b"ref: refs/heads/unborn\n"}
        for name, data in minimal.items():
            put(dst, name, data)
        for oid in objects:
            put(dst, loose(oid), inv.bounded(source/loose(oid)))
        verify_state(dst, minimal, objects)

        def call(args, data=b""):
            return run(report, dst, args, data)

        read_objects(call, fmt, objects, case["capture"])
        unknown = physical.native(fmt, "blob", b"absent")
        require(unknown not in objects and call(["cat-file", "--batch"], inv.lines([unknown])) ==
                inv.lines([unknown+" missing"]), "missing response")
        case["missing_request"] = dict(oid=unknown, admission="reject")
        (dst/"HEAD").unlink()
        for name in refs(tip):
            put(dst, name, inv.bounded(source/name))
        verify_state(dst, dict(minimal, **refs(tip)), objects)
        read_refs(call, tip)
        destination(report, root, fmt, bare, objects, tip, case)
    finally:
        case["source_after"] = snapshot(src)
        require(case["source_before"] == case["source_after"], "source changed")
        case["source_immutability"] = "physical snapshots equal"


def environment_cases(report, root):
    injected = dict(GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0="init.defaultBranch",
                    GIT_CONFIG_VALUE_0="injected")
    poison = report["synthetic_parent"] = dict(injected, SSH_AUTH_SOCK="synthetic",
        GIT_ASKPASS="synthetic", SSH_ASKPASS="synthetic", GIT_SSH_COMMAND="synthetic",
        GIT_DIR="synthetic", GIT_OBJECT_DIRECTORY="synthetic", GIT_CONFIG_GLOBAL="synthetic",
        HOME="synthetic", XDG_CONFIG_HOME="synthetic", GIT_TERMINAL_PROMPT="1")
    for label, branch in [("system", "system"), ("global", "global"), ("include", "included"),
                          ("inherited", "injected"), ("controlled", "master")]:
        cwd = root/label
        cwd.mkdir()
        for name, value in [("system", "system"), (".gitconfig", "global"), ("included", "included")]:
            put(cwd, name, b"[init]\n defaultBranch = "+value.encode()+b"\n")
        put(cwd, "include", b"[include]\n path = included\n")
        settings = {"system": dict(GIT_CONFIG_NOSYSTEM="0", GIT_CONFIG_SYSTEM=str(cwd/"system")),
                    "global": dict(GIT_CONFIG_GLOBAL=str(cwd/".gitconfig")),
                    "include": dict(GIT_CONFIG_GLOBAL=str(cwd/"include")),
                    "inherited": injected, "controlled": {}}[label]
        with patch.dict(os.environ, poison):
            require(not run(report, cwd, ["init", "-q", "--bare", "--template=",
                                          "--object-format=sha1"], write=True, synthetic=settings),
                    "config init")
        require(inv.bounded(cwd/"HEAD") == inv.lines(["ref: refs/heads/"+branch]), "config "+label)
        report["branches"][label] = branch


def validate_candidate(row):
    cwd = row["cwd"]
    require(row["environment"] == {k: cwd if v == "<root>" else v for k, v in BASE.items()},
            "environment")
    require(row["argv"][0] == str(GIT) and row["argv"][1:7] ==
            ["--no-pager", "--no-replace-objects", "-c", "core.logAllRefUpdates=false",
             "-c", "core.hooksPath=/dev/null"], "executable or flags")
    require(row["observed_status"] == 0 and row["stderr"] == inv.digest(b""), "failed command")
    require(row.get("observation") == "no fatal trap observed", "observation")
    require(row["writable"] or row["before"] == row["after"], "mutation")


def gate(facts):
    return (facts.get("isolation") == "established" and facts.get("observation") == "complete"
            and facts.get("observer_control") == "effective" and facts.get("attempts") == "none"
            and facts.get("external") == "none" and facts.get("execution") == "PASS"
            and facts.get("storage") == "supported" and facts.get("configuration") == "controlled"
            and facts.get("preservation") == "verified" and facts.get("source") == "unchanged")


def controls(report):
    passed = report["controls"]
    row = report["commands"][0]
    validate_candidate(row)

    def reject(label, fn, *args):
        try:
            fn(*args)
        except ValueError:
            passed.append(label)
        else:
            raise ValueError("ineffective control "+label)

    for label, delta in [
        ("inheritance", dict(environment=dict(row["environment"], SSH_AUTH_SOCK="synthetic"))),
        ("configuration", dict(environment=dict(row["environment"], GIT_CONFIG_NOSYSTEM="0"))),
        ("executable", dict(argv=["unexpected"]+row["argv"][1:])),
        ("mutation", dict(after={"unexpected": []})),
        ("failed success claim", dict(observed_status=128)),
        ("lost observation", dict(observation=None))]:
        reject(label, validate_candidate, dict(row, **delta))
    objects = report["cases"][0]["objects"]
    ids = sorted(objects)
    lines = [f"{k} {objects[k]['kind']} {objects[k]['length']}" for k in ids]
    reject("missing object", inv.inventory, inv.lines(lines[1:]), objects, {})
    reject("extra object", inv.inventory, inv.lines(lines+["0"*40+" blob 0"]), objects, {})
    oid = next(k for k, obj in objects.items() if inv.payload(obj) == b"a\r\nb\r\n")
    reject("conversion", inv.batch, "sha1", objects, [oid],
           inv.lines([oid+" blob 6"])+b"a\nb\nxx\n", {})
    good = dict(isolation="established", observation="complete", observer_control="effective",
                attempts="none", external="none", execution="PASS", storage="supported",
                configuration="controlled", preservation="verified", source="unchanged")
    require(gate(good), "inactive gate")
    for key, bad in dict(isolation="unavailable", observation="partial", observer_control="silent",
                         attempts="prevented", external="prevented", execution="FAIL",
                         storage="alternate").items():
        require(not gate(dict(good, **{key: bad})), "unsafe admission "+key)
        passed.append(key+" "+bad)


def collect(report):
    inv.deadline = time.monotonic()+STAGE
    inv.streams = report["streams"]
    with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
        root = Path(tmp)
        report["root"] = str(root)
        preflight(report, root)
        report["distribution"] = platform.freedesktop_os_release()["PRETTY_NAME"]
        require(report["distribution"] == "Ubuntu 24.04.5 LTS", "outside Ubuntu profile")
        report["git_sha512"] = inv.file_digest(GIT)
        require(GIT.resolve(strict=True) == GIT and report["git_sha512"] == IDENTITY, "Git identity")
        meta = root/"metadata"
        meta.mkdir()
        report["version"] = run(report, meta, ["--version"]).decode()
        require(report["version"] == physical.UBUNTU[1], "version")
        report["build"] = run(report, meta, ["version", "--build-options"]).decode()
        environment_cases(report, root)
        report["configuration_control"] = "synthetic contrasts verified"
        for fmt in inv.WIDTH:
            objects, tip = fixture(fmt)
            for bare in (True, False):
                case = dict(format=fmt, bare=bare, objects=objects, tip=tip, capture={},
                            destination={}, rejections={}, first=len(report["commands"])+1,
                            execution="FAIL", storage="unestablished", admission="reject")
                report["cases"].append(case)
                with tempfile.TemporaryDirectory(dir=root) as work:
                    capture(report, Path(work), fmt, bare, objects, tip, case)
                inv.check_storage(root, {})
                case.update(last=len(report["commands"]), execution="PASS",
                            storage="exact loose fixture", preservation="verified")
    report["git_final_sha512"] = inv.file_digest(GIT)
    require(report["git_final_sha512"] == IDENTITY, "identity")
    for row in report["commands"]:
        if row["profile"] == "candidate":
            validate_candidate(row)
        elif row["profile"] == "hook control":
            require(row["observed_status"] == -signal.SIGSYS, "ineffective hook control")
        else:
            require(row["profile"] == "config control" and row["observed_status"] == 0, "profile")
    controls(report)
    for key, data in inv.streams.items():
        require(inv.digest(zlib.decompress(base64.b64decode(data, validate=True))) == key, "stream")
    require(time.monotonic() <= inv.deadline, "stage")
    report.update(execution="PASS", configuration="controlled", observer_control="effective for fatal traps",
                  preservation="verified", source="matching snapshots", storage="exact loose fixtures",
                  attempts="no candidate fatal trap observed", external="incomplete observation",
                  isolation="partial", observation="partial")
    require(not gate(report), "unexpected admission")
    report["admission_reasons"] = ["partial isolation", "incomplete attempt observation",
                                   "unqualified storage and resource bounds"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--git", choices=[str(GIT)], default=str(GIT))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        out = args.output.open("x", encoding="utf8")
    except OSError as exc:
        parser.error(str(exc))
    with out:
        report = dict(schema="execution-isolation-v1", requirement="RCT-011", scope="exploratory",
                      git=args.git, started=inv.now(), system=sys.platform, release=platform.release(),
                      machine=platform.machine(), python=sys.version, execution="FAIL",
                      admission="reject", isolation_prerequisites="unestablished",
                      configuration_control="unestablished", attempts="unknown", external="unknown",
                      preservation="unestablished", source="unestablished", storage="unestablished",
                      observation="incomplete", commands=[], probes={}, controls=[], streams={},
                      cases=[], branches={}, bytes=0, deny_syscalls=DENY, runtime_reads=[*LIBS, "/dev/null", "/dev/urandom"],
                      limitations=["Linux adapter only", "No full exec or filesystem attempt trace",
                                   "No aggregate kernel storage quota or hard cleanup deadline"],
                      stream_encoding="sha512 -> base64(zlib(bytes))",
                      limits=dict(seconds=STAGE, calls=CAP, timeout=inv.TIMEOUT, cleanup_seconds=2,
                                  streams=BUDGET, stream=inv.LIMIT, file=inv.FILE_LIMIT,
                                  address=inv.ADDRESS_LIMIT, entries=inv.TEMP_ENTRIES, temp=inv.TEMP_LIMIT))
        try:
            report["modules"] = {p.name: inv.file_digest(p) for p in map(
                Path, (__file__, physical.__file__, inv.__file__))}
            collect(report)
        except Exception as exc:
            report.update(execution="FAIL", error=repr(exc), failure="infrastructure or unexpected measurement")
            if report["commands"] and report["commands"][-1].get("observed_status") == -signal.SIGSYS:
                report["attempts"] = "fatal trap observed, inspect profile"
            print(exc, file=sys.stderr)
        report.update(completed=inv.now(), calls=len(report["commands"]))
        json.dump(report, out, sort_keys=True, separators=(",", ":"))
        out.write("\n")
    print(report["calls"], "Git calls", report["execution"], report["admission"])
    return int(report["execution"] != "PASS")


if __name__ == "__main__":
    sys.exit(main())
