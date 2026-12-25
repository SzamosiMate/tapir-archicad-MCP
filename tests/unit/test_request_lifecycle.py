from __future__ import annotations

import logging

import pytest

from tapir_archicad_mcp.request_lifecycle import DispatchLifecycle


def test_start_and_end_are_logged_with_the_job_handle(caplog):
    with caplog.at_level(logging.INFO), DispatchLifecycle("elements_create_walls", 19723, "job:1"):
        pass

    start, end = [r.message for r in caplog.records]
    assert start == "[job:1] Request start: 'elements_create_walls' on port 19723"
    assert end == "[job:1] Request end: 'elements_create_walls' on port 19723 - ok"


def test_end_reports_the_exception_type_and_does_not_swallow_it(caplog):
    with caplog.at_level(logging.INFO), pytest.raises(ValueError):
        with DispatchLifecycle("elements_delete_elements", 19723):
            raise ValueError("boom")

    assert "failed with ValueError" in caplog.records[-1].message
