"""Exercise event ordering, CI gating and failure notifications without GitHub writes."""

from types import SimpleNamespace

import pytest

from scripts import ci_retry, release, release_status


@pytest.fixture
def github(monkeypatch, tmp_path):
    release = {
        "id": 12,
        "tag_name": "v0.7.2",
        "draft": False,
        "body": "User notes\n\n## What's Changed\nCredits",
        "author": {"login": "maintainer"},
        "html_url": "https://example.test/release",
    }
    writes = []
    runs = []
    releases = [release]
    issues = []
    jobs = []
    annotations = [{"message": ci_retry.CAPACITY_ERROR}]

    def api(endpoint, method="GET", data=None):
        if method == "GET":
            assert endpoint.startswith("actions/runs/")
            return next(run for run in runs if endpoint == f"actions/runs/{run['id']}")
        writes.append((endpoint, method, data))
        if endpoint == "releases/12":
            release.update(data)

    def pages(endpoint, key=None):
        if endpoint == "releases":
            return iter(releases)
        if endpoint == "issues?state=all":
            return iter(issues)
        if endpoint.startswith("actions/runs/"):
            assert endpoint.endswith("/jobs?filter=latest") and key == "jobs"
            return iter(jobs)
        if endpoint.startswith("check-runs/"):
            return iter(annotations)
        assert endpoint.startswith("actions/workflows/test.yml/runs?")
        assert "head_sha=tagged-sha" in endpoint
        assert "branch=master" in endpoint and "event=push" in endpoint
        assert key == "workflow_runs"
        return iter(runs)

    outputs = tmp_path / "outputs"
    monkeypatch.setenv("GITHUB_OUTPUT", str(outputs))
    return SimpleNamespace(
        repo="owner/repo",
        release=lambda tag: release,
        commit=lambda tag: "tagged-sha",
        api=api,
        pages=pages,
        writes=writes,
        runs=runs,
        releases=releases,
        issues=issues,
        jobs=jobs,
        annotations=annotations,
        data=release,
        outputs=outputs,
    )


def ci_run(status="completed", conclusion="success", run_id=1, attempt=1):
    return {
        "id": run_id,
        "status": status,
        "conclusion": conclusion,
        "run_attempt": attempt,
        "html_url": "https://example.test/ci",
    }


def event(**changes):
    run = {
        "event": "push",
        "head_branch": "master",
        "head_repository": {"full_name": "owner/repo"},
        "head_sha": "tagged-sha",
    }
    run.update(changes)
    return {"workflow_run": run}


@pytest.mark.parametrize("status", ["queued", "in_progress", "waiting"])
def test_published_before_ci_waits_without_failure_issue(github, status):
    github.runs.append(ci_run(status, None))
    release_status.prepare(github, "v0.7.2", "workflow-url")
    assert "state=waiting" in github.outputs.read_text()
    assert "Awaiting CI" in github.data["body"]
    assert all(endpoint.startswith("releases/") for endpoint, _, _ in github.writes)


def test_ci_completion_finds_release_and_pins_tested_commit(github):
    assert release_status.plan(github, event(), "workflow_run", "") == ["v0.7.2"]
    github.runs.append(ci_run())
    release_status.prepare(github, "v0.7.2", "workflow-url")
    assert "state=ready" in github.outputs.read_text()
    assert "commit=tagged-sha" in github.outputs.read_text()


@pytest.mark.parametrize(
    "changes",
    [
        {"event": "pull_request"},
        {"head_branch": "feature"},
        {"head_repository": {"full_name": "fork/repo"}},
        {"head_sha": "other-sha"},
    ],
)
def test_unrelated_ci_cannot_publish(github, changes):
    assert release_status.plan(github, event(**changes), "workflow_run", "") == []


def test_draft_is_never_published(github):
    github.data["draft"] = True
    assert release_status.plan(github, event(), "workflow_run", "") == []
    with pytest.raises(ValueError, match="draft"):
        release_status.plan(github, {}, "workflow_dispatch", "v0.7.2")
    with pytest.raises(ValueError, match="draft"):
        release_status.prepare(github, "v0.7.2", "workflow-url")
    assert github.writes == []


@pytest.mark.parametrize("conclusion", ["failure", "cancelled", "timed_out", "skipped", None])
def test_failed_or_missing_ci_notifies_author_and_blocks(github, conclusion):
    if conclusion:
        github.runs.append(ci_run(conclusion=conclusion))
    with pytest.raises(RuntimeError, match="publishing blocked"):
        release_status.prepare(github, "v0.7.2", "workflow-url")
    assert "state=blocked" in github.outputs.read_text()
    issue = next(data for endpoint, _, data in github.writes if endpoint == "issues")
    assert "@maintainer" in issue["body"]
    assert "release-publishing-issue:12" in issue["body"]


def test_stale_success_event_cannot_bypass_newer_ci(github):
    github.runs.extend([ci_run(), ci_run("in_progress", None, run_id=2)])
    release_status.prepare(github, "v0.7.2", "workflow-url")
    assert "state=waiting" in github.outputs.read_text()


def test_newer_successful_ci_retries_after_failure(github):
    github.runs.extend([ci_run(conclusion="failure"), ci_run(run_id=2)])
    release_status.prepare(github, "v0.7.2", "workflow-url")
    assert "state=ready" in github.outputs.read_text()


def test_publish_failure_reopens_existing_issue_and_mentions_author(github):
    github.issues.append({"number": 7, "state": "closed", "body": "<!-- release-publishing-issue:12 -->"})
    release_status.finish(github, "v0.7.2", "failure", "workflow-url")
    assert ("issues/7", "PATCH", {"state": "open"}) in github.writes
    comment = next(data for endpoint, _, data in github.writes if endpoint.endswith("/comments"))
    assert "@maintainer" in comment["body"]
    assert not any(endpoint == "issues" for endpoint, _, _ in github.writes)


def test_success_closes_issue_preserves_notes_and_prevents_duplicate_publish(github):
    github.issues.append({"number": 7, "state": "open", "body": "<!-- release-publishing-issue:12 -->"})
    original = github.data["body"]
    release_status.set_status(github, github.data, "Awaiting CI", "ci-url")
    release_status.finish(github, "v0.7.2", "success", "workflow-url")
    assert github.data["body"].endswith(original)
    assert github.data["body"].count(release_status.START) == 1
    assert ("issues/7", "PATCH", {"state": "closed"}) in github.writes
    assert release_status.plan(github, event(), "workflow_run", "") == []
    release_status.prepare(github, "v0.7.2", "workflow-url")
    assert "state=published" in github.outputs.read_text()


@pytest.mark.parametrize("result", ["failure", "success"])
def test_failure_notification_still_attempted_if_release_status_update_fails(github, result):
    original_api = github.api

    def api(endpoint, method="GET", data=None):
        if endpoint.startswith("releases/"):
            raise RuntimeError("Cannot edit release")
        return original_api(endpoint, method, data)

    github.api = api
    with pytest.raises(RuntimeError, match="Cannot edit release"):
        release_status.finish(github, "v0.7.2", result, "workflow-url")
    assert any(endpoint == "issues" for endpoint, _, _ in github.writes)


def test_api_pagination_includes_later_pages(monkeypatch):
    monkeypatch.setenv("GITHUB_REPOSITORY", "owner/repo")
    client = release_status.GitHub()
    monkeypatch.setattr(client, "api", lambda endpoint: [1] * 100 if endpoint.endswith("&page=1") else [2])
    assert list(client.pages("releases")) == [1] * 100 + [2]


def capacity_job(job_id=10, **changes):
    job = {
        "id": job_id,
        "status": "completed",
        "conclusion": "cancelled",
        "steps": [],
        "labels": ["macos-latest"],
        "check_run_url": f"https://api.github.com/repos/owner/repo/check-runs/{job_id}",
    }
    job.update(changes)
    return job


def test_release_waits_for_capacity_retry_without_requesting_it(github):
    github.runs.append(ci_run(conclusion="failure"))
    github.jobs.append(capacity_job())
    release_status.prepare(github, "v0.7.2", "workflow-url")
    assert "state=waiting" in github.outputs.read_text()
    assert "Awaiting macOS runner — attempt 2/9" in github.data["body"]
    assert not any("rerun" in endpoint or endpoint == "issues" for endpoint, _, _ in github.writes)


def test_release_reports_exhausted_capacity_retries(github):
    github.runs.append(ci_run(conclusion="failure", attempt=9))
    github.jobs.append(capacity_job())
    with pytest.raises(RuntimeError, match="retries exhausted"):
        release_status.prepare(github, "v0.7.2", "workflow-url")
    assert any(endpoint == "issues" for endpoint, _, _ in github.writes)


def test_schedule_only_finds_waiting_releases(github):
    assert release_status.plan(github, {}, "schedule", "") == []
    release_status.set_status(github, github.data, "Awaiting macOS runner — attempt 3/9", "ci-url")
    assert release_status.plan(github, {}, "schedule", "") == ["v0.7.2"]
    github.data["draft"] = True
    assert release_status.plan(github, {}, "schedule", "") == []


@pytest.mark.parametrize("tree, conclusion", [("same", "success"), ("different", "success"), ("same", "failure")])
def test_manual_recovery_requires_identical_tree_and_passing_master_push(github, tree, conclusion):
    tested = "a" * 40
    original_api, original_pages = github.api, github.pages
    run = ci_run(conclusion=conclusion)

    def api(endpoint, *args):
        if endpoint == "git/commits/tagged-sha":
            return {"tree": {"sha": "same"}}
        if endpoint == f"git/commits/{tested}":
            return {"tree": {"sha": tree}}
        if endpoint == "actions/runs/1":
            return run
        return original_api(endpoint, *args)

    def pages(endpoint, key=None):
        if f"head_sha={tested}" in endpoint:
            assert "branch=master" in endpoint and "event=push" in endpoint
            return iter([run])
        return original_pages(endpoint, key)

    github.api, github.pages = api, pages
    if tree == "same" and conclusion == "success":
        release_status.prepare(github, "v0.7.2", "workflow-url", tested)
        assert github.outputs.read_text().splitlines() == ["commit=tagged-sha", "state=ready"]
    else:
        with pytest.raises(RuntimeError, match="blocked"):
            release_status.prepare(github, "v0.7.2", "workflow-url", tested)


def test_manual_recovery_cannot_override_failed_tag_ci(github):
    github.runs.append(ci_run(conclusion="failure"))
    with pytest.raises(RuntimeError, match="CI failure"):
        release_status.prepare(github, "v0.7.2", "workflow-url", "a" * 40)


def test_draft_rejects_unmerged_head(monkeypatch, tmp_path):
    notes = tmp_path / "notes.md"
    notes.write_text("Release notes")

    def run(*args, **kwargs):
        if args[:2] == ("git", "rev-parse"):
            return "feature"
        if args[0] == "gh":
            assert args[1] == "api" and args[2].endswith("/branches/master")
            return "merged"

    monkeypatch.setattr(release, "run", run)
    with pytest.raises(ValueError, match="master"):
        release.draft("v0.7.3", notes)
