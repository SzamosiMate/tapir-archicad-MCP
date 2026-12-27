import argparse
import logging
import math
import os
import sys
from typing import Any

import tapir_archicad_mcp.model_configuration  # noqa: F401
from tapir_archicad_mcp.app import mcp
from tapir_archicad_mcp.jobs import JobSettings
from tapir_archicad_mcp.logging_config import setup_logging
from tapir_archicad_mcp.middleware import BearerTokenMiddleware
from tapir_archicad_mcp.results.budget import ResultBudget

setup_logging()

MIN_STORE_BYTES = 64 * 1024**2


def _finite_float(value: str, *, allow_zero: bool) -> float:
    number = float(value)
    if not math.isfinite(number) or number < 0 or (number == 0 and not allow_zero):
        requirement = "nonnegative" if allow_zero else "positive"
        raise argparse.ArgumentTypeError(f"Expected a finite {requirement} number.")
    return number


def _positive_float(value: str) -> float:
    return _finite_float(value, allow_zero=False)


def _nonnegative_float(value: str) -> float:
    return _finite_float(value, allow_zero=True)


def _positive_int(value: str) -> int:
    number = int(value)
    if number <= 0:
        raise argparse.ArgumentTypeError("Expected a positive integer.")
    return number


def _store_bytes(value: str) -> int:
    number = _positive_int(value)
    if number < MIN_STORE_BYTES:
        # The answer to a command that has already run would be lost.
        raise argparse.ArgumentTypeError(f"Expected at least {MIN_STORE_BYTES} bytes.")
    return number


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the Archicad Tapir MCP server.")
    parser.add_argument(
        "--transport",
        choices=("stdio", "sse", "streamable-http"),
        default="stdio",
        help="MCP transport to use. Defaults to stdio.",
    )
    parser.add_argument(
        "--host",
        default=os.getenv("TAPIR_MCP_HOST", "127.0.0.1"),
        help="Host to bind for HTTP-based transports.",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=int(os.getenv("TAPIR_MCP_PORT", "8000")),
        help="Port to bind for HTTP-based transports.",
    )
    parser.add_argument(
        "--streamable-http-path",
        default=os.getenv("TAPIR_MCP_STREAMABLE_HTTP_PATH", "/mcp"),
        help="HTTP path for the streamable-http transport.",
    )
    parser.add_argument(
        "--mount-path",
        default=os.getenv("TAPIR_MCP_MOUNT_PATH", None),
        help="Optional mount path for SSE transport.",
    )
    parser.add_argument(
        "--token",
        default=os.getenv("TAPIR_MCP_TOKEN", None),
        help="Bearer token required for HTTP-based transports. Ignored for stdio.",
    )
    parser.add_argument(
        "--async-threshold-seconds",
        type=_positive_float,
        default=os.getenv("TAPIR_MCP_ASYNC_THRESHOLD_SECONDS", "45"),
        help="Maximum execution/poll wait before returning a running JobHandle (default: 45 seconds).",
    )
    parser.add_argument(
        "--task-threshold-seconds",
        type=_positive_float,
        default=os.getenv("TAPIR_MCP_TASK_THRESHOLD_SECONDS", str(JobSettings.task_threshold_seconds)),
        help="Maximum execution wait before returning an MCP task to a client that supports them (default: 10).",
    )
    parser.add_argument(
        "--job-ttl-seconds",
        type=_nonnegative_float,
        default=os.getenv("TAPIR_MCP_JOB_TTL_SECONDS", "86400"),
        help="Lifetime of completed jobs and their results; 0 disables age expiry (default: 86400).",
    )
    parser.add_argument(
        "--max-completed-jobs",
        type=_positive_int,
        default=os.getenv("TAPIR_MCP_MAX_COMPLETED_JOBS", "128"),
        help="Maximum retained completed/failed jobs, including their results (default: 128).",
    )
    parser.add_argument(
        "--result-store-max-bytes",
        type=_store_bytes,
        default=os.getenv("TAPIR_MCP_RESULT_STORE_MAX_BYTES", str(JobSettings.max_result_bytes)),
        help="Disk space for all retained results; the oldest are removed first (default: 4 GiB).",
    )
    parser.add_argument(
        "--read-part-items",
        type=_positive_int,
        default=os.getenv("TAPIR_MCP_READ_PART_ITEMS", str(JobSettings.read_part_items)),
        help="A read of more items than this is sent to Archicad in parts of this size (default: 5000).",
    )
    parser.add_argument(
        "--query-max-seconds",
        type=_positive_float,
        default=os.getenv("TAPIR_MCP_QUERY_MAX_SECONDS", str(JobSettings.max_query_seconds)),
        help="Longest time an SQL query over retained results may run (default: 60 seconds).",
    )
    defaults = ResultBudget()
    for flag, variable, default, help_text in (
        ("auto-max-bytes", "AUTO_MAX_BYTES", defaults.auto_bytes, "UTF-8 JSON limit for auto and result_read."),
        ("inline-max-bytes", "INLINE_MAX_BYTES", defaults.inline_bytes, "UTF-8 JSON limit for explicit inline."),
    ):
        parser.add_argument(
            "--result-" + flag,
            type=_positive_int,
            default=os.getenv("TAPIR_MCP_RESULT_" + variable, str(default)),
            help=help_text,
        )
    args = parser.parse_args()
    if args.result_auto_max_bytes > args.result_inline_max_bytes:
        parser.error("--result-auto-max-bytes cannot exceed --result-inline-max-bytes.")
    return args


def sse_paths_from_mount_path(mount_path: str | None) -> dict[str, str]:
    """Preserve the legacy SSE prefix in v2's explicit routes."""
    if not mount_path or mount_path == "/":
        return {}

    prefix = "/" + mount_path.strip("/")
    return {
        "sse_path": f"{prefix}/sse",
        "message_path": f"{prefix}/messages/",
    }


def main():
    args = parse_args()
    import tapir_archicad_mcp.app as app_module

    app_module.job_settings = JobSettings(
        async_threshold_seconds=args.async_threshold_seconds,
        task_threshold_seconds=args.task_threshold_seconds,
        job_ttl_seconds=args.job_ttl_seconds,
        max_completed_jobs=args.max_completed_jobs,
        max_result_bytes=args.result_store_max_bytes,
        max_query_seconds=args.query_max_seconds,
        read_part_items=args.read_part_items,
        allow_files=args.transport == "stdio",
        result_budget=ResultBudget(args.result_auto_max_bytes, args.result_inline_max_bytes),
    )
    sys.argv = [sys.argv[0]]

    logging.info(
        "Starting Archicad Tapir MCP Server with transport=%s host=%s port=%s streamable_path=%s mount_path=%s",
        args.transport,
        args.host,
        args.port,
        args.streamable_http_path,
        args.mount_path,
    )

    # MCPServer configures HTTP options on its transport methods.
    http_options: dict[str, Any] = {"host": args.host}
    if args.transport == "sse" and args.mount_path:
        http_options.update(sse_paths_from_mount_path(args.mount_path))
    elif args.transport == "streamable-http" and args.streamable_http_path:
        http_options["streamable_http_path"] = args.streamable_http_path

    if args.token and args.transport != "stdio":
        import uvicorn

        app = mcp.sse_app(**http_options) if args.transport == "sse" else mcp.streamable_http_app(**http_options)
        uvicorn.run(BearerTokenMiddleware(app, args.token), host=args.host, port=args.port)
        return

    if args.token:
        logging.warning("--token is only used for HTTP-based transports and is ignored for stdio.")

    if args.transport == "stdio":
        mcp.run(transport="stdio")
    else:
        mcp.run(transport=args.transport, port=args.port, **http_options)


if __name__ == "__main__":
    main()
