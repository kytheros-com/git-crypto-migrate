"""Reconstruct one fresh, development-only environment from the reviewed local snapshot."""

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = Path.home() / ".local/git-crypto-migrate"
PREFIX = BASE / "interpreters/cpython-3.15.3-gil"
PYTHON = PREFIX / "bin/python3.15"
PIP = PREFIX / "lib/python3.15/ensurepip/_bundled/pip-26.3-py3-none-any.whl"
SNAPSHOT = "0e5c43bc541e8e7232dcc6eaac7a0bd27d5ff378bbb8f1f8a1e96ef1fc34d8f1"
STORE = BASE / "wheelhouse/cp315-linux-x86_64" / SNAPSHOT
LOCK = ROOT / "requirements/dev-cp315-linux-x86_64.txt"
DIRECT = {"mypy", "ruff", "pytest", "hypothesis", "coverage", "pytest-gremlins"}


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def check_inputs(store: Path, lock: Path) -> dict[str, str]:
    """Derive the only permitted requirements from digest-checked wheel names."""
    directory = store / "wheels"
    if directory.resolve() != directory or not directory.is_dir():
        raise ValueError("missing or aliased wheel directory")
    records = bytearray()
    pins = {}
    origins = {}
    for path in sorted(directory.iterdir(), key=lambda p: p.name.encode("ascii")):
        if path.is_symlink() or not path.is_file() or path.stat().st_nlink != 1:
            raise ValueError(f"aliased or irregular wheel: {path.name}")
        if path.suffix != ".whl":
            raise ValueError(f"unexpected file: {path.name}")
        name, version, _ = path.name.split("-", 2)
        name = name.lower().replace("_", "-")
        if name in pins:
            raise ValueError(f"duplicate distribution: {name}")
        sha = digest(path)
        records.extend(f"{sha}  {path.name}\n".encode("ascii"))
        pins[name] = f"{name}=={version} --hash=sha256:{sha}\n"
        origins[path.as_uri()] = sha
    if len(pins) != 16 or hashlib.sha256(records).hexdigest() != SNAPSHOT:
        raise ValueError("wheel population or digest differs from reviewed snapshot")
    if (store / "WHEELS.sha256").read_bytes() != records:
        raise ValueError("snapshot checksum list differs from wheels")
    expected = "".join(pins[key] for key in sorted(pins)).encode("ascii")
    for path in (lock, store / "requirements.txt"):
        if path.is_symlink() or path.read_bytes() != expected:
            raise ValueError(f"unexpected requirements, hashes or source directives in {path}")
    direct = (lock.parent / "dev.in").read_text(encoding="ascii").splitlines()
    if sorted(line for line in direct if line and not line.startswith("#")) != sorted(
        pins[key].split()[0] for key in DIRECT
    ):
        raise ValueError("direct dependency mismatch")
    return origins


def main() -> None:
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rebuild", action="store_true", help="create .venv-rebuild")
    args = parser.parse_args()
    if not sys.flags.isolated or not sys.dont_write_bytecode or sys.flags.optimize:
        parser.error("invoke the accepted interpreter with -IB")
    if (
        Path(sys.executable) != PYTHON
        or sys.prefix != str(PREFIX)
        or not sys._is_gil_enabled()
        or digest(PYTHON) != "20fd1cd781c3bc16dd7315dc1e44ca6d37ba588a2ffef6b35ef7e1151e74106f"
        or digest(PIP) != "f3b60b20ffaadd4415ed7957212a38ac63fa4c5fa375bd0f4a797777940fad13"
    ):
        parser.error("unexpected interpreter or bundled pip")
    origins = check_inputs(STORE, LOCK)
    target = ROOT / (".venv-rebuild" if args.rebuild else ".venv")
    target.mkdir(mode=0o700)
    python = target / "bin/python"
    report = Path(tempfile.mkdtemp(prefix="dev-", dir=BASE / "evidence"))
    print(f"Installation evidence: {report}", flush=True)
    with tempfile.TemporaryDirectory(prefix="dev-", dir="/tmp") as tmp:
        env = {
            "PATH": "/usr/bin:/bin",
            "LC_ALL": "C.UTF-8",
            "HOME": tmp,
            "TMPDIR": tmp,
            "PIP_CONFIG_FILE": os.devnull,
            "PIP_NO_INDEX": "1",
            "PIP_DISABLE_PIP_VERSION_CHECK": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONNOUSERSITE": "1",
            "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
        }

        def run(*command: str | Path) -> None:
            subprocess.run(command, env=env, cwd=tmp, check=True)

        run(PYTHON, "-IB", "-m", "venv", "--without-pip", "--without-scm-ignore-files", target)
        flags = ("install", "--no-index", "--no-cache-dir", "--only-binary=:all:", "--no-compile")
        run(
            PYTHON,
            "-IB",
            "-m",
            "pip",
            "--python",
            python,
            *flags,
            "--no-deps",
            "--report",
            report / "bootstrap.json",
            PIP,
        )
        run(
            python,
            "-IB",
            "-m",
            "pip",
            *flags,
            "--require-hashes",
            "--find-links",
            STORE / "wheels",
            "--report",
            report / "install.json",
            "-r",
            LOCK,
        )
        for filename, expected in [
            ("bootstrap.json", {PIP.as_uri(): digest(PIP)}),
            ("install.json", origins),
        ]:
            data = json.loads((report / filename).read_bytes())
            downloads = [row["download_info"] for row in data["install"]]
            actual = {d["url"]: d["archive_info"]["hashes"]["sha256"] for d in downloads}
            if (
                data["pip_version"] != "26.3"
                or actual != expected
                or len(downloads) != len(expected)
            ):
                raise ValueError(f"unexpected installer or artifacts in {filename}")
        run(python, "-IB", "-m", "pip", "check")
        run(
            python,
            "-IB",
            "-c",
            """
import importlib.metadata as md
import re, site, sys
from pathlib import Path
target, base, lock = map(Path, sys.argv[1:])
expected = [line.split()[0] for line in lock.read_text().splitlines()] + ["pip==26.3"]
actual = []
for dist in md.distributions():
    if not dist.locate_file("").is_relative_to(target):
        sys.exit("external distribution")
    name = re.sub(r"[-_.]+", "-", dist.name).lower()
    actual.append(f"{name}=={dist.version}")
if (sorted(actual) != sorted(expected) or site.ENABLE_USER_SITE or not sys._is_gil_enabled()
        or sys.prefix != str(target) or sys.base_prefix != str(base)):
    sys.exit("unexpected development environment")
""",
            target,
            PREFIX,
            LOCK,
        )


if __name__ == "__main__":
    main()
