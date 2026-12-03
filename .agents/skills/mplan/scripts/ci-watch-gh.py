#!/usr/bin/env python3
"""Watch a GitHub Actions workflow run for a commit SHA or branch.

Discovers the matching run, blocks via `gh run watch`, and automatically
re-runs failed jobs when all non-passing jobs were cancelled without any
failed step (such as runner queue timeouts).

Requirements:
  - Python >= 3.10
  - `git` on PATH (used when resolving `--branch` to a commit SHA)
  - Authenticated `gh` CLI on PATH (GitHub Actions)

Exit codes:
  0  Run concluded with success.
  1  Real job failure or retry limit exhausted.
  2  Argument error, missing `gh` CLI, or discovery timeout.
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
import time
from typing import Any

HEX_SHA_RE = re.compile(r"^[0-9a-fA-F]{7,40}$")
PASS_CONCLUSIONS = {"success", "skipped", "neutral"}
REAL_FAILURE_CONCLUSIONS = {"failure", "timed_out", "action_required", "startup_failure"}
ACTIVE_STATUSES = {"queued", "in_progress", "waiting", "pending", "requested"}
MAX_PLAIN_LINES = 35
MAX_LOG_LINES_PER_JOB = 20
VIEW_JSON_FIELDS = "conclusion,status,url,jobs,attempt"
VIEW_RETRIES = 3
MAX_ACTIVE_REWATCHES = 10
MAX_ERROR_CHARS = 240


def run_cmd(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)


def resolve_target_sha(sha: str | None, branch: str | None) -> str | None:
    if sha:
        return sha.lower()
    if not branch:
        return None
    proc = run_cmd(["git", "rev-parse", branch])
    if proc.returncode == 0:
        resolved = proc.stdout.strip().lower()
        if HEX_SHA_RE.match(resolved):
            return resolved
    return None


def match_run(runs: list[dict[str, Any]], target_sha: str | None) -> dict[str, Any] | None:
    if not runs:
        return None
    if not target_sha:
        return runs[0]
    for run in runs:
        head_sha = str(run.get("headSha") or "").lower()
        if head_sha and (head_sha.startswith(target_sha) or target_sha.startswith(head_sha)):
            return run
    return None


def list_runs(branch: str | None, workflow: str | None) -> list[dict[str, Any]]:
    cmd = [
        "gh", "run", "list",
        "--json", "databaseId,headSha,status,conclusion,url,workflowName,event",
        "--limit", "20",
    ]
    if branch:
        cmd.extend(["--branch", branch])
    if workflow:
        cmd.extend(["--workflow", workflow])
    proc = run_cmd(cmd)
    if proc.returncode != 0:
        return []
    try:
        data = json.loads(proc.stdout or "[]")
    except json.JSONDecodeError:
        return []
    return data if isinstance(data, list) else []


def discover_run(
    target_sha: str | None,
    branch: str | None,
    workflow: str | None,
    timeout_s: float,
    poll_s: float,
) -> dict[str, Any] | None:
    deadline = time.monotonic() + max(0.0, timeout_s)
    while True:
        runs = list_runs(branch, workflow)
        found = match_run(runs, target_sha)
        if found is not None:
            return found
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return None
        time.sleep(min(poll_s, remaining))


def summarize_error(stderr: str, fallback: str) -> str:
    lines = [line.strip() for line in (stderr or "").splitlines() if line.strip()]
    text = " | ".join(lines) if lines else fallback
    if len(text) > MAX_ERROR_CHARS:
        return text[: MAX_ERROR_CHARS - 3] + "..."
    return text


def view_run(
    run_id: int,
    retries: int = VIEW_RETRIES,
    poll_s: float = 0.0,
) -> tuple[dict[str, Any] | None, str | None]:
    attempts = max(1, retries)
    last_error = "gh run view failed"
    for attempt_idx in range(attempts):
        if attempt_idx > 0 and poll_s > 0:
            time.sleep(poll_s)
        proc = run_cmd(["gh", "run", "view", str(run_id), "--json", VIEW_JSON_FIELDS])
        if proc.returncode != 0:
            last_error = summarize_error(proc.stderr, f"gh run view exited {proc.returncode}")
            continue
        try:
            data = json.loads(proc.stdout or "{}")
        except json.JSONDecodeError:
            last_error = "invalid JSON from gh run view"
            continue
        if isinstance(data, dict):
            return data, None
        last_error = "unexpected JSON payload from gh run view"
    return None, last_error


def find_failed_step(job: dict[str, Any]) -> str | None:
    steps = job.get("steps") or []
    for step in steps:
        if isinstance(step, dict) and step.get("conclusion") == "failure":
            return str(step.get("name") or "unnamed-step")
    return None


def classify_jobs(jobs: list[dict[str, Any]]) -> tuple[int, list[dict[str, Any]], list[dict[str, Any]]]:
    passed = 0
    recoverable: list[dict[str, Any]] = []
    real_failures: list[dict[str, Any]] = []
    for job in jobs:
        conclusion = str(job.get("conclusion") or "").lower()
        failed_step = find_failed_step(job)
        if conclusion in PASS_CONCLUSIONS and failed_step is None:
            passed += 1
            continue
        entry = {
            "id": job.get("databaseId") or job.get("id"),
            "name": str(job.get("name") or "unnamed-job"),
            "conclusion": conclusion or "unknown",
            "failed_step": failed_step,
        }
        if conclusion == "cancelled" and failed_step is None:
            recoverable.append(entry)
        else:
            real_failures.append(entry)
    return passed, recoverable, real_failures


def wait_for_rerun_start(run_id: int, prev_attempt: int | None, poll_s: float) -> None:
    max_checks = 6
    for _ in range(max_checks):
        time.sleep(poll_s)
        info, _ = view_run(run_id, retries=1, poll_s=0.0)
        if not info:
            continue
        status = str(info.get("status") or "").lower()
        attempt = info.get("attempt")
        if status in ACTIVE_STATUSES:
            return
        if prev_attempt is not None and isinstance(attempt, int) and attempt > prev_attempt:
            return


def fetch_failed_log_tail(run_id: int, job_id: Any, max_lines: int) -> list[str]:
    if not job_id or max_lines <= 0:
        return []
    proc = run_cmd(["gh", "run", "view", str(run_id), "--job", str(job_id), "--log-failed"])
    if proc.returncode != 0 or not proc.stdout:
        return []
    useful = [line.rstrip() for line in proc.stdout.splitlines() if line.strip()]
    return useful[-max_lines:]


def format_plain(payload: dict[str, Any]) -> str:
    lines = [
        f"CI status: {payload['status']}",
        f"run_id: {payload['run_id']}",
        f"sha: {payload['sha']}",
        f"reruns_used: {payload['reruns_used']}/{payload['max_reruns']}",
        f"jobs: {payload['jobs_passed']}/{payload['jobs_total']} passed",
        f"url: {payload['url']}",
    ]
    if payload.get("error"):
        lines.append(f"error: {payload['error']}")
    non_green = payload.get("failed_jobs") or []
    for job in non_green:
        step_part = f" failed_step={job['failed_step']}" if job.get("failed_step") else ""
        lines.append(f"- {job['name']}: {job['conclusion']}{step_part}")
        for log_line in job.get("log_tail") or []:
            if len(lines) >= MAX_PLAIN_LINES - 1:
                break
            lines.append(f"  | {log_line}")
    if len(lines) > MAX_PLAIN_LINES:
        lines = lines[: MAX_PLAIN_LINES - 1] + ["... (output truncated)"]
    return "\n".join(lines)


def emit_result(payload: dict[str, Any], as_json: bool) -> None:
    if as_json:
        print(json.dumps(payload))
    else:
        print(format_plain(payload))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Watch a GitHub Actions run and re-run recoverable cancelled jobs. "
            "Requires `git` and an authenticated `gh` CLI on PATH."
        ),
    )
    parser.add_argument("--sha", default=None, help="Commit SHA or prefix (>=7 hex chars) to watch.")
    parser.add_argument("--branch", default=None, help="Branch to resolve SHA or list runs from.")
    parser.add_argument("--workflow", default=None, help="Optional workflow name or filename.")
    parser.add_argument("--max-reruns", type=int, default=2, help="Max automatic reruns for cancelled jobs.")
    parser.add_argument("--discover-timeout", type=float, default=120.0, help="Seconds to wait for run discovery.")
    parser.add_argument("--poll-interval", type=float, default=8.0, help="Seconds between discovery polls.")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Emit a single JSON object.")
    return parser


def validate_args(args: argparse.Namespace) -> str | None:
    if not args.sha and not args.branch:
        return "error: at least one of --sha or --branch is required"
    if args.sha and not HEX_SHA_RE.match(args.sha):
        return f"error: --sha must be 7-40 hex characters, got {args.sha!r}"
    if args.max_reruns < 0:
        return "error: --max-reruns must be >= 0"
    if args.discover_timeout < 0 or args.poll_interval < 0:
        return "error: timeout and poll interval must be >= 0"
    return None


def watch_loop(
    run_id: int,
    sha_short: str,
    initial_url: str,
    max_reruns: int,
    poll_s: float,
) -> tuple[int, dict[str, Any]]:
    reruns_used = 0
    active_rewatches = 0
    url = initial_url
    while True:
        run_cmd(["gh", "run", "watch", str(run_id)])
        info, view_err = view_run(run_id, retries=VIEW_RETRIES, poll_s=poll_s)
        if not info:
            payload = {
                "status": "error",
                "run_id": run_id,
                "sha": sha_short,
                "reruns_used": reruns_used,
                "max_reruns": max_reruns,
                "jobs_passed": 0,
                "jobs_total": 0,
                "url": url,
                "failed_jobs": [],
                "error": view_err or "gh run view failed",
            }
            return 2, payload

        url = str(info.get("url") or url)
        status = str(info.get("status") or "").lower()
        if status in ACTIVE_STATUSES:
            if active_rewatches < MAX_ACTIVE_REWATCHES:
                active_rewatches += 1
                time.sleep(poll_s)
                continue
            return 2, {
                "status": "error",
                "run_id": run_id,
                "sha": sha_short,
                "reruns_used": reruns_used,
                "max_reruns": max_reruns,
                "jobs_passed": 0,
                "jobs_total": 0,
                "url": url,
                "failed_jobs": [],
                "error": f"run remained {status} after {MAX_ACTIVE_REWATCHES} watch retries",
            }
        active_rewatches = 0

        conclusion = str(info.get("conclusion") or "").lower()
        jobs = info.get("jobs") or []
        passed, recoverable, real_failures = classify_jobs(jobs)

        if conclusion == "success":
            return 0, {
                "status": "success",
                "run_id": run_id,
                "sha": sha_short,
                "reruns_used": reruns_used,
                "max_reruns": max_reruns,
                "jobs_passed": passed,
                "jobs_total": len(jobs),
                "url": url,
                "failed_jobs": [],
            }

        if recoverable and not real_failures and reruns_used < max_reruns:
            prev_attempt = info.get("attempt")
            rerun_proc = run_cmd(["gh", "run", "rerun", str(run_id), "--failed"])
            if rerun_proc.returncode == 0:
                reruns_used += 1
                wait_for_rerun_start(run_id, prev_attempt if isinstance(prev_attempt, int) else None, poll_s)
                continue

        non_green = real_failures + recoverable
        budget = MAX_PLAIN_LINES - 6 - len(non_green)
        for job in real_failures:
            per_job = min(MAX_LOG_LINES_PER_JOB, max(0, budget))
            log_tail = fetch_failed_log_tail(run_id, job.get("id"), per_job)
            job["log_tail"] = log_tail
            budget -= len(log_tail)

        return 1, {
            "status": conclusion or "failure",
            "run_id": run_id,
            "sha": sha_short,
            "reruns_used": reruns_used,
            "max_reruns": max_reruns,
            "jobs_passed": passed,
            "jobs_total": len(jobs),
            "url": url,
            "failed_jobs": non_green,
        }


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    err = validate_args(args)
    if err:
        print(err, file=sys.stderr)
        return 2
    if shutil.which("gh") is None:
        print("error: 'gh' CLI not found on PATH", file=sys.stderr)
        return 2

    target_sha = resolve_target_sha(args.sha, args.branch)
    run = discover_run(target_sha, args.branch, args.workflow, args.discover_timeout, args.poll_interval)
    if run is None:
        msg = f"error: timed out after {args.discover_timeout}s waiting for CI run"
        print(msg, file=sys.stderr)
        return 2

    run_id = int(run["databaseId"])
    head_sha = str(run.get("headSha") or target_sha or "")
    sha_short = head_sha[:7] if head_sha else "unknown"
    url = str(run.get("url") or "")

    rc, payload = watch_loop(run_id, sha_short, url, args.max_reruns, args.poll_interval)
    emit_result(payload, args.as_json)
    if rc == 2 and payload.get("error"):
        print(f"error: {payload['error']}", file=sys.stderr)
    return rc


if __name__ == "__main__":
    sys.exit(main())
