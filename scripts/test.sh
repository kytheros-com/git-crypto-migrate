#!/bin/sh
# Run from the checkout root. Clear inherited startup controls before Python runs.
set -eu
umask 077
scratch=$(mktemp -d /tmp/gcm.XXXXXXXX)
trap 'rm -rf -- "$scratch"' EXIT

run_module() {
    env -i PATH=/usr/bin:/bin LC_ALL=C.UTF-8 HOME="$scratch" TMPDIR="$scratch" \
        PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 HYPOTHESIS_NO_PLUGINS=1 \
        HYPOTHESIS_STORAGE_DIRECTORY="$scratch/hypothesis" \
        .venv/bin/python -IB -m "$@"
}

if [ "${1-}" != --coverage ]; then
    run_module pytest "$@"
    exit 0
fi
shift
html=no
if [ "${1-}" = --html ]; then
    html=yes
    shift
fi

mkdir -p coverage/runs
out=$(mktemp -d coverage/runs/run.XXXXXXXX)
echo "Coverage directory: $out"

run_coverage() {
    command_name=$1
    shift
    run_module coverage "$command_name" --rcfile=pyproject.toml --data-file="$out/.coverage" "$@"
}

# A report from a failed run is diagnostic only. Retain the original failure.
status=0
run_coverage run -m pytest "$@" || status=$?
echo "$status" > "$out/run.status"
if [ "$status" -ne 0 ]; then
    echo "Instrumented run failed ($status). Reports are diagnostic only." >&2
fi

report_status=0
run_coverage report || report_status=$?
run_coverage json -o "$out/coverage.json" || report_status=$?
if [ "$html" = yes ]; then
    run_coverage html -d "$out/html" || report_status=$?
fi
echo "$report_status" > "$out/report.status"
if [ "$status" -ne 0 ]; then
    exit "$status"
fi
exit "$report_status"
