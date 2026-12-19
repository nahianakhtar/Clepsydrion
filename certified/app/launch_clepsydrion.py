#!/usr/bin/env python3
"""Clepsydrion desktop launcher.

Serves this folder on 127.0.0.1 and opens it as a chromeless app window in
Microsoft Edge, Google Chrome or Chromium when one is installed, otherwise in
the default browser. Standard library only; no network access beyond loopback.
"""

from __future__ import annotations

import functools
import http.server
import os
import pathlib
import shutil
import socketserver
import subprocess
import sys
import threading
import webbrowser

HERE = pathlib.Path(__file__).resolve().parent
CANDIDATES = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "msedge", "google-chrome", "chromium", "chromium-browser", "chrome",
]


def find_browser() -> str | None:
    for c in CANDIDATES:
        if os.path.isabs(c) and os.path.exists(c):
            return c
        found = shutil.which(c)
        if found:
            return found
    return None


def main() -> int:
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(HERE))
    handler.log_message = lambda *a, **k: None  # type: ignore[attr-defined]
    with socketserver.TCPServer(("127.0.0.1", 0), handler) as srv:
        url = f"http://127.0.0.1:{srv.server_address[1]}/index.html"
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        exe = find_browser()
        if exe:
            proc = subprocess.Popen([exe, f"--app={url}", "--window-size=1600,960", "--new-window"])
            print(f"Clepsydrion running at {url} (close the window, then press Ctrl+C here)")
            try:
                proc.wait()
                threading.Event().wait()
            except KeyboardInterrupt:
                pass
        else:
            webbrowser.open(url)
            print(f"Clepsydrion running at {url}; press Ctrl+C to stop")
            try:
                threading.Event().wait()
            except KeyboardInterrupt:
                pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
