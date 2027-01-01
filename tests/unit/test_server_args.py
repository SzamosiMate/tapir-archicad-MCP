import sys
from unittest.mock import MagicMock

import pytest

from tapir_archicad_mcp.app import mcp


@pytest.fixture(autouse=True)
def mock_server_run(monkeypatch):
    """
    Mocks mcp.run to prevent the server from actually running
    and blocking during CLI configuration tests.
    """
    mock_run = MagicMock()
    monkeypatch.setattr(mcp, "run", mock_run)
    return mock_run


def _clear_http_env(monkeypatch):
    """Removes every TAPIR_MCP_* override so defaults apply."""
    for name in (
        "TAPIR_MCP_HOST",
        "TAPIR_MCP_PORT",
        "TAPIR_MCP_STREAMABLE_HTTP_PATH",
        "TAPIR_MCP_MOUNT_PATH",
        "TAPIR_MCP_TOKEN",
        "TAPIR_MCP_ASYNC_THRESHOLD_SECONDS",
        "TAPIR_MCP_TASK_THRESHOLD_SECONDS",
        "TAPIR_MCP_JOB_TTL_SECONDS",
        "TAPIR_MCP_MAX_COMPLETED_JOBS",
        "TAPIR_MCP_RESULT_AUTO_MAX_BYTES",
        "TAPIR_MCP_RESULT_INLINE_MAX_BYTES",
        "TAPIR_MCP_RESULT_STORE_MAX_BYTES",
        "TAPIR_MCP_QUERY_MAX_SECONDS",
        "TAPIR_MCP_READ_PART_ITEMS",
    ):
        monkeypatch.delenv(name, raising=False)


def test_server_defaults_configuration(monkeypatch, mock_server_run):
    """
    Running main() without arguments or environment variables resolves to the
    stdio transport, which takes no host/port options.
    """
    _clear_http_env(monkeypatch)

    # Mock CLI arguments to be empty (just script name)
    monkeypatch.setattr(sys, "argv", ["server.py"])

    # Run main entrypoint
    from tapir_archicad_mcp.server import main

    main()

    mock_server_run.assert_called_once_with(transport="stdio")


def test_http_transport_defaults_configuration(monkeypatch, mock_server_run):
    """
    Without overrides, an HTTP transport binds the documented defaults and
    serves streamable-http on /mcp.
    """
    _clear_http_env(monkeypatch)
    monkeypatch.setattr(sys, "argv", ["server.py", "--transport", "streamable-http"])

    from tapir_archicad_mcp.server import main

    main()

    mock_server_run.assert_called_once_with(
        transport="streamable-http", host="127.0.0.1", port=8000, streamable_http_path="/mcp"
    )


def test_server_env_fallback_configuration(monkeypatch, mock_server_run):
    """
    Tests that environment variables are correctly picked up and forwarded to
    the transport when no CLI overrides are provided.
    """
    monkeypatch.setenv("TAPIR_MCP_HOST", "10.0.0.5")
    monkeypatch.setenv("TAPIR_MCP_PORT", "9999")
    monkeypatch.setenv("TAPIR_MCP_STREAMABLE_HTTP_PATH", "/env-http-path")
    monkeypatch.setenv("TAPIR_MCP_MOUNT_PATH", "/env-sse-path")

    monkeypatch.setattr(sys, "argv", ["server.py", "--transport", "streamable-http"])

    from tapir_archicad_mcp.server import main

    main()

    mock_server_run.assert_called_once_with(
        transport="streamable-http", host="10.0.0.5", port=9999, streamable_http_path="/env-http-path"
    )


@pytest.mark.parametrize("env_port", ["9999", "invalid"])
def test_server_cli_override_configuration(monkeypatch, mock_server_run, env_port):
    """
    Tests that passing CLI flags overrides any existing environment variables
    and resolves correctly on the transport call.
    """
    # Set environment variables that should be overridden
    monkeypatch.setenv("TAPIR_MCP_HOST", "10.0.0.5")
    monkeypatch.setenv("TAPIR_MCP_PORT", env_port)

    # Pass different values via command line flags
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "server.py",
            "--transport",
            "sse",
            "--host",
            "192.168.1.100",
            "--port",
            "7070",
            "--mount-path",
            "/cli-sse-path",
        ],
    )

    from tapir_archicad_mcp.server import main

    main()

    # Assert CLI overrides took precedence over ENVs
    mock_server_run.assert_called_once_with(
        transport="sse",
        host="192.168.1.100",
        port=7070,
        sse_path="/cli-sse-path/sse",
        message_path="/cli-sse-path/messages/",
    )


def test_invalid_port_environment_is_rejected(monkeypatch, capsys):
    from tapir_archicad_mcp.server import parse_args

    _clear_http_env(monkeypatch)
    monkeypatch.setenv("TAPIR_MCP_PORT", "invalid")
    monkeypatch.setattr(sys, "argv", ["server.py"])
    with pytest.raises(SystemExit) as error:
        parse_args()
    assert error.value.code == 2
    assert "argument --port" in capsys.readouterr().err


def test_help_is_available_with_invalid_port_environment(monkeypatch, capsys):
    from tapir_archicad_mcp.server import parse_args

    _clear_http_env(monkeypatch)
    monkeypatch.setenv("TAPIR_MCP_PORT", "invalid")
    monkeypatch.setattr(sys, "argv", ["server.py", "--help"])
    with pytest.raises(SystemExit) as error:
        parse_args()
    assert error.value.code == 0
    assert "usage:" in capsys.readouterr().out


@pytest.mark.parametrize(
    ("mount_path", "expected"),
    [
        (None, {}),
        ("/", {}),
        ("archicad", {"sse_path": "/archicad/sse", "message_path": "/archicad/messages/"}),
        ("/archicad/", {"sse_path": "/archicad/sse", "message_path": "/archicad/messages/"}),
    ],
)
def test_sse_paths_from_legacy_mount_path(mount_path, expected):
    from tapir_archicad_mcp.server import sse_paths_from_mount_path

    assert sse_paths_from_mount_path(mount_path) == expected


def test_job_configuration_defaults_and_environment_cli_precedence(monkeypatch):
    from tapir_archicad_mcp.server import parse_args

    _clear_http_env(monkeypatch)
    monkeypatch.setattr(sys, "argv", ["server.py"])
    args = parse_args()
    assert (args.async_threshold_seconds, args.job_ttl_seconds, args.max_completed_jobs) == (45, 86400, 128)
    assert args.task_threshold_seconds == 10
    monkeypatch.setenv("TAPIR_MCP_ASYNC_THRESHOLD_SECONDS", "12.5")
    monkeypatch.setenv("TAPIR_MCP_JOB_TTL_SECONDS", "3600")
    monkeypatch.setenv("TAPIR_MCP_MAX_COMPLETED_JOBS", "20")
    args = parse_args()
    assert (args.async_threshold_seconds, args.job_ttl_seconds, args.max_completed_jobs) == (12.5, 3600, 20)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "server.py",
            "--async-threshold-seconds",
            "5",
            "--job-ttl-seconds",
            "0",
            "--max-completed-jobs",
            "2",
        ],
    )
    args = parse_args()
    assert (args.async_threshold_seconds, args.job_ttl_seconds, args.max_completed_jobs) == (5, 0, 2)


@pytest.mark.parametrize(
    "flag,value",
    [
        ("--async-threshold-seconds", "0"),
        ("--async-threshold-seconds", "nan"),
        ("--async-threshold-seconds", "invalid"),
        ("--task-threshold-seconds", "0"),
        ("--job-ttl-seconds", "-1"),
        ("--max-completed-jobs", "0"),
        ("--max-completed-jobs", "1.5"),
        ("--result-store-max-bytes", "1000000"),
        ("--result-store-max-bytes", "4GB"),
        ("--query-max-seconds", "0"),
        ("--read-part-items", "0"),
    ],
)
def test_invalid_job_configuration_fails_at_startup(monkeypatch, flag, value):
    from tapir_archicad_mcp.server import parse_args

    _clear_http_env(monkeypatch)
    monkeypatch.setattr(sys, "argv", ["server.py", flag, value])
    with pytest.raises(SystemExit) as error:
        parse_args()
    assert error.value.code == 2


def test_invalid_environment_can_be_overridden_and_settings_reach_lifespan(monkeypatch, mock_server_run):
    import tapir_archicad_mcp.app as app_module
    from tapir_archicad_mcp.server import main

    _clear_http_env(monkeypatch)
    monkeypatch.setenv("TAPIR_MCP_JOB_TTL_SECONDS", "invalid")
    monkeypatch.setenv("TAPIR_MCP_TASK_THRESHOLD_SECONDS", "4")
    monkeypatch.setattr(sys, "argv", ["server.py", "--job-ttl-seconds", "0", "--async-threshold-seconds", "3"])
    main()
    assert app_module.job_settings.job_ttl_seconds == 0
    assert app_module.job_settings.async_threshold_seconds == 3
    assert app_module.job_settings.task_threshold_seconds == 4


def test_store_and_query_limits_reach_the_job_settings(monkeypatch, mock_server_run):
    import tapir_archicad_mcp.app as app_module
    from tapir_archicad_mcp.server import main

    _clear_http_env(monkeypatch)
    monkeypatch.setattr(sys, "argv", ["server.py"])
    main()
    assert (app_module.job_settings.max_result_bytes, app_module.job_settings.max_query_seconds) == (4 * 1024**3, 60)
    monkeypatch.setenv("TAPIR_MCP_RESULT_STORE_MAX_BYTES", "100000000")
    monkeypatch.setattr(sys, "argv", ["server.py", "--query-max-seconds", "300", "--read-part-items", "2000"])
    main()
    assert app_module.job_settings.read_part_items == 2000
    assert (app_module.job_settings.max_result_bytes, app_module.job_settings.max_query_seconds) == (100_000_000, 300)


@pytest.mark.parametrize("transport,allowed", [("stdio", True), ("sse", False), ("streamable-http", False)])
def test_files_are_only_allowed_for_a_local_client(monkeypatch, mock_server_run, transport, allowed):
    import tapir_archicad_mcp.app as app_module
    from tapir_archicad_mcp.server import main

    _clear_http_env(monkeypatch)
    monkeypatch.setattr(sys, "argv", ["server.py", "--transport", transport])
    main()
    assert app_module.job_settings.allow_files is allowed


def test_invalid_environment_is_rejected(monkeypatch):
    from tapir_archicad_mcp.server import parse_args

    _clear_http_env(monkeypatch)
    monkeypatch.setenv("TAPIR_MCP_JOB_TTL_SECONDS", "nan")
    monkeypatch.setattr(sys, "argv", ["server.py"])
    with pytest.raises(SystemExit):
        parse_args()


def test_result_budget_cli_overrides_environment_and_validates_order(monkeypatch):
    from tapir_archicad_mcp.server import parse_args

    _clear_http_env(monkeypatch)
    monkeypatch.setattr(sys, "argv", ["server.py"])
    args = parse_args()
    assert (args.result_auto_max_bytes, args.result_inline_max_bytes) == (32768, 131072)
    monkeypatch.setenv("TAPIR_MCP_RESULT_INLINE_MAX_BYTES", "3000")
    monkeypatch.setenv("TAPIR_MCP_RESULT_AUTO_MAX_BYTES", "10000")
    with pytest.raises(SystemExit):
        parse_args()
    monkeypatch.setattr(sys, "argv", ["server.py", "--result-auto-max-bytes", "3000"])
    args = parse_args()
    assert (args.result_auto_max_bytes, args.result_inline_max_bytes) == (3000, 3000)
