"""Take every screenshot of the proposal (the app must be running on port 8601, see ../README.md).

Usage: python take_screenshots.py [name-filter ...]      e.g.  python take_screenshots.py home wizard
Uses cdp_shot.py (headless Chrome over DevTools), a few tabs at a time.
"""
import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cdp_shot  # noqa: E402

BASE = "http://127.0.0.1:%s" % os.environ.get("PORT", "8601")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "screenshots")
NARROW, WIDE = (400, 860), (1280, 800)
WAIT = float(os.environ.get("WAIT", "8"))
PARALLEL = int(os.environ.get("PARALLEL", "4"))

# (file name without width, route, sizes)
SHOTS = [
    ("01_welcome", "/welcome", (NARROW, WIDE)),
    ("02_wizard_where", "/wizard/where", (NARROW,)),
    ("03_wizard_name", "/wizard/name", (NARROW,)),
    ("04_wizard_passphrase", "/wizard/passphrase", (NARROW,)),
    ("05_wizard_passphrase_errors", "/wizard/passphrase-errors", (NARROW, WIDE)),
    ("06_wizard_promise", "/wizard/promise", (NARROW,)),
    ("07_wizard_forging", "/wizard/forging", (NARROW,)),
    ("08_wizard_ready", "/wizard/ready", (NARROW, WIDE)),
    ("10_home_healthy", "/", (NARROW, WIDE)),
    ("11_home_not_published", "/state/not-published", (NARROW, WIDE)),
    ("12_home_requests", "/state/requests", (NARROW, WIDE)),
    ("13_home_usb_missing", "/state/usb-missing", (NARROW, WIDE)),
    ("14_home_offline", "/state/offline", (NARROW,)),
    ("15_home_reminders", "/state/reminders", (NARROW, WIDE)),
    ("16_home_damaged", "/state/damaged", (NARROW,)),
    ("17_inside_the_vault", "/vault", (NARROW,)),
    ("18_keyring", "/keyring", (NARROW, WIDE)),
    ("19_keyring_empty_place", "/keyring/usb_f", (NARROW,)),
    ("20_requests", "/requests", (NARROW, WIDE)),
    ("21_request_detail", "/requests/1", (NARROW, WIDE)),
    ("22_request_accept", "/requests/1/accept", (NARROW,)),
    ("23_request_accept_wrong", "/requests/1/accept-wrong", (NARROW, WIDE)),
    ("24_request_reject", "/requests/1/reject", (NARROW,)),
    ("25_request_answered", "/requests/3", (NARROW,)),
    ("30_check_passphrase", "/check", (NARROW,)),
    ("31_check_passphrase_ok", "/check/ok", (NARROW,)),
    ("32_publish_confirmation", "/publish", (NARROW, WIDE)),
    ("33_backup_export", "/backup", (NARROW, WIDE)),
    ("34_restore_import", "/restore", (NARROW,)),
    ("35_authenticator_id", "/share", (NARROW,)),
    ("36_technical_details", "/details", (NARROW,)),
    ("40_settings", "/settings", (NARROW, WIDE)),
    ("41_danger_zone", "/danger", (NARROW, WIDE)),
    ("42_help", "/help", (NARROW, WIDE)),
    ("50_home_requests_fr", "/fr/state/requests", (NARROW, WIDE)),
    ("51_wizard_passphrase_errors_fr", "/fr/wizard/passphrase-errors", (NARROW,)),
    ("52_welcome_fr", "/fr/welcome", (NARROW,)),
]


async def run(jobs):
    """One headless Chrome per worker, one tab at a time in each: a background tab is not painted."""
    base_port = 9300 + os.getpid() % 400
    queue = list(jobs)

    async def worker(index):
        chrome = cdp_shot._start_chrome(base_port + index)
        try:
            while queue:
                width, height, url, out = queue.pop(0)
                await cdp_shot._shoot(base_port + index, width, height, WAIT, url, out)
        finally:
            chrome.kill()
    await asyncio.gather(*(worker(i) for i in range(min(PARALLEL, len(jobs)))))


def main(filters):
    os.makedirs(OUT, exist_ok=True)
    jobs = []
    for name, route, sizes in SHOTS:
        if filters and not any(f in name for f in filters):
            continue
        for width, height in sizes:
            jobs.append((width, height, BASE + route, os.path.join(OUT, "%s_%d.png" % (name, width))))
    asyncio.run(run(jobs))


if __name__ == "__main__":
    main(sys.argv[1:])
