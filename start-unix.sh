#!/bin/sh
set -eu
cd "$(dirname "$0")"
if [ -x .venv/bin/python ]; then exec .venv/bin/python nexus.py --open "$@"; fi
exec python3 nexus.py --open "$@"
