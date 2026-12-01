#!/usr/bin/env python3
"""Run unittest commands under an exclusive lock with bounded output.

Works from both the main checkout and git worktrees by resolving the shared
repository virtualenv interpreter via git-common-dir.

Subcommands:
  one   <unittest-args...>                  Run one test case, class or pattern.
  suite <log-path> [-- <unittest-args...>]  Run the suite to a log and print summary + failures only.
  cov   <log-path> --include <globs>        Run suite under coverage to a log and print report.
"""
import argparse
import fcntl
import os
import re
import subprocess
import sys

LOCK_PATH = os.path.expanduser("~/.mailquery/suite.lock")
MAX_FAIL_LINES = 40
MAX_ONE_LINES = 60
FAIL_RE = re.compile(r"^(FAIL|ERROR): .+")
RAN_RE = re.compile(r"^Ran \d+ tests? in ")
STATUS_RE = re.compile(r"^(OK|FAILED)(\s+\(.*\))?$")


def resolve_python(cwd: str) -> str:
    env_py = os.environ.get("MAILQUERY_PYTHON")
    if env_py and os.path.isfile(env_py) and os.access(env_py, os.X_OK):
        return env_py
    try:
        common = subprocess.check_output(
            ["git", "rev-parse", "--git-common-dir"],
            cwd=cwd, stderr=subprocess.DEVNULL, text=True,
        ).strip()
        common_abs = os.path.abspath(os.path.join(cwd, common))
        candidate = os.path.join(os.path.dirname(common_abs), ".venv", "bin", "python")
        if os.path.isfile(candidate) and os.access(candidate, os.X_OK):
            return candidate
    except (subprocess.SubprocessError, OSError):
        pass
    local = os.path.join(cwd, ".venv", "bin", "python")
    if os.path.isfile(local) and os.access(local, os.X_OK):
        return local
    return sys.executable


def run_locked(cmd: list[str], cwd: str, stdout_file=None) -> subprocess.CompletedProcess:
    os.makedirs(os.path.dirname(LOCK_PATH), exist_ok=True)
    with open(LOCK_PATH, "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if stdout_file is not None:
            return subprocess.run(cmd, cwd=cwd, stdout=stdout_file, stderr=subprocess.STDOUT)
        return subprocess.run(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)


def summarize_log(log_path: str) -> tuple[list[str], list[str]]:
    summary: list[str] = []
    failures: list[str] = []
    with open(log_path, "r", encoding="utf-8", errors="replace") as fh:
        for raw in fh:
            line = raw.rstrip("\r\n")
            if FAIL_RE.match(line):
                failures.append(line)
            elif RAN_RE.match(line) or STATUS_RE.match(line):
                summary.append(line)
    return summary, failures


def print_bounded_summary(rc: int, log_path: str) -> None:
    summary, failures = summarize_log(log_path)
    print(f"exit={rc}")
    print(f"log={log_path}")
    for line in summary[-2:]:
        print(line)
    if failures:
        for line in failures[:MAX_FAIL_LINES]:
            print(line)
        if len(failures) > MAX_FAIL_LINES:
            print(f"... and {len(failures) - MAX_FAIL_LINES} more failures (inspect {log_path} in ranges)")
    elif rc != 0:
        with open(log_path, "r", encoding="utf-8", errors="replace") as fh:
            tail = [l.rstrip("\r\n") for l in fh][-20:]
        for line in tail:
            print(line)


def cmd_one(args: argparse.Namespace, cwd: str, python: str) -> int:
    ut_args = args.unittest_args
    if ut_args and ut_args[0] == "--":
        ut_args = ut_args[1:]
    if not ut_args:
        print("error: provide a test target or -k pattern", file=sys.stderr)
        return 2
    proc = run_locked([python, "-B", "-m", "unittest", *ut_args], cwd=cwd)
    lines = (proc.stdout or "").splitlines()
    if len(lines) <= MAX_ONE_LINES:
        if lines:
            print("\n".join(lines))
    else:
        head = lines[:15]
        tail = lines[-(MAX_ONE_LINES - 16):]
        print("\n".join(head))
        print(f"... ({len(lines) - len(head) - len(tail)} lines omitted) ...")
        print("\n".join(tail))
    return proc.returncode


def cmd_suite(args: argparse.Namespace, cwd: str, python: str) -> int:
    ut_args = args.unittest_args
    if ut_args and ut_args[0] == "--":
        ut_args = ut_args[1:]
    if not ut_args:
        ut_args = ["discover", "-s", "tests", "-t", "."]
    log_path = os.path.abspath(args.log_path)
    os.makedirs(os.path.dirname(log_path), exist_ok=True)
    with open(log_path, "w", encoding="utf-8") as fh:
        proc = run_locked([python, "-B", "-m", "unittest", *ut_args], cwd=cwd, stdout_file=fh)
    print_bounded_summary(proc.returncode, log_path)
    return proc.returncode


def cmd_cov(args: argparse.Namespace, cwd: str, python: str) -> int:
    ut_args = args.unittest_args
    if ut_args and ut_args[0] == "--":
        ut_args = ut_args[1:]
    if not ut_args:
        ut_args = ["discover", "-s", "tests", "-t", "."]
    log_path = os.path.abspath(args.log_path)
    os.makedirs(os.path.dirname(log_path), exist_ok=True)
    os.makedirs(os.path.dirname(LOCK_PATH), exist_ok=True)
    with open(LOCK_PATH, "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        with open(log_path, "w", encoding="utf-8") as fh:
            run_proc = subprocess.run(
                [python, "-B", "-m", "coverage", "run", "-m", "unittest", *ut_args],
                cwd=cwd, stdout=fh, stderr=subprocess.STDOUT,
            )
        rep_cmd = [python, "-m", "coverage", "report"]
        if args.include:
            rep_cmd.extend(["--include", args.include])
        rep_proc = subprocess.run(
            rep_cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
        )
    print_bounded_summary(run_proc.returncode, log_path)
    rep_lines = (rep_proc.stdout or "").splitlines()
    for line in rep_lines[:40]:
        print(line)
    if len(rep_lines) > 40:
        print(f"... ({len(rep_lines) - 40} report lines omitted)")
    return run_proc.returncode or rep_proc.returncode


def main() -> int:
    argv = sys.argv[1:]
    extra: list[str] = []
    if "--" in argv:
        idx = argv.index("--")
        extra = argv[idx + 1:]
        argv = argv[:idx]

    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cwd", default=None, help="checkout or worktree directory (default: current directory)")
    sub = ap.add_subparsers(dest="mode", required=True)

    p_one = sub.add_parser("one", help="run one test target or -k pattern")
    p_one.add_argument("unittest_args", nargs=argparse.REMAINDER)

    p_suite = sub.add_parser("suite", help="run full suite to log and print summary + failing tests only")
    p_suite.add_argument("log_path", help="destination log file outside the checkout")
    p_suite.add_argument("unittest_args", nargs="*")

    p_cov = sub.add_parser("cov", help="run coverage over the suite to log and print report")
    p_cov.add_argument("log_path", help="destination log file outside the checkout")
    p_cov.add_argument("--include", default="", help="comma-separated glob patterns for coverage report")
    p_cov.add_argument("unittest_args", nargs="*")

    args = ap.parse_args(argv)
    if extra:
        args.unittest_args = list(args.unittest_args) + extra
    cwd = os.path.abspath(args.cwd or os.environ.get("MAILQUERY_DIR") or os.getcwd())
    python = resolve_python(cwd)
    if args.mode == "one":
        return cmd_one(args, cwd, python)
    if args.mode == "suite":
        return cmd_suite(args, cwd, python)
    return cmd_cov(args, cwd, python)


if __name__ == "__main__":
    sys.exit(main())
