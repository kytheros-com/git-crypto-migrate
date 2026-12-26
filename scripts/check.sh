#!/bin/sh
# From the repository root. Each stage records its own exit before continuing.
set -eu

usage() {
    echo "Usage: sh scripts/check.sh level1|level2"
    echo "level1: static checks and one measured pytest run"
    echo "level2: comprehensive profile plus vectors, dependencies and local docs"
}

case "$#:${1-}" in
    1:level1|1:level2) level=$1 ;;
    1:-h|1:--help) usage; exit 0 ;;
    *) echo "Expected exactly one development level." >&2; usage >&2; exit 2 ;;
esac

PATH=/usr/bin:/bin
export PATH
umask 077
start=$(date +%s)
scratch=$(mktemp -d /tmp/gcm-check.XXXXXXXX)
trap 'rm -rf -- "$scratch"' EXIT
python=.venv/bin/python
ruff=.venv/bin/ruff
failed=0
summary=
coverage_dir=unavailable

run_controlled() {
    env -i PATH="$PATH" LC_ALL=C.UTF-8 HOME="$scratch" TMPDIR="$scratch" \
        PIP_CONFIG_FILE=/dev/null PIP_NO_INDEX=1 PIP_DISABLE_PIP_VERSION_CHECK=1 "$@"
}

run_stage() {
    label=$1
    shift
    echo
    echo "==> $label"
    code=0
    run_controlled "$@" || code=$?
    if [ "$code" -eq 0 ]; then
        result=PASS
    else
        result="FAIL (exit $code)"
        failed=1
    fi
    echo "$label: $result"
    summary="$summary
  $label: $result"
}

echo "Development checks ($level)"
head=$(run_controlled git rev-parse --verify HEAD) || exit 2
state=$(run_controlled git --no-optional-locks status --short --branch --untracked-files=all) || exit 2
echo "HEAD $head"
printf '%s\n' "$state"

run_stage "Interpreter" "$python" -IB - <<'PY'
from pathlib import Path
import sys
import sysconfig
import tomllib

expected = tomllib.loads(Path("pyproject.toml").read_text())["tool"]["git-crypto-migrate"]
print(sys.executable, sys.version, "GIL", sys._is_gil_enabled())
if (sys.implementation.name != "cpython" or sys.version.split()[0] != expected["development-python"]
        or sysconfig.get_config_var("Py_GIL_DISABLED") != 0 or not sys._is_gil_enabled()
        or Path(sys.prefix).resolve() != Path(".venv").resolve() or sys.prefix == sys.base_prefix):
    raise SystemExit("Expected the accepted local CPython GIL environment")
PY
python_status=$code

if [ "$python_status" -eq 0 ]; then
    run_stage "Development tools" "$python" -IB - "$level" <<'PY'
from importlib.metadata import version
from pathlib import Path
import sys

required = {"mypy", "ruff", "pytest", "hypothesis", "coverage"}
for line in Path("requirements/dev.in").read_text().splitlines():
    name, _, pin = line.partition("==")
    if name in required:
        actual = version(name)
        print(name, actual)
        if actual != pin:
            raise SystemExit(f"Expected {name} {pin}")
        required.remove(name)
if required:
    raise SystemExit(f"Missing pins: {sorted(required)}")
if sys.argv[1] == "level2":
    print("pip", version("pip"))
PY
    run_stage "Architectural dependencies" "$python" -IB scripts/check-dependencies.py
    discovery=$code
    if [ "$discovery" -le 1 ]; then
        run_stage "Production mypy" "$python" -IB -m mypy --no-incremental
        run_stage "Development mypy" env MYPYPATH=src "$python" -IB -m mypy --config-file= --check-untyped-defs \
            --exclude '^tests/fixtures/' tests scripts
        run_stage "Ruff lint" "$ruff" check --no-fix src/git_crypto_migrate tests
        run_stage "Ruff format" "$ruff" format --diff src/git_crypto_migrate tests

        run_stage "Pytest with coverage ($level)" sh scripts/test.sh --coverage \
            --record-dir "$scratch/directory" --hypothesis-profile="$level"
        if [ -s "$scratch/directory" ]; then
            coverage_dir=$(cat "$scratch/directory")
        fi
        if [ "$code" -ne 0 ]; then
            echo "Coverage review incomplete. Reports are diagnostic only."
        elif [ "$coverage_dir" = unavailable ]; then
            echo "Missing coverage directory from test launcher." >&2
            failed=1
        else
            run_stage "Coverage review" "$python" -IB scripts/check-coverage.py "$coverage_dir"
        fi
    else
        echo "Source checks and tests incomplete because discovery failed."
    fi

    if [ "$level" = level2 ]; then
        for amendment in 6 6-follow-up 7; do
            run_stage "Amendment $amendment" "$python" -IB "docs/amendment-$amendment-vectors/check.py"
        done
        run_stage "Dependency consistency" "$python" -IB -m pip --no-cache-dir check
        run_stage "Local documentation" "$python" -IB scripts/check-docs.py
    fi
else
    echo "Checks incomplete because the development interpreter is unavailable."
fi

echo
echo "$level summary for HEAD $head"
printf '%s\n%s\n' "$state" "$summary"
echo "Coverage directory: $coverage_dir"
if [ "$failed" = 0 ]; then
    echo "Applicable automated checks passed."
else
    echo "Checks failed or incomplete." >&2
fi
echo "Elapsed: $(($(date +%s) - start)) s"
exit "$failed"
