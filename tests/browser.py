"""Rebuild frontend first, then run with python -m tests.browser."""
import os
import subprocess
from tests.http_benchmark import local_server
from backend.model import ROOT

if __name__ == "__main__":
    with local_server() as url:
        subprocess.run(["node", "check.mjs"], cwd=ROOT / "frontend", check=True,
                       env={**os.environ, "FORMA_URL": url})
