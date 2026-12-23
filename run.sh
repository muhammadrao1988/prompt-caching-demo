#!/bin/sh
# One command to run the demo.
# Usage:  ./run.sh            (or:  ./run.sh --no-cache  to compare)
cd "$(dirname "$0")" || exit 1
python3 demo.py "$@"
