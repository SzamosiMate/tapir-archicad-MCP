import logging
import os
import sys
import time
from contextlib import suppress
from logging.handlers import RotatingFileHandler
from pathlib import Path

LOG_DIR = Path.home() / ".tapir_mcp" / "logs"
MAX_BYTES = 5 * 1024 * 1024
KEEP_DAYS = 14


def set_debug_lvl_for_modules() -> None:
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("mcp").setLevel(logging.WARNING)
    logging.getLogger("multiconn_archicad").setLevel(logging.INFO)


def setup_logging() -> None:
    """Log to the console and to a file of this process.

    Every client starts a server of its own. They cannot share a file, because Windows does not let one server
    rename a full log that another one has open.
    """
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    _delete_old_logs()
    log_file = LOG_DIR / f"tapir_mcp_server-{time.strftime('%Y%m%d-%H%M%S')}-{os.getpid()}.log"
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(name)s - %(message)s",
        handlers=[
            RotatingFileHandler(log_file, maxBytes=MAX_BYTES, backupCount=5, encoding="utf-8"),
            logging.StreamHandler(sys.stderr),
        ],
        force=True,
    )
    set_debug_lvl_for_modules()
    logging.getLogger(__name__).info(f"Logging initialized. Persistent logs will be stored in: {log_file}")


def _delete_old_logs() -> None:
    oldest = time.time() - KEEP_DAYS * 24 * 60 * 60
    for file in LOG_DIR.glob("tapir_mcp_server*.log*"):
        # Another server may be using the file, or deleting it too.
        with suppress(OSError):
            if file.stat().st_mtime < oldest:
                file.unlink()
