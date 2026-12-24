"""Exercise an isolated HTTP server, never the user's database."""
import json
import math
import platform
import socket
import statistics
import tempfile
import threading
import time
from contextlib import contextmanager
from pathlib import Path

import httpx
import uvicorn
from sqlalchemy import create_engine
from backend import main
from backend.model import ROOT, VERSION


@contextmanager
def local_server():
    original = main.engine
    with tempfile.TemporaryDirectory() as tmp, socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        url = f"http://127.0.0.1:{sock.getsockname()[1]}"
        main.engine = create_engine(f"sqlite:///{Path(tmp) / 'test.db'}")
        server = uvicorn.Server(uvicorn.Config(main.app, log_level="warning"))
        thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            for _ in range(600):
                if server.started:
                    break
                if not thread.is_alive():
                    raise RuntimeError("Server failed to start")
                time.sleep(0.1)
            else:
                raise TimeoutError("Server did not start in 60 s")
            yield url
        finally:
            server.should_exit = True
            thread.join()
            main.engine.dispose()
            main.engine = original


def measure():
    cases = []
    for i, (job, _, _) in enumerate(main.DEMO, 1):
        name = "Python" if i == 4 else job
        body = (ROOT / "data" / (name + ".txt")).read_text(encoding="utf-8-sig")
        cases.append((f"/api/jobs/{i}/profiles", dict(name=body.splitlines()[0], role=job, body=body)))
    samples = []
    with local_server() as url, httpx.Client(base_url=url, trust_env=False, timeout=30) as client:
        for i in range(44):
            route, payload = cases[i % 4]
            start = time.perf_counter()
            response = client.post(route, json=payload)
            elapsed = (time.perf_counter() - start) * 1000
            assert response.status_code == 200
            if i >= 4:
                samples.append(dict(role=payload["role"], status=response.status_code, ms=round(elapsed, 2)))
        assert len(client.get("/api/workspace").json()["profiles"]) == 13 + 44
    ms = sorted(row["ms"] for row in samples)
    result = dict(version=VERSION, os=platform.system() + " " + platform.release(),
                  python=platform.python_version(), cpu=platform.processor(), warmup=4,
                  n=len(ms), median_ms=round(statistics.median(ms), 2),
                  p95_ms=ms[math.ceil(0.95 * len(ms))-1], max_ms=max(ms), target_ms=500)
    print(result)
    (ROOT / "evidence/benchmark.json").write_text(
        json.dumps({**result, "rows": samples}, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    measure()
