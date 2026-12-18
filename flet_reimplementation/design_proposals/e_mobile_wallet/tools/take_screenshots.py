"""Take every screenshot of the README. The prototype must be running (python app.py, port 8605).

Usage: python tools/take_screenshots.py [OUT_DIR] [WAIT_SECONDS] [NAME_FILTER]
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = "http://127.0.0.1:%s" % os.environ.get("PORT", "8605")
BATCH = 8

SHOTS = [  # (name, route, also at 360x780)
    ("01_welcome_empty_wallet", "/welcome", True),
    ("02_wizard_where", "/state/empty/wizard/where", False),
    ("03_wizard_name", "/state/empty/wizard/name", False),
    ("04_wizard_passphrase", "/state/empty/wizard/passphrase", False),
    ("05_wizard_passphrase_errors", "/state/empty/wizard/passphrase/errors", True),
    ("06_wizard_passphrase_keyboard", "/state/empty/wizard/passphrase/keyboard", True),
    ("07_wizard_hint", "/state/empty/wizard/hint", False),
    ("08_wizard_promise", "/state/empty/wizard/promise", False),
    ("09_wizard_printing", "/state/empty/wizard/printing", False),
    ("10_wizard_ready", "/state/empty/wizard/ready", False),
    ("11_wallet_requests_pending", "/", True),
    ("12_wallet_healthy", "/state/healthy", True),
    ("13_wallet_not_published", "/state/not-published", True),
    ("14_wallet_usb_missing", "/state/usb-missing", True),
    ("15_wallet_offline", "/state/offline", False),
    ("16_card_front", "/card/phone", True),
    ("17_card_back", "/card/phone/back", True),
    ("18_card_switch_to_usb", "/card/usb-a", False),
    ("19_card_ghost_usb", "/card/usb-b", False),
    ("20_card_not_published", "/state/not-published/card/phone", False),
    ("21_present_id", "/card/phone/present", True),
    ("22_check_passphrase", "/card/phone/check", False),
    ("23_check_passphrase_ok", "/card/phone/check/ok", False),
    ("24_publish_confirmation", "/state/not-published/card/phone/publish", False),
    ("25_backup_export", "/card/usb-a/backup", False),
    ("26_backup_saved", "/card/usb-a/backup/done", False),
    ("27_restore_import", "/restore", False),
    ("28_restore_where", "/restore/where", False),
    ("29_danger_zone", "/card/phone/destroy", True),
    ("30_danger_zone_armed", "/card/phone/destroy/armed", False),
    ("31_requests_waiting", "/requests", False),
    ("32_requests_answered", "/requests/history", False),
    ("33_request_review", "/requests/1", True),
    ("34_request_unlock", "/requests/1/passphrase", False),
    ("35_request_unlock_wrong", "/requests/1/passphrase/wrong", False),
    ("36_request_unlock_keyboard", "/requests/1/passphrase/keyboard", True),
    ("37_request_confirm", "/requests/1/confirm", True),
    ("38_request_approved", "/requests/1/done", False),
    ("39_request_reject", "/requests/1/reject", False),
    ("40_request_rejected", "/requests/1/rejected", False),
    ("41_settings", "/settings", False),
    ("42_help", "/help", False),
    ("43_add_card", "/add", False),
    ("44_restore_done", "/restore/done", False),
    ("50_wallet_fr", "/fr/", True),
    ("51_request_review_fr", "/fr/requests/1", True),
    ("52_wizard_passphrase_errors_fr", "/fr/state/empty/wizard/passphrase/errors", True),
    ("53_card_front_fr", "/fr/card/usb-a", False),
    ("54_request_unlock_wrong_fr", "/fr/requests/1/passphrase/wrong", False),
    ("55_welcome_fr", "/fr/welcome", False),
    ("56_wallet_usb_missing_fr", "/fr/state/usb-missing", True),
    ("57_help_fr", "/fr/help", False),
]


def main(argv):
    out_dir = os.path.abspath(argv[0] if argv else os.path.join(HERE, "..", "screenshots"))
    wait = argv[1] if len(argv) > 1 else "8"
    only = argv[2] if len(argv) > 2 else ""
    os.makedirs(out_dir, exist_ok=True)
    shots = [s for s in SHOTS if only in s[0]]
    for width, height, items in ((390, 844, shots), (360, 780, [s for s in shots if s[2]])):
        for start in range(0, len(items), BATCH):  # One Chrome per small batch: long runs in one Chrome get flaky
            args = []
            for name, route, _small in items[start:start + BATCH]:
                args += [BASE + route, os.path.join(out_dir, "%s_%d.png" % (name, width))]
            subprocess.run([sys.executable, os.path.join(HERE, "cdp_shot.py"), str(width), str(height), wait, *args],
                           check=True)


if __name__ == "__main__":
    main(sys.argv[1:])
