"""Coordinate release publishing through GitHub events; no persistent local state."""

import argparse
import json
import os
import re
from pathlib import Path
from urllib.parse import urlencode

from scripts.ci_retry import MAX_CI_ATTEMPTS, capacity_retry_state
from scripts.github_actions import GitHub, output

START = "<!-- release-publishing-status -->"
END = "<!-- /release-publishing-status -->"
COMPLETE = "Packages and downloads published"


def status_block(body):
    match = re.search(re.escape(START) + r".*?" + re.escape(END), body or "", flags=re.DOTALL)
    return match.group() if match else ""


def set_status(github, release, message, url):
    # Read again under the per-tag job lock to preserve edits made while CI waited.
    current = github.release(release["tag_name"])
    body = current.get("body") or ""
    block = f"{START}\n> **Publishing status: {message}.** [View workflow]({url})\n{END}"
    previous = status_block(body)
    body = body.replace(previous, block, 1) if previous else block + "\n\n" + body
    github.api(f"releases/{release['id']}", "PATCH", {"body": body})
    print(message)


def tracking_issue(github, release, message, url, resolved=False):
    marker = f"<!-- release-publishing-issue:{release['id']} -->"
    issue = next(
        (i for i in github.pages("issues?state=all") if "pull_request" not in i and marker in (i.get("body") or "")),
        None,
    )
    if resolved:
        if issue and issue["state"] == "open":
            github.api(
                f"issues/{issue['number']}/comments",
                "POST",
                {
                    "body": f"{COMPLETE}: {release['html_url']}\n\n[Publishing workflow]({url})",
                },
            )
            github.api(f"issues/{issue['number']}", "PATCH", {"state": "closed"})
        return

    # Notify the person who authored the draft, rather than the workflow_run bot.
    author = release["author"]["login"]
    body = (
        f"@{author} {message}.\n\nRelease: {release['html_url']}\n"
        f"Workflow: {url}\n\nFix or rerun CI for the exact tagged commit; a successful CI run "
        "automatically resumes publishing. For a build/upload failure, rerun **Publish release** "
        f"with the same tag.\n\n{marker}"
    )
    if issue:
        if issue["state"] == "closed":
            github.api(f"issues/{issue['number']}", "PATCH", {"state": "open"})
        # A fresh comment produces a mention notification on subsequent failures too.
        github.api(f"issues/{issue['number']}/comments", "POST", {"body": body})
    else:
        github.api("issues", "POST", {"title": f"Release {release['tag_name']} publishing failed", "body": body})


def plan(github, event, event_name, tag):
    if event_name == "schedule":
        # Reconcile only releases already waiting. This also covers delayed or
        # suppressed completion events after an API-triggered CI rerun.
        return [
            release["tag_name"]
            for release in github.pages("releases")
            if not release["draft"]
            and any(
                message in status_block(release.get("body")) for message in ("Awaiting CI", "Awaiting macOS runner")
            )
        ]
    if event_name != "workflow_run":
        release = github.release(tag)
        if release["draft"]:
            raise ValueError("A draft release cannot be published.")
        return [tag]
    run = event["workflow_run"]
    if run["event"] != "push" or run["head_branch"] != "master" or run["head_repository"]["full_name"] != github.repo:
        return []
    return [
        release["tag_name"]
        for release in github.pages("releases")
        if not release["draft"]
        and COMPLETE not in status_block(release.get("body"))
        and github.commit(release["tag_name"]) == run["head_sha"]
    ]


def latest_push(github, sha):
    query = urlencode({"head_sha": sha, "branch": "master", "event": "push"})
    runs = github.pages(f"actions/workflows/test.yml/runs?{query}", "workflow_runs")
    run = max(runs, key=lambda item: item["id"], default=None)
    if run:
        return github.api(f"actions/runs/{run['id']}")


def prepare(github, tag, workflow_url, tested_commit=""):
    release = github.release(tag)
    if release["draft"]:
        raise ValueError("A draft release cannot be published.")
    if COMPLETE in status_block(release.get("body")):
        tracking_issue(github, release, COMPLETE, workflow_url, resolved=True)
        output("state", "published")
        return
    sha = github.commit(tag)
    # Read the latest run now, including reruns; never trust a stale completion event.
    run = latest_push(github, sha)
    # Manual recovery after a squash merge. Never override an existing exact run.
    if not run and tested_commit:
        if not re.fullmatch(r"[0-9a-f]{40}", tested_commit):
            raise ValueError("Supply the full master commit SHA.")
        tree = github.api(f"git/commits/{sha}")["tree"]["sha"]
        if tree and tree == github.api(f"git/commits/{tested_commit}")["tree"]["sha"]:
            print(f"Tagged commit {sha} matches tree {tree} of {tested_commit}")
            run = latest_push(github, tested_commit)
        else:
            print("The supplied commit has a different tree.")
    if run and run["status"] != "completed":
        # Keep the attempt notice while an automatic retry is queued/running.
        if "Awaiting macOS runner" not in status_block(release.get("body")):
            set_status(github, release, "Awaiting CI", run["html_url"])
        output("state", "waiting")
    elif run and run["conclusion"] == "success":
        set_status(github, release, "Publishing", workflow_url)
        output("commit", sha)
        output("state", "ready")
    else:
        retry = capacity_retry_state(github, run) if run else ""
        if retry == "retry":
            set_status(
                github,
                release,
                f"Awaiting macOS runner — attempt {run['run_attempt'] + 1}/{MAX_CI_ATTEMPTS}",
                run["html_url"],
            )
            output("state", "waiting")
            return
        message = (
            f"CI {run['conclusion']} — publishing blocked"
            if run
            else "No CI run for the tagged commit — publishing blocked"
        )
        if retry == "exhausted":
            message = f"macOS runner retries exhausted after {MAX_CI_ATTEMPTS} CI attempts — publishing blocked"
        url = run["html_url"] if run else workflow_url
        set_status(github, release, message, url)
        tracking_issue(github, release, message, url)
        output("state", "blocked")
        raise RuntimeError(message)


def finish(github, tag, result, workflow_url):
    release = github.release(tag)
    if release["draft"]:
        raise ValueError("A draft release cannot be published.")
    success = result == "success"
    message = COMPLETE if success else f"Publishing failed ({result})"
    try:
        set_status(github, release, message, workflow_url)
    except Exception:
        # A failed status update must not close an issue or hide a publishing failure.
        notification = "Packages uploaded but updating the release status failed" if success else message
        tracking_issue(github, release, notification, workflow_url)
        raise
    tracking_issue(github, release, message, workflow_url, resolved=success)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["plan", "prepare", "finish"])
    parser.add_argument("--tag", default=os.environ.get("RELEASE_TAG", ""))
    parser.add_argument("--result", default="failure")
    args = parser.parse_args()
    github = GitHub()
    url = f"{os.environ['GITHUB_SERVER_URL']}/{github.repo}/actions/runs/{os.environ['GITHUB_RUN_ID']}"
    if args.command == "plan":
        event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
        tags = plan(github, event, os.environ["GITHUB_EVENT_NAME"], args.tag)
        output("matrix", json.dumps({"include": [{"tag": tag} for tag in tags]}))
        output("has_releases", "true" if tags else "false")
    elif args.command == "prepare":
        prepare(github, args.tag, url, os.environ.get("TESTED_COMMIT", ""))
    else:
        finish(github, args.tag, args.result, url)


if __name__ == "__main__":
    main()
