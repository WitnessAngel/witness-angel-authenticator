"""Take the screenshots of the prototype (the server must run on port 8603: `python app.py`).

Usage: python tools/shots.py [--out DIR] [--wait SECONDS] [FILTER ...]
A FILTER keeps the shots whose file name contains it (e.g. `board 1280`, `07_`). No filter = all.
Drives headless Chrome through tools/cdp_shot.py (device scale 2)."""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

BASE = "http://127.0.0.1:8603"
HEIGHTS = {400: 860, 800: 1000, 1280: 800}

SHOTS = [  # (name, route, widths)
    ("01_welcome", "/state/empty/welcome", (400, 1280)),
    ("02_wizard_where", "/state/empty/wizard/where", (400,)),
    ("03_wizard_passphrase_errors", "/state/empty/wizard/passphrase/errors", (400, 1280)),
    ("04_wizard_safety", "/state/empty/wizard/safety", (400,)),
    ("05_wizard_generating", "/state/empty/wizard/generating", (400,)),
    ("06_wizard_created", "/wizard/done", (400, 1280)),
    ("07_board_ready", "/state/ready/board", (400, 1280)),
    ("08_board_not_published", "/state/not-published/board", (400, 1280)),
    ("09_board_publish_in_place", "/state/not-published/board/publish", (400, 1280)),
    ("10_board_requests_pending", "/state/requests/board", (400, 1280)),
    ("11_board_usb_missing", "/state/usb-missing/board", (400, 1280)),
    ("12_board_passphrase_wrong", "/state/recheck/board/passphrase/wrong", (400, 1280)),
    ("13_board_backup_in_place", "/state/usb/board/backup", (400,)),
    ("14_board_identity_share", "/state/ready/board/created/share", (400,)),
    ("15_focus_request", "/state/requests/focus", (400, 1280)),
    ("16_focus_step", "/state/new/focus", (400, 1280)),
    ("17_focus_all_clear", "/state/ready/focus/done", (400,)),
    ("18_requests_board", "/state/requests/requests", (400, 1280)),
    ("19_request_detail", "/state/requests/requests/1", (400, 1280)),
    ("20_request_accept_wrong_passphrase", "/state/requests/requests/1/accept/wrong", (400, 1280)),
    ("21_request_reject", "/state/requests/requests/1/reject", (400,)),
    ("22_requests_answered", "/state/requests/requests/history", (400,)),
    ("23_keyrings_side_by_side", "/state/requests/keyrings", (400, 1280)),
    ("24_board_usb_keyring", "/state/usb/board", (400, 1280)),
    ("25_restore_backup", "/state/empty/wizard/restore", (400, 1280)),
    ("26_settings", "/settings", (400, 1280)),
    ("27_more_menu", "/more", (400,)),
    ("28_danger_zone", "/state/requests/danger", (400, 1280)),
    ("29_help", "/help", (400, 1280)),
    ("30_board_fr", "/fr/state/not-published/board", (400, 1280)),
    ("31_board_offline", "/state/offline/board", (400,)),
    ("32_board_tablet", "/state/requests/board", (800,)),
]
EXTRA_ROUTES = [  # Reachable states that have no screenshot of their own
    "/", "/board/passphrase/ok", "/board/backup/done", "/board/created/details", "/state/new/board",
    "/state/recheck/board", "/requests/3", "/requests/4", "/requests/2/accept", "/focus/2", "/focus/1/accept",
    "/state/new/focus/2", "/state/new/focus/3", "/wizard/name", "/wizard/passphrase", "/wizard/existing",
    "/wizard/restore/done", "/keyrings/add", "/danger/armed", "/settings/tested", "/help/1", "/fr/settings",
    "/fr/state/requests/board", "/state/usb-missing/requests", "/state/usb/requests", "/state/empty/board",
    "/fr/state/empty/welcome", "/state/usb-missing/keyrings",
]
ROUTES_TO_CHECK = [route for _name, route, _widths in SHOTS] + EXTRA_ROUTES


def shoot(width, height, wait, pairs, batch=8):
    """Run cdp_shot.py on small batches, each in its own process (its DevTools port derives from the PID),
    and try again whatever a failed batch left behind."""
    for _url, out in pairs:
        if os.path.exists(out):
            os.remove(out)
    for _attempt in range(len(pairs) // batch + 4):
        todo = [pair for pair in pairs if not os.path.exists(pair[1])][:batch]
        if not todo:
            return
        command = [sys.executable, os.path.join(HERE, "cdp_shot.py"), str(width), str(height), str(wait)]
        for pair in todo:
            command += pair
        try:
            subprocess.run(command, timeout=len(todo) * (wait + 15) + 30)
        except subprocess.TimeoutExpired:
            print("batch timed out, retrying")
    print("GAVE UP on", [out for _url, out in pairs if not os.path.exists(out)])


def main(argv):
    out_dir, wait, filters = os.path.join(HERE, "..", "screenshots"), 8.0, []
    args = list(argv)
    while args:
        arg = args.pop(0)
        if arg == "--out":
            out_dir = args.pop(0)
        elif arg == "--wait":
            wait = float(args.pop(0))
        else:
            filters.append(arg)
    os.makedirs(out_dir, exist_ok=True)
    for width, height in HEIGHTS.items():
        pairs = []
        for name, route, widths in SHOTS:
            file_name = "%s_%d.png" % (name, width)
            if width in widths and (not filters or any(f in file_name for f in filters)):
                pairs.append((BASE + route, os.path.join(out_dir, file_name)))
        if pairs:
            shoot(width, height, wait, pairs)


if __name__ == "__main__":
    main(sys.argv[1:])
