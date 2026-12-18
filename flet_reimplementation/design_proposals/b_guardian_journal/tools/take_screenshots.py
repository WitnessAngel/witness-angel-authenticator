"""Take the screenshots of the prototype (the server must be running on port 8602).

Usage: <python> tools/take_screenshots.py [name-filter ...]
    FLET_FORCE_WEB_SERVER=1 <python> app.py &        # serve without opening a browser tab
    <python> tools/take_screenshots.py               # every screenshot of shots.py
    <python> tools/take_screenshots.py 10_ 19_       # only those whose file name contains one of the filters
"""
import asyncio
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import cdp_shot  # noqa: E402
from shots import SHOTS  # noqa: E402

BASE_URL = "http://127.0.0.1:8602"
WAIT_SECONDS = float(os.environ.get("SHOT_WAIT", "7"))
OUT_DIR = os.path.join(os.path.dirname(HERE), "screenshots")


def main(filters):
    os.makedirs(OUT_DIR, exist_ok=True)
    port = 9300 + os.getpid() % 500
    chrome = cdp_shot._start_chrome(port)
    try:
        for name, route, sizes in SHOTS:
            for width, height in sizes:
                file_name = "%s_%d.png" % (name, width)
                if filters and not any(f in file_name for f in filters):
                    continue
                asyncio.run(cdp_shot._shoot(port, width, height, WAIT_SECONDS, BASE_URL + route,
                                            os.path.join(OUT_DIR, file_name)))
    finally:
        chrome.kill()


if __name__ == "__main__":
    main(sys.argv[1:])
