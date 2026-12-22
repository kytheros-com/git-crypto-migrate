#!/bin/sh
# Run from the checkout root. Clear inherited startup controls before Python runs.
set -eu
umask 077
scratch=$(mktemp -d /tmp/gcm.XXXXXXXX)
trap 'rm -rf -- "$scratch"' EXIT

env -i PATH=/usr/bin:/bin LC_ALL=C.UTF-8 HOME="$scratch" TMPDIR="$scratch" \
    PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 HYPOTHESIS_NO_PLUGINS=1 \
    HYPOTHESIS_STORAGE_DIRECTORY="$scratch/hypothesis" \
    .venv/bin/python -IB -m pytest "$@"
