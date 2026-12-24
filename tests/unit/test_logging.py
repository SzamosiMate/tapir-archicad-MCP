"""Several servers run at the same time, one for each client, and each keeps a complete log."""

import os
import subprocess
import sys
import time

SERVER = """
import logging, os, sys
from tapir_archicad_mcp import logging_config
logging_config.MAX_BYTES = 2000
logging_config.setup_logging()
print(os.getpid(), flush=True)
sys.stdin.readline()
for n in range(100):
    logging.info(f"message {n} from {sys.argv[1]}")
"""


def test_servers_that_run_together_can_all_renew_their_log(tmp_path):
    logs = tmp_path / ".tapir_mcp" / "logs"
    logs.mkdir(parents=True)
    for name, age in (("tapir_mcp_server.log.5", 15), ("tapir_mcp_server.log", 13), ("other.log", 15)):
        (logs / name).touch()
        os.utime(logs / name, (time.time() - age * 86400,) * 2)

    home = {**os.environ, "HOME": str(tmp_path), "USERPROFILE": str(tmp_path)}
    pipes = dict.fromkeys(("stdin", "stdout", "stderr"), subprocess.PIPE)
    servers = [
        subprocess.Popen([sys.executable, "-c", SERVER, name], env=home, text=True, **pipes) for name in ("a", "b")
    ]
    try:
        # On Windows the process that writes the log can be a child of the one started here.
        pids = [int(server.stdout.readline()) for server in servers]
        errors = [server.communicate("go\n", timeout=20)[1] for server in servers]
    finally:
        for server in servers:
            server.kill()
            server.communicate()

    assert not any("Logging error" in text for text in errors)
    for pid, name in zip(pids, "ab", strict=True):
        files = list(logs.glob(f"*-{pid}.log*"))
        assert len(files) > 1
        text = "".join(file.read_text(encoding="utf-8") for file in files)
        assert all(f"message {n} from {name}\n" in text for n in range(100))
        assert text.count("message") == 100
    # Logs older than two weeks are deleted, and nothing else.
    assert {file.name for file in logs.iterdir() if "-" not in file.name} == {"tapir_mcp_server.log", "other.log"}
