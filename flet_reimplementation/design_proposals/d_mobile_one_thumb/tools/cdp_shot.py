"""Screenshot Flet web pages with headless Chrome over the DevTools protocol.

Usage: python cdp_shot.py WIDTH HEIGHT WAIT_SECONDS URL OUT.png [URL OUT.png ...]
Each URL is loaded in a fresh tab at WIDTH x HEIGHT (CSS px, device scale 2), then captured after WAIT_SECONDS.
Needs the `websockets` package (present in the Flet venv).
"""
import asyncio
import base64
import itertools
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request

import websockets

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"


def _start_chrome(port):
    profile = tempfile.mkdtemp(prefix="cdpshot_")
    return subprocess.Popen([CHROME, "--headless=new", "--enable-unsafe-swiftshader", "--hide-scrollbars",
                             "--no-first-run", "--no-default-browser-check", f"--remote-debugging-port={port}",
                             f"--user-data-dir={profile}", "about:blank"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def _new_tab(port):
    for _ in range(50):
        try:
            req = urllib.request.Request(f"http://127.0.0.1:{port}/json/new?about:blank", method="PUT")
            return json.load(urllib.request.urlopen(req))
        except OSError:
            time.sleep(0.2)
    raise RuntimeError("Chrome DevTools endpoint not reachable")


async def _shoot(port, width, height, wait, url, out):
    tab = _new_tab(port)
    counter = itertools.count(1)
    async with websockets.connect(tab["webSocketDebuggerUrl"], max_size=None) as ws:
        async def call(method, **params):
            msg_id = next(counter)
            await ws.send(json.dumps({"id": msg_id, "method": method, "params": params}))
            while True:
                msg = json.loads(await ws.recv())
                if msg.get("id") == msg_id:
                    if "error" in msg:
                        raise RuntimeError(msg["error"])
                    return msg.get("result", {})
        await call("Emulation.setDeviceMetricsOverride", width=width, height=height, deviceScaleFactor=2,
                   mobile=width < 600)
        await call("Page.enable")
        await call("Page.navigate", url=url)
        await asyncio.sleep(wait)
        data = await call("Page.captureScreenshot", format="png")
    with open(out, "wb") as f:
        f.write(base64.b64decode(data["data"]))
    urllib.request.urlopen(f"http://127.0.0.1:{port}/json/close/{tab['id']}")
    print("wrote", out)


def main(argv):
    width, height, wait = int(argv[0]), int(argv[1]), float(argv[2])
    pairs = list(zip(argv[3::2], argv[4::2]))
    port = 9300 + os.getpid() % 500
    chrome = _start_chrome(port)
    try:
        for url, out in pairs:
            asyncio.run(_shoot(port, width, height, wait, url, out))
    finally:
        chrome.kill()


if __name__ == "__main__":
    main(sys.argv[1:])
