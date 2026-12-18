"""Regenerate the screenshots of the proposal (the prototype must be running: `python app.py`).

Usage: python tools/shots.py [WIDTH HEIGHT [NAME_FILTER ...]]     (default 390 844, every screen)
Writes screenshots/NN_<screen>_<width>.png. At a width other than 390, only the main screens are taken unless a
filter is given. PARALLEL (default 3) Chrome processes, one tab each at a time; WAIT seconds per shot.
"""
import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cdp_shot  # noqa: E402

BASE = os.environ.get("BASE_URL", "http://127.0.0.1:8604")
WAIT = float(os.environ.get("WAIT", "8"))
PARALLEL = int(os.environ.get("PARALLEL", "3"))  # Separate Chrome processes, not tabs
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "screenshots")
SHOTS = [  # (name, route, also taken at 360x780)
    ("01_welcome", "/welcome", True),
    ("02_welcome_resume_after_interruption", "/welcome/resume", False),
    ("03_existing_authenticator_found", "/state/first/sheet/switch", False),
    ("04_wizard_where", "/wizard/where", False),
    ("05_wizard_name_keyboard", "/wizard/name/keyboard", False),
    ("06_wizard_passphrase", "/wizard/passphrase", False),
    ("07_wizard_passphrase_keyboard", "/wizard/passphrase/keyboard", True),
    ("08_wizard_passphrase_errors", "/wizard/passphrase/errors", True),
    ("09_wizard_hint", "/wizard/hint", False),
    ("10_wizard_safety", "/wizard/safety", False),
    ("11_wizard_generating", "/wizard/generating", False),
    ("12_wizard_ready", "/wizard/ready", False),
    ("13_home_healthy", "/state/healthy", True),
    ("14_home_island_expanded", "/state/healthy/island", True),
    ("15_home_not_published", "/state/not-published", True),
    ("16_home_requests_pending", "/state/pending", True),
    ("17_home_usb_key_missing", "/state/usb-missing", True),
    ("18_home_offline", "/state/offline", False),
    ("19_home_checking", "/state/checking", False),
    ("20_home_feedback_in_island", "/flash/copied", False),
    ("21_publish_sheet", "/sheet/publish", False),
    ("22_switch_authenticator", "/sheet/switch", True),
    ("23_authenticator_id_qr", "/sheet/share", False),
    ("24_requests_pending", "/requests", True),
    ("25_requests_history", "/requests/history", False),
    ("26_requests_empty", "/requests/empty", False),
    ("27_request_detail", "/requests/1", True),
    ("28_request_accept", "/requests/1/accept", False),
    ("29_request_accept_keyboard", "/requests/1/accept/keyboard", True),
    ("30_request_accept_wrong_passphrase", "/requests/1/accept/wrong", False),
    ("31_request_accept_after_interruption", "/requests/1/accept/resumed", False),
    ("32_request_reject", "/requests/1/reject", False),
    ("33_requests_after_approval", "/requests/flash/approved", False),
    ("34_more_menu", "/sheet/menu", True),
    ("35_backup_export", "/sheet/backup", False),
    ("36_check_passphrase", "/sheet/check", False),
    ("37_check_passphrase_ok", "/sheet/check/ok", False),
    ("38_add_authenticator", "/add", False),
    ("39_restore_import", "/restore", False),
    ("40_restore_done", "/restore/done", False),
    ("41_settings", "/settings", True),
    ("42_danger_zone", "/danger", False),
    ("43_danger_zone_armed", "/danger/armed", True),
    ("44_technical_details", "/details", False),
    ("45_help", "/help", False),
    ("46_left_handed_request_detail", "/left/requests/1", False),
    ("47_fr_home_requests_pending", "/fr/state/pending", False),
    ("48_fr_wizard_passphrase_errors", "/fr/wizard/passphrase/errors", False),
    ("49_fr_request_accept_keyboard", "/fr/requests/1/accept/keyboard", False),
    ("50_fr_more_menu", "/fr/sheet/menu", False),
    ("51_wide_window_phone_column", "/state/pending", False),
]


async def run(width, height, filters):
    """One headless Chrome per worker, one tab at a time in each: a background tab is not painted (blank shot)."""
    todo = [(n, r) for n, r, small in SHOTS
            if (any(f in n for f in filters) if filters else (width == 390 or small))]
    base_port = 9300 + os.getpid() % 400
    queue = list(todo)

    async def worker(index):
        chrome = cdp_shot._start_chrome(base_port + index)
        try:
            while queue:
                name, route = queue.pop(0)
                wide = name.endswith("phone_column")
                w, h = (1100, 900) if wide else (width, height)
                await cdp_shot._shoot(base_port + index, w, h, WAIT, BASE + route,
                                      os.path.join(OUT, "%s_%d.png" % (name, w)))
        finally:
            chrome.kill()

    await asyncio.gather(*(worker(i) for i in range(min(PARALLEL, len(todo)))))


if __name__ == "__main__":
    args = sys.argv[1:]
    size = (int(args[0]), int(args[1])) if len(args) >= 2 else (390, 844)
    os.makedirs(OUT, exist_ok=True)
    asyncio.run(run(*size, args[2:]))
