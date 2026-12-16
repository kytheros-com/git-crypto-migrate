"""Trusted synthetic Linux maintenance and exclusion probes. No repository arguments."""
import argparse
import os
import platform
import sys
import tempfile
import time

from pathlib import Path
from unittest.mock import patch

import audit_acceleration as audit
import physical_inventory as pi
import cruft

iso, inv, cap, physical, require = pi.iso, pi.inv, pi.cap, pi.physical, pi.require


def generate(report, cwd, args, data=b""):
    # Only trusted construction. git gc and repack dispatch pinned Git children.
    spawning = args[0] in ("gc", "repack")
    denied = [s for s in iso.DENY if not spawning or s not in ("fork", "vfork", "clone", "clone3")]
    if spawning:
        report["construction_deny"] = denied
    with patch.object(iso, "DENY", denied), patch.dict(iso.BASE, GIT_EXEC_PATH="/usr/bin"):
        return iso.run(report, cwd, args, data, write=True)


def fixture(fmt):
    objects, tip = cap.oracle(fmt)
    body = f"object {tip}\ntype commit\ntag v1\ntagger {physical.IDENT}\nrelease\n".encode()
    tag = physical.native(fmt, "tag", body)
    objects[tag] = dict(kind="tag", length=len(body), payload_sha512=inv.retain(body),
                        edges=[tip], structure=physical.edges(fmt, "tag", body))
    return objects, tip, tag


def build(report, cwd, fmt, bare, extra):
    cwd.mkdir()
    generate(report, cwd, ["init", "-q", "--template=", "-b", "main", "--object-format="+fmt]
             + (["--bare"] if bare else []))
    admin = cwd if bare else cwd/".git"
    objects, tip, tag = fixture(fmt)
    domain = set(objects) if extra else inv.closure(objects, [tag])
    for path, data in cap.storage(fmt, {k: objects[k] for k in sorted(domain)}, "loose").items():
        iso.put(admin, path, data)
    if extra:
        times = cruft.timetable(domain-inv.closure(objects, [tag]))
        for oid, stamp in times.items():
            os.utime(admin/iso.loose(oid), (stamp, stamp))
    iso.put(admin, "refs/heads/main", (tip+"\n").encode())
    iso.put(admin, "refs/tags/v1", (tag+"\n").encode())
    for args in (["repack", "-ad"], ["gc", "--quiet"]):
        generate(report, cwd, args)
    if not extra and not list(admin.glob("objects/pack/*.bitmap")):
        generate(report, cwd, ["repack", "-ad", "--write-bitmap-index"])
    return admin, objects, tip, tag


def files(root):
    return {path: pi.retained(key) for path, (_, key) in iso.snapshot(root).items() if key is not None}


def install(root, data):
    for path, raw in data.items():
        iso.put(root, path, raw)
    for path in ("refs/heads", "refs/tags", "objects/info", "objects/pack"):
        (root/path).mkdir(parents=True, exist_ok=True)


def measure(report, root, fmt, bare):
    label = fmt+("-bare" if bare else "-ordinary")
    case = report["cases"][label] = dict(first=len(report["commands"]), views={})
    # Separate disposable baseline includes unreachable objects during gc.
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        admin, objects, tip, tag = build(report, Path(tmp)/"extra", fmt, bare, True)
        prefix = "" if bare else ".git"
        gc = files(admin)
        expected = {k: (o["kind"], inv.payload(o)) for k, o in objects.items()}
        hidden = set(objects)-inv.closure(objects, [tag])
        data = cruft.augment(fmt, gc, objects, hidden)
        source = Path(tmp)/"frozen"
        install(source/prefix, data)
        record = case["cruft"] = dict(before=iso.snapshot(source))
        record["findings"], clean = cruft.assess(fmt, bare, gc, files(source/prefix), expected, tip, tag)
        view = Path(tmp)/"view"
        install(view/prefix, clean)
        require(files(view/prefix) == clean, "cruft capture")
        for args, stdin, output in audit.queries(fmt, bare, expected, tip, tag):
            require(iso.run(report, view, args, stdin) == output, "cruft reader "+str(args))
        record["after"] = iso.snapshot(source)
        require(record["before"] == record["after"], "cruft mutation")
    case["ordinary"] = len(report["commands"])
    prefix = "" if bare else ".git"
    admin, objects, tip, tag = build(report, root/"build", fmt, bare, False)
    expected = {k: (o["kind"], inv.payload(o)) for k, o in objects.items()}
    original = files(admin)
    require(original["config"] == iso.config(fmt, bare, True), "original config")
    case["split"] = len(report["commands"])
    generation = root/"layers"
    install(generation/prefix, {k: v for k, v in original.items() if k != audit.GRAPH})
    for key in [objects[tip]["edges"][1], tip]:
        generate(report, generation, ["commit-graph", "write", "--split=no-merge", "--stdin-commits"],
                 inv.lines([key]))
    split = files(generation/prefix)
    case["sources"] = {}
    for name, data in (("mono", original), ("split", split)):
        data["config"] += audit.SETTINGS
        # Additional copies made before freezing. No later modification.
        for style in ("ref", "ofs"):
            data.update(cap.pack(fmt, objects, list(objects)[:3], style))
        data.update(cap.storage(fmt, {k: objects[k] for k in list(objects)[:3]+[
            k for k in objects if inv.payload(objects[k]) == b"unreachable"]}, "loose"))
        install(root/name/prefix, data)
        state = audit.inspect(fmt, bare, data, expected, tip, tag)
        case["sources"][name] = dict(before=iso.snapshot(root/name), state=state,
                                    ledger=audit.ledger(data, state["candidates"]))
    before_gc = report["commands"][case["ordinary"]+1]["after"]
    previous = next(pi.retained(key) for p, (_, key) in before_gc.items() if p.endswith(".rev"))
    case["controls"] = audit.controls(original, fmt, bare, expected, tip, tag, previous, split)
    for label, omitted in audit.VIEWS.items():
        name = "split" if "split" in label else "mono"
        source = root/name
        data = files(source/prefix)
        classes = case["sources"][name]["state"]["candidates"]
        data = {p: raw for p, raw in data.items() if classes.get(p) not in omitted}
        data["config"] = iso.config(fmt, bare)
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            view = Path(tmp)
            install(view/prefix, data)
            require(files(view/prefix) == data, "capture")
            case["views"][label] = len(report["commands"])
            for args, stdin, output in audit.queries(fmt, bare, expected, tip, tag):
                require(iso.run(report, view, args, stdin) == output, "reader "+str(args))
    for name, evidence in case["sources"].items():
        evidence["after"] = iso.snapshot(root/name)
        require(evidence["before"] == evidence["after"], "mutation")
    case["end"] = len(report["commands"])


def collect(report):
    inv.deadline = time.monotonic()+iso.STAGE
    inv.streams = report["streams"]
    with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
        root = Path(tmp)
        report["root"] = tmp
        iso.preflight(report, root)
        report["distribution"] = platform.freedesktop_os_release()["PRETTY_NAME"]
        require(report["distribution"] == "Ubuntu 24.04.5 LTS", "outside Ubuntu profile")
        report["git_sha512"] = inv.file_digest(iso.GIT)
        require(iso.GIT.resolve(strict=True) == iso.GIT and report["git_sha512"] == iso.IDENTITY, "Git")
        meta = root/"metadata"
        meta.mkdir()
        report["version"] = iso.run(report, meta, ["--version"]).decode()
        require(report["version"] == physical.UBUNTU[1], "version")
        report["build"] = iso.run(report, meta, ["version", "--build-options"]).decode()
        for fmt in inv.WIDTH:
            for bare in (False, True):
                with tempfile.TemporaryDirectory(dir=root) as folder:
                    measure(report, Path(folder), fmt, bare)
    report["git_final_sha512"] = inv.file_digest(iso.GIT)
    require(report["git_final_sha512"] == iso.IDENTITY and time.monotonic() <= inv.deadline, "final")
    report["calls"] = len(report["commands"])
    report.update(execution="PASS", isolation="partial", qualification="unestablished",
                  resource_limit_failures=[])
    try:
        audit.replay(report)
        require(time.monotonic() <= inv.deadline, "stage")
    except Exception:
        report["execution"] = "FAIL"
        raise


LIMIT = pi.LIMIT
canonical = pi.canonical
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--git", choices=[str(iso.GIT)], default=str(iso.GIT))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    os.umask(0o077)
    try:
        out = args.output.open("xb")
    except OSError as exc:
        parser.error(str(exc))
    with out:
        report = dict(schema="acceleration-experiment-v2", started=inv.now(), requirement="RCT-005–012,015",
                      scope="exploratory", git=args.git, system=sys.platform, release=platform.release(),
                      machine=platform.machine(), python=sys.version, execution="FAIL", admission="reject",
                      isolation="unestablished", probes={}, commands=[], bytes=0, streams={}, cases={},
                      deny_syscalls=iso.DENY, runtime_reads=[*iso.LIBS, "/dev/null", "/dev/urandom"],
                      limitations=["No complete attempt trace", "Fixture grammar only", "No signatures",
                                   "No aggregate kernel storage quota or hard cleanup deadline"],
                      limits=dict(seconds=iso.STAGE, calls=iso.CAP, timeout=inv.TIMEOUT, cleanup_seconds=2,
                                  streams=iso.BUDGET, evidence=LIMIT, stream=inv.LIMIT, file=inv.FILE_LIMIT,
                                  address=inv.ADDRESS_LIMIT, entries=inv.TEMP_ENTRIES, temp=inv.TEMP_LIMIT))
        try:
            report["modules"] = {p.name: inv.file_digest(p) for p in map(
                Path, (__file__, cruft.__file__, audit.__file__, audit.old.__file__, pi.__file__, cap.__file__, iso.__file__, physical.__file__, inv.__file__))}
            collect(report)
        except Exception as exc:
            report.update(error=repr(exc), failure="infrastructure or unexpected measurement")
            print(exc, file=sys.stderr)
        report.update(completed=inv.now(), calls=len(report["commands"]))
        data = canonical(report)+b"\n"
        if len(data) > LIMIT:
            report.update(execution="FAIL", error="evidence limit")
            data = canonical(dict(schema=report["schema"], execution="FAIL", admission="reject",
                                  error=report["error"])) + b"\n"
        out.write(data)
    print(report["calls"], "Git calls", report["execution"], report["admission"])
    return int(report["execution"] != "PASS")


if __name__ == "__main__":
    sys.exit(main())
