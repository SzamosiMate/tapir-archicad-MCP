from datetime import UTC, datetime, timedelta

import pytest

from tapir_archicad_mcp.jobs import Job, JobHandle, JobSettings, JobStatus
from tapir_archicad_mcp.tasks import _task


def job_started(seconds_ago):
    submitted = datetime.now(UTC) - timedelta(seconds=seconds_ago)
    return Job(JobHandle("job:1"), "elements_get_details", 19723, "{}", submitted_at=submitted.isoformat())


def test_read_in_parts_shows_its_progress_and_is_polled_less_often_after_a_minute():
    job = job_started(seconds_ago=20)
    created = _task(job, JobSettings(), job.status)
    assert created["pollIntervalMs"] == 2000 and created["lastUpdatedAt"] == created["createdAt"]
    job = job_started(seconds_ago=61)
    job.report(5000, 20000)
    task = _task(job, JobSettings(), job.status)
    assert task["statusMessage"] == "elements_get_details: 5000 of 20000 items done"
    assert task["pollIntervalMs"] == 10_000 and task["lastUpdatedAt"] > task["createdAt"]


@pytest.mark.parametrize("ttl,expected", [(3600, 3_630_000), (0, None)])
def test_lifetime_of_a_task_includes_the_time_it_ran(ttl, expected):
    job = job_started(seconds_ago=30)
    job.completed_at = (datetime.fromisoformat(job.submitted_at) + timedelta(seconds=30)).isoformat()
    assert _task(job, JobSettings(job_ttl_seconds=ttl), JobStatus.COMPLETED)["ttlMs"] == expected
