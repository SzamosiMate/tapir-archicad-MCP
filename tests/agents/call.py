"""What an agent runs to call one tool: call.py RUN TOOL, with the arguments as JSON on standard input."""

import sys
import urllib.error
import urllib.request

run, tool = sys.argv[1:]
request = urllib.request.Request(f"http://127.0.0.1:8950/{run}/{tool}", sys.stdin.buffer.read(), method="POST")
try:
    with urllib.request.urlopen(request, timeout=600) as response:
        answer = response.read()
except urllib.error.URLError as exc:
    answer = f"The test harness is not running: {exc}".encode()
sys.stdout.buffer.write(answer + b"\n")
