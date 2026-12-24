"""Start the loopback-only server and open the local workspace."""
from threading import Thread
from urllib.request import urlopen
import time
import webbrowser

from backend.model import ROOT

URL = "http://127.0.0.1:8074"


def running():
    try:
        with urlopen(URL, timeout=1) as page:
            return b"<title>Forma" in page.read(2048)
    except OSError:
        return False


def open_ready():
    for _ in range(90):
        if running():
            webbrowser.open(URL)
            return
        time.sleep(0.5)


if __name__ == "__main__":
    if not (ROOT / "frontend/dist/index.html").exists():
        raise SystemExit("Run npm --prefix frontend run build")
    if running():
        webbrowser.open(URL)
    else:
        import uvicorn
        Thread(target=open_ready, daemon=True).start()
        uvicorn.run("backend.main:app", host="127.0.0.1", port=8074)
