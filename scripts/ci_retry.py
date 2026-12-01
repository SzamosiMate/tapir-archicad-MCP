"""Retry confirmed macOS allocation failures for current PR and master CI runs."""

import argparse
import json
import os
import subprocess
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.parse import urlencode

from scripts.github_actions import GitHub, output

MAX_CI_ATTEMPTS = 9  # Initial attempt plus up to eight retries, including manual ones.
CAPACITY_ERROR = "the job was not acquired by runner of type hosted even after multiple attempts"


def capacity_failure(github, job):
    if (
        job.get("status") != "completed"
        or job.get("steps") != []
        or not any(label.startswith("macos-") for label in job.get("labels", []))
    ):
        return False
    check_id = job.get("check_run_url", "").rsplit("/", 1)[-1]
    if not check_id.isdecimal():
        return False
    return any(
        CAPACITY_ERROR in annotation.get("message", "").casefold()
        for annotation in github.pages(f"check-runs/{check_id}/annotations")
    )


def capacity_retry_state(github, run):
    if run["status"] != "completed" or run["conclusion"] not in {"failure", "timed_out"}:
        return ""
    jobs = list(github.pages(f"actions/runs/{run['id']}/jobs?filter=latest", "jobs"))
    unsuccessful = [job for job in jobs if job["conclusion"] != "success"]
    if not unsuccessful or not all(capacity_failure(github, job) for job in unsuccessful):
        return ""
    return "retry" if run["run_attempt"] < MAX_CI_ATTEMPTS else "exhausted"


def current_run(github, run):
    """Use repository metadata only; never check out or execute PR code."""
    if run["repository"]["full_name"] != github.repo:
        return False
    if run["workflow_id"] != github.api("actions/workflows/test.yml")["id"]:
        return False
    if run["event"] == "push":
        # Older master commits can still be the target of an awaiting release.
        return run["head_branch"] == "master"
    if run["event"] != "pull_request":
        return False
    if not run.get("head_repository"):
        return False
    # Fork workflow_run payloads can omit pull_requests; fall back to open PRs.
    numbers = [pr["number"] for pr in run.get("pull_requests", [])]
    pulls = (github.api(f"pulls/{number}") for number in numbers) if numbers else github.pages("pulls?state=open")
    for pr in pulls:
        if (
            pr["state"] == "open"
            and pr["base"]["ref"] == "master"
            and pr["head"].get("repo")
            and pr["head"]["repo"]["full_name"] == run["head_repository"]["full_name"]
            and run["head_sha"] in {pr["head"]["sha"], pr.get("merge_commit_sha")}
        ):
            return True
    return False


def plan(github, event, event_name, now=None):
    if event_name == "workflow_run":
        runs = [event["workflow_run"]]
    else:
        # Bound reconciliation to recent CI; old failures must not be resurrected.
        now = now or datetime.now(UTC)
        since = (now - timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
        query = urlencode({"status": "completed", "created": f">={since}"})
        runs = github.pages(f"actions/workflows/test.yml/runs?{query}", "workflow_runs")
    return [
        run["id"]
        for run in runs
        if run["event"] in {"push", "pull_request"}
        and run["status"] == "completed"
        and run["conclusion"] in {"failure", "timed_out"}
        and (
            run["run_attempt"] <= MAX_CI_ATTEMPTS
            if event_name == "workflow_run"
            else run["run_attempt"] < MAX_CI_ATTEMPTS
        )
        and current_run(github, run)
        and capacity_retry_state(github, run)
    ]


def retry(github, run_id):
    run = github.api(f"actions/runs/{run_id}")
    if not current_run(github, run):
        return "CI is obsolete or outside the PR/master retry scope."
    state = capacity_retry_state(github, run)
    if state == "exhausted":
        raise RuntimeError(f"macOS runner retries exhausted after {MAX_CI_ATTEMPTS} CI attempts: {run['html_url']}")
    if state != "retry":
        return "No retry: CI is running, passed, cancelled, or has an actual setup/test failure."
    # Per-run workflow concurrency and a fresh read avoid duplicating manual reruns.
    current = github.api(f"actions/runs/{run_id}")
    if current["status"] != "completed" or current["run_attempt"] != run["run_attempt"]:
        return "Another retry has already started."
    if not current_run(github, current):
        return "CI became obsolete while inspecting its jobs."
    try:
        github.api(f"actions/runs/{run_id}/rerun-failed-jobs", "POST")
    except subprocess.CalledProcessError:
        current = github.api(f"actions/runs/{run_id}")
        if current["status"] == "completed" and current["run_attempt"] == run["run_attempt"]:
            raise
        return "Another retry has already started."
    return f"Requested CI attempt {run['run_attempt'] + 1}/{MAX_CI_ATTEMPTS}; successful jobs are retained."


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["plan", "retry"])
    parser.add_argument("--run-id", type=int, default=int(os.environ.get("CI_RUN_ID", "0")))
    args = parser.parse_args()
    github = GitHub()
    if args.command == "plan":
        event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
        ids = plan(github, event, os.environ["GITHUB_EVENT_NAME"])
        output("matrix", json.dumps({"include": [{"run_id": run_id} for run_id in ids]}))
        output("has_runs", "true" if ids else "false")
    else:
        message = retry(github, args.run_id)
        print(message)
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as stream:
            stream.write(message + "\n")


if __name__ == "__main__":
    main()
