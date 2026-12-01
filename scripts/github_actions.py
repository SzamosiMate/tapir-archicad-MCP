"""Small GitHub CLI client shared by CI and release automation."""

import json
import os
import subprocess
from urllib.parse import quote


class GitHub:
    def __init__(self):
        self.repo = os.environ["GITHUB_REPOSITORY"]

    def api(self, endpoint, method="GET", data=None):
        args = ["gh", "api", f"repos/{self.repo}/{endpoint}", "--method", method]
        if data is not None:
            args += ["--input", "-"]
        result = subprocess.run(
            args,
            input=json.dumps(data) if data is not None else None,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=True,
        )
        return json.loads(result.stdout) if result.stdout.strip() else None

    def pages(self, endpoint, key=None):
        page = 1
        while True:
            separator = "&" if "?" in endpoint else "?"
            response = self.api(f"{endpoint}{separator}per_page=100&page={page}")
            items = response[key] if key else response
            yield from items
            if len(items) < 100:
                return
            page += 1

    def release(self, tag):
        return self.api(f"releases/tags/{quote(tag, safe='')}")

    def commit(self, ref):
        return self.api(f"commits/{quote(ref, safe='')}")["sha"]


def output(name, value):
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as stream:
        stream.write(f"{name}={value}\n")
