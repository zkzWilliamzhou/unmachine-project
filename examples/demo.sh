#!/usr/bin/env sh
# Reproduce the README demo without touching your real home directory.
# Usage: sh examples/demo.sh
set -eu

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

mkdir -p "$WORK/home" "$WORK/proj"
printf 'present\n' > "$WORK/home/.unmachine_demo"

cat > "$WORK/proj/run.py" <<'PY'
import os

marker = os.path.join(os.path.expanduser("~"), ".unmachine_demo")
print("found" if os.path.exists(marker) else "missing")
PY

PYTHON="${PYTHON:-python3}"

echo "unmachine demo: a script that silently reads a dotfile in HOME"
echo "temp fixture: $WORK"
echo

set +e
HOME="$WORK/home" PYTHONPATH="$ROOT/src" "$PYTHON" -m unmachine \
  --matrix quick --project-root "$WORK/proj" -- "$PYTHON" run.py
status=$?
set -e

echo
echo "Actual exit code: $status"
echo "Expected: DEPENDS_ON with factor home_state, exit code 1."
echo "The untracked_files line is INCONCLUSIVE because the fixture has no git index."
exit "$status"
