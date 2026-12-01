#!/bin/bash
# Run one unittest command under an exclusive advisory lock so that only one
# test process runs at a time across parallel agents (shared ~/.mailquery).
# Usage: [MAILQUERY_DIR=<checkout>] [MAILQUERY_PYTHON=<interpreter>] bash scripts/run-serial.sh <unittest args...>
# Example: bash scripts/run-serial.sh tests.test_search -k ut_sr_23
# For a worktree without its own .venv, set MAILQUERY_PYTHON to the main venv python.
set -e
CHECKOUT="${MAILQUERY_DIR:-$(cd "$(dirname "$0")/.." && pwd)}"
PYTHON="${MAILQUERY_PYTHON:-$CHECKOUT/.venv/bin/python}"
[ -x "$PYTHON" ] || PYTHON="$(command -v python3)"
cd "$CHECKOUT"
exec "$PYTHON" -B - "$@" <<'PY'
import fcntl, os, subprocess, sys
with open(os.path.expanduser("~/.mailquery/suite.lock"), "w") as lock:
    fcntl.flock(lock, fcntl.LOCK_EX)
    sys.exit(subprocess.run(
        [sys.executable, "-B", "-m", "unittest", *sys.argv[1:]]
    ).returncode)
PY