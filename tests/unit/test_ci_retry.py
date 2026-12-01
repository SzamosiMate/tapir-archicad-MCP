"""Capacity retries operate on GitHub metadata without executing PR code."""

from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

from scripts import ci_retry


def make_run(**changes):
    run = {
        "id": 1,
        "workflow_id": 5,
        "repository": {"full_name": "owner/repo"},
        "head_repository": {"full_name": "owner/repo"},
        "head_branch": "master",
        "head_sha": "sha",
        "event": "push",
        "status": "completed",
        "conclusion": "failure",
        "run_attempt": 1,
        "html_url": "https://example.test/ci",
        "pull_requests": [],
    }
    run.update(changes)
    return run


def make_job(**changes):
    job = {
        "status": "completed",
        "conclusion": "cancelled",
        "steps": [],
        "labels": ["macos-latest"],
        "check_run_url": "https://api.github.com/repos/owner/repo/check-runs/10",
    }
    job.update(changes)
    return job


@pytest.fixture
def github():
    run = make_run()
    jobs = [make_job(), {"conclusion": "success"}]
    annotations = [{"message": ci_retry.CAPACITY_ERROR}]
    writes = []
    queries = []
    pr = {
        "number": 2,
        "state": "open",
        "base": {"ref": "master"},
        "head": {"sha": "sha", "repo": {"full_name": "owner/repo"}},
        "merge_commit_sha": "merge-sha",
    }

    def api(endpoint, method="GET", data=None):
        if method != "GET":
            writes.append((endpoint, method, data))
            # GitHub changes the same run to queued; successful jobs stay intact.
            run.update(status="queued", conclusion=None, run_attempt=run["run_attempt"] + 1)
            return None
        if endpoint == "actions/workflows/test.yml":
            return {"id": 5}
        if endpoint == "actions/runs/1":
            return dict(run)
        if endpoint == "pulls/2":
            return pr
        raise AssertionError(endpoint)

    def pages(endpoint, key=None):
        queries.append(endpoint)
        if endpoint == "actions/runs/1/jobs?filter=latest":
            assert key == "jobs"
            return iter(jobs)
        if endpoint == "check-runs/10/annotations":
            return iter(annotations)
        if endpoint.startswith("actions/workflows/test.yml/runs?"):
            assert "status=completed" in endpoint and "created=" in endpoint
            return iter([dict(run)])
        if endpoint == "pulls?state=open":
            return iter([pr])
        raise AssertionError(endpoint)

    return SimpleNamespace(
        repo="owner/repo",
        run=run,
        jobs=jobs,
        annotations=annotations,
        writes=writes,
        queries=queries,
        pr=pr,
        api=api,
        pages=pages,
    )


@pytest.mark.parametrize("event_name", ["push", "pull_request"])
def test_retry_covers_master_and_current_pr_without_release(github, event_name):
    github.run.update(event=event_name)
    assert ci_retry.plan(github, {"workflow_run": github.run}, "workflow_run") == [1]
    assert "attempt 2/9" in ci_retry.retry(github, 1)
    assert github.writes == [("actions/runs/1/rerun-failed-jobs", "POST", None)]


def test_current_fork_pr_can_retry_without_loading_fork_code(github):
    github.run.update(event="pull_request", head_repository={"full_name": "contributor/fork"})
    github.pr["head"]["repo"]["full_name"] = "contributor/fork"
    assert "attempt 2/9" in ci_retry.retry(github, 1)


def test_pr_merge_sha_and_explicit_pr_number_are_supported(github):
    github.run.update(event="pull_request", head_sha="merge-sha", pull_requests=[{"number": 2}])
    assert "attempt 2/9" in ci_retry.retry(github, 1)


@pytest.mark.parametrize("change", ["closed", "updated", "other_base", "deleted_fork"])
def test_obsolete_or_unrelated_pr_is_not_retried(github, change):
    github.run.update(event="pull_request")
    if change == "closed":
        github.pr["state"] = "closed"
    elif change == "updated":
        github.pr["head"]["sha"] = "new-sha"
    elif change == "other_base":
        github.pr["base"]["ref"] = "other"
    else:
        github.pr["head"]["repo"] = None
    assert ci_retry.plan(github, {"workflow_run": github.run}, "workflow_run") == []
    ci_retry.retry(github, 1)
    assert github.writes == []


@pytest.mark.parametrize(
    "changes",
    [
        {"workflow_id": 6},
        {"repository": {"full_name": "other/repo"}},
        {"head_branch": "feature"},
        {"event": "workflow_dispatch"},
    ],
)
def test_only_expected_repository_ci_and_events_are_retried(github, changes):
    github.run.update(changes)
    ci_retry.retry(github, 1)
    assert github.writes == []


@pytest.mark.parametrize("attempt", range(1, 9))
def test_initial_attempt_plus_eight_retries(github, attempt):
    github.run["run_attempt"] = attempt
    assert f"attempt {attempt + 1}/9" in ci_retry.retry(github, 1)


def test_exhausted_run_is_reported_once_by_completion_event(github):
    github.run["run_attempt"] = 9
    assert ci_retry.plan(github, {"workflow_run": github.run}, "workflow_run") == [1]
    with pytest.raises(RuntimeError, match="retries exhausted"):
        ci_retry.retry(github, 1)
    assert github.writes == []
    assert ci_retry.plan(github, {}, "schedule") == []


@pytest.mark.parametrize(
    "changes,annotations",
    [
        ({"steps": [{"name": "Set up job", "conclusion": "failure"}]}, None),
        ({"labels": ["windows-latest"]}, None),
        ({"check_run_url": ""}, None),
        ({}, []),
        ({}, [{"message": "The workflow was cancelled by a user"}]),
        ({}, [{"message": "macOS runners may experience longer queue times"}]),
    ],
)
def test_only_confirmed_macos_allocation_errors_are_retried(github, changes, annotations):
    github.jobs[0].update(changes)
    if annotations is not None:
        github.annotations[:] = annotations
    assert "No retry" in ci_retry.retry(github, 1)
    assert github.writes == []


def test_actual_failure_alongside_capacity_failure_stops_retry(github):
    github.jobs.append(make_job(conclusion="failure", steps=[{"name": "Run tests"}]))
    assert "No retry" in ci_retry.retry(github, 1)
    assert github.writes == []
    assert ci_retry.plan(github, {"workflow_run": github.run}, "workflow_run") == []
    assert ci_retry.plan(github, {}, "schedule") == []


@pytest.mark.parametrize(
    "status,conclusion",
    [
        ("completed", "success"),
        ("completed", "cancelled"),
        ("queued", None),
        ("in_progress", None),
    ],
)
def test_passed_cancelled_and_active_runs_are_left_alone(github, status, conclusion):
    github.run.update(status=status, conclusion=conclusion)
    ci_retry.retry(github, 1)
    assert github.writes == []


def test_duplicate_event_does_not_repeat_an_accepted_retry(github):
    ci_retry.retry(github, 1)
    ci_retry.retry(github, 1)
    assert len(github.writes) == 1


def test_scheduled_reconciliation_uses_a_bounded_time_window(github):
    now = datetime(2026, 12, 1, 13, tzinfo=UTC)
    assert ci_retry.plan(github, {}, "schedule", now=now) == [1]
    assert "2026-11-30T13%3A00%3A00Z" in github.queries[0]


def test_concurrent_manual_retry_is_not_repeated(github):
    original = github.api
    reads = 0

    def api(endpoint, method="GET", data=None):
        nonlocal reads
        if endpoint == "actions/runs/1" and method == "GET":
            reads += 1
            if reads == 2:
                github.run.update(status="queued", conclusion=None, run_attempt=2)
        return original(endpoint, method, data)

    github.api = api
    assert "already started" in ci_retry.retry(github, 1)
    assert github.writes == []


def test_pr_updated_during_job_inspection_is_not_retried(github):
    github.run["event"] = "pull_request"
    original = github.pages

    def pages(endpoint, key=None):
        if endpoint.startswith("check-runs/"):
            github.pr["head"]["sha"] = "new-sha"
        return original(endpoint, key)

    github.pages = pages
    assert "became obsolete" in ci_retry.retry(github, 1)
    assert github.writes == []


@pytest.mark.parametrize("concurrent_retry", [True, False])
def test_request_error_only_tolerated_when_another_retry_started(github, concurrent_retry):
    original = github.api

    def api(endpoint, method="GET", data=None):
        if endpoint.endswith("/rerun-failed-jobs"):
            if concurrent_retry:
                github.run.update(status="queued", conclusion=None, run_attempt=2)
            raise ci_retry.subprocess.CalledProcessError(1, ["gh", "api"])
        return original(endpoint, method, data)

    github.api = api
    if concurrent_retry:
        assert "already started" in ci_retry.retry(github, 1)
    else:
        with pytest.raises(ci_retry.subprocess.CalledProcessError):
            ci_retry.retry(github, 1)
