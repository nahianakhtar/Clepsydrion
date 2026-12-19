"""
Native Chromeless Windows Desktop Launcher for Clepsydrion (Subvenyx 4D Cryo CAD).
Starts loopback-only (127.0.0.1) HTTP transport, opens an isolated Edge --app= shell
with zero personal-profile cookie touch, and tracks the live Win32 Chrome_WidgetWin_1 HWND
so the embedded server stays alive even when Edge's launcher stub hands off to a broker.
"""

from __future__ import annotations

import argparse
import ctypes
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import webbrowser
from ctypes import wintypes

ROOT = pathlib.Path(__file__).resolve().parent
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from clepsydrion.http_app import create_loopback_server  # noqa: E402


def _find_edge_binary() -> str | None:
    candidates: list[str | None] = [shutil.which("msedge")]
    for env_key in ("ProgramFiles(x86)", "ProgramFiles"):
        base = os.environ.get(env_key, "")
        if base:
            candidates.append(os.path.join(base, "Microsoft", "Edge", "Application", "msedge.exe"))
    for candidate in candidates:
        if candidate and os.path.isfile(candidate):
            return candidate
    return None


def _list_edge_widget_hwnds() -> dict[int, str]:
    """Enumerate visible Win32 Chrome_WidgetWin_1 top-level HWNDs and their window titles."""
    if sys.platform != "win32":
        return {}
    user32 = ctypes.windll.user32
    found: dict[int, str] = {}

    enum_proc_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def _callback(hwnd: int, _lparam: int) -> bool:
        if not user32.IsWindowVisible(hwnd):
            return True
        cls_buf = ctypes.create_unicode_buffer(128)
        user32.GetClassNameW(hwnd, cls_buf, 128)
        if cls_buf.value == "Chrome_WidgetWin_1":
            title_buf = ctypes.create_unicode_buffer(512)
            user32.GetWindowTextW(hwnd, title_buf, 512)
            found[int(hwnd)] = title_buf.value
        return True

    cb = enum_proc_type(_callback)
    user32.EnumWindows(cb, 0)
    return found


def _hwnd_is_alive(hwnd: int) -> bool:
    if sys.platform != "win32":
        return False
    user32 = ctypes.windll.user32
    return bool(user32.IsWindow(hwnd) and user32.IsWindowVisible(hwnd))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Clepsydrion Native Desktop Launcher")
    parser.add_argument("--port", type=int, default=0, help="Loopback port (0 = auto-assign)")
    parser.add_argument("--external-url", type=str, default="", help="Attach to already-running loopback URL")
    args = parser.parse_args(argv)

    srv = None
    actual_port = 0
    if args.external_url:
        url = args.external_url
    else:
        srv = create_loopback_server(host="127.0.0.1", port=int(args.port))
        actual_port = int(srv.server_address[1])
        url = f"http://127.0.0.1:{actual_port}/"
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        time.sleep(0.15)

    profile_dir = tempfile.mkdtemp(prefix="Clepsydrion_AppShell_")
    edge = _find_edge_binary()

    try:
        if edge and sys.platform == "win32":
            before_hwnds = set(_list_edge_widget_hwnds().keys())
            proc = subprocess.Popen(
                [
                    edge,
                    f"--user-data-dir={profile_dir}",
                    "--no-first-run",
                    "--no-default-browser-check",
                    "--disable-sync",
                    "--disable-extensions",
                    f"--app={url}",
                    "--window-size=1440,900",
                ]
            )
            # Track the newly created Chrome_WidgetWin_1 HWND even if msedge launcher stub exits early
            app_hwnd = 0
            port_tag = f"127.0.0.1:{actual_port}" if actual_port else "127.0.0.1"
            for _ in range(60):
                time.sleep(0.25)
                current = _list_edge_widget_hwnds()
                for hw, title in current.items():
                    if hw not in before_hwnds and ("Clepsydrion" in title or port_tag in title or "127.0.0.1" in title):
                        app_hwnd = hw
                        break
                if app_hwnd:
                    break

            if app_hwnd:
                while _hwnd_is_alive(app_hwnd):
                    time.sleep(0.4)
            else:
                proc.wait()
        else:
            webbrowser.open(url)
            if srv is not None:
                try:
                    while True:
                        time.sleep(1.0)
                except KeyboardInterrupt:
                    pass
    finally:
        if srv is not None:
            srv.shutdown()
            srv.server_close()
        shutil.rmtree(profile_dir, ignore_errors=True)

    return 0


if __name__ == "__main__":
    sys.exit(main())
