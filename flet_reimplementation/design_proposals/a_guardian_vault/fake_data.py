"""Fake, in-memory data of the prototype. Nothing is read from or written to disk; nothing is sent anywhere.

Bilingual texts are (English, French) pairs.
"""
import copy
import re

import flet as ft

GATEWAY_URL = "https://api.witnessangel.com/gateway/jsonrpc/"
HINT = ("The song of our road trip + grandma's house number",
        "La chanson de notre road trip + le numéro de la maison de mamie")
TODAY = ("10 Dec 2026", "10 déc. 2026")

# The keyring: every place where an authenticator can live, with what the probe found there.
KEYRING = [
    {"key": "device", "icon": ft.Icons.SMARTPHONE, "state": "ready", "owner": "Alice Martin",
     "where": ("On this device", "Sur cet appareil"), "uid": "0f2a61c8-3be4-4b0e-9d6f-ebaf11a9c841",
     "path": "C:/Users/alice/.witnessangel/authenticator.keystore", "created": ("14 March 2026", "14 mars 2026")},
    {"key": "usb_e", "icon": ft.Icons.USB, "state": "ready", "owner": ("Alice Martin (work)", "Alice Martin (travail)"),
     "where": ("USB key E: · KINGSTON", "Clé USB E: · KINGSTON"), "uid": "0f31a7d2-90c4-4f6b-a1e8-5c02d94b7f3e",
     "path": "E:/authenticator.keystore", "created": ("2 June 2026", "2 juin 2026")},
    {"key": "usb_f", "icon": ft.Icons.USB, "state": "empty", "owner": None,
     "where": ("USB key F: · SANDISK", "Clé USB F: · SANDISK"), "uid": None, "path": "F:/authenticator.keystore"},
    {"key": "folder", "icon": ft.Icons.FOLDER_OUTLINED, "state": "damaged", "owner": None,
     "where": ("Folder …/Documents/WA-old", "Dossier …/Documents/WA-old"), "uid": None,
     "path": "C:/Users/alice/Documents/WA-old"},
]

REQUESTS = {
    1: {"id": 1, "status": "pending",
        "title": ("Judicial request n° 42: burglary of 24 October, 12 rue des Lilas",
                  "Réquisition judiciaire n° 42 : cambriolage du 24 octobre, 12 rue des Lilas"),
        "ago": ("2 hours ago", "il y a 2 heures"), "date": ("10 Dec 2026, 16:12", "10 déc. 2026, 16:12"),
        "requester": "0f3b22c1-7a10-4d55-b2f0-9e1c44a03c9e", "uid": "0f3b9a01-5e2c-4c1b-8f3a-6d1e0b7a42d1",
        "response_key": "RSA_OAEP …9e1c44a03c9e",
        "recordings": [("20261024_120000_camera_0.mp4.crypt", "…77083ebd5268", "…e73ef2775b3b"),
                       ("20261024_120000_camera_1.mp4.crypt", "…f2b037232614", "…e0478b03bffb")]},
    2: {"id": 2, "status": "pending",
        "title": ("Insurance claim AX-2291: water damage, hallway camera",
                  "Sinistre AX-2291 : dégât des eaux, caméra du couloir"),
        "ago": ("yesterday", "hier"), "date": ("9 Dec 2026, 09:40", "9 déc. 2026, 09:40"),
        "requester": "0f39d110-2b8e-4a07-9c35-71f0aa5e8d02", "uid": "0f3b5c77-0d1f-4e9a-b6c2-2a9f3e1d7b10",
        "response_key": "RSA_OAEP …71f0aa5e8d02",
        "recordings": [("20261207_231500_hallway.mp4.crypt", "…5b0d20ced145", "…e73ef2775b3b"),
                       ("20261207_233000_hallway.mp4.crypt", "…6d8e0464b9af", "…e0478b03bffb"),
                       ("20261208_000000_hallway.mp4.crypt", "…8b03bffbdf7f", "…f1a06d8e0464")]},
    3: {"id": 3, "status": "accepted",
        "title": ("Family request: grandma's fall on 3 September, living-room camera",
                  "Demande familiale : chute de mamie le 3 septembre, caméra du salon"),
        "ago": ("3 months ago", "il y a 3 mois"), "date": ("4 Sept 2026, 18:02", "4 sept. 2026, 18:02"),
        "decided": ("5 Sept 2026", "5 sept. 2026"),
        "requester": "0f2e77b0-11c2-4f3d-8a90-0b6d5c2e1f44", "uid": "0f2e9d3c-4a6b-4d2e-9f10-7c8b1a2d3e4f",
        "response_key": "RSA_OAEP …0b6d5c2e1f44",
        "recordings": [("20260903_141000_living_room.mp4.crypt", "…2e1f44a09b7c", "…e73ef2775b3b")]},
    4: {"id": 4, "status": "rejected",
        "title": ("\"URGENT please accept\" (no explanation given)", "« URGENT merci d'accepter » (sans explication)"),
        "ago": ("4 months ago", "il y a 4 mois"), "date": ("12 Aug 2026, 03:27", "12 août 2026, 03:27"),
        "decided": ("12 Aug 2026", "12 août 2026"),
        "requester": "0f2c0a9e-6f5d-4b1a-a3c7-55d0e9f8b6a1", "uid": "0f2c1b44-9e8d-4c7b-b6a5-4d3c2b1a0f9e",
        "response_key": "RSA_OAEP …55d0e9f8b6a1",
        "recordings": [("20260811_220000_front_door.mp4.crypt", "…9f8b6a1c0d2e", "…e0478b03bffb")]},
    5: {"id": 5, "status": "accepted",
        "title": ("Police report 2026/0611: bicycle theft, garage camera",
                  "Procès-verbal 2026/0611 : vol de vélo, caméra du garage"),
        "ago": ("6 months ago", "il y a 6 mois"), "date": ("12 June 2026, 10:15", "12 juin 2026, 10:15"),
        "decided": ("13 June 2026", "13 juin 2026"),
        "requester": "0f27e5d1-3c2b-4a19-8f07-e6d5c4b3a291", "uid": "0f27f6a2-1b0c-4d3e-a5f6-b7c8d9e0f1a2",
        "response_key": "RSA_OAEP …e6d5c4b3a291",
        "recordings": [("20260610_174500_garage.mp4.crypt", "…c4b3a2915e6f", "…f1a06d8e0464"),
                       ("20260610_180000_garage.mp4.crypt", "…a2915e6f7d80", "…f1a06d8e0464")]},
}

KEYPAIRS = ["RSA_OAEP …1053c90de73ef2775b3b", "RSA_OAEP …1053c90de0478b03bffb", "RSA_OAEP …1053c90df1a06d8e0464"]

BACKUP_FILES = [("authenticator_alice-martin_c841_2026-11-19.zip", ("19 Nov 2026 · 9 KB", "19 nov. 2026 · 9 Ko")),
                ("authenticator_alice-martin-work_7f3e_2026-06-02.zip", ("2 June 2026 · 9 KB", "2 juin 2026 · 9 Ko")),
                ("authenticator_old_2025-01-08.zip", ("8 Jan 2025 · 8 KB", "8 janv. 2025 · 8 Ko"))]


def _glue(value):
    """No line break between an ellipsis and the end of an ID ("…c841"): a word joiner follows the ellipsis."""
    if isinstance(value, str):
        return re.sub(r"…(?=\w)", "…\u2060", value)
    if isinstance(value, (list, tuple)):
        return type(value)(_glue(item) for item in value)
    if isinstance(value, dict):
        return {key: _glue(item) for key, item in value.items()}
    return value


REQUESTS, KEYPAIRS = _glue(REQUESTS), _glue(KEYPAIRS)

# name -> overrides of the Model defaults. The default model is "healthy".
SCENARIOS = {
    "healthy": {},
    "not-published": {"published": False, "backup": None, "passphrase": "today", "inbox": []},
    "requests": {"inbox": [1, 2, 3, 4, 5]},
    "one-request": {"inbox": [1, 3, 4, 5]},
    "usb-missing": {"current": "usb_e", "connected": False, "published": False},
    "offline": {"offline": True},
    "reminders": {"backup": None, "passphrase": "stale"},
    "damaged": {"current": "folder"},
}

# Scenario taken by a route opened directly (fresh session), so that every URL shows something meaningful.
ROUTE_SCENARIOS = {"requests": "requests", "publish": "not-published", "backup": "reminders", "check": "reminders",
                   "wizard": "not-published", "welcome": "not-published", "danger": "reminders"}


class Model:
    """The whole state of one browser session."""

    def __init__(self):
        self.lang = "en"
        self.scenario = None      # None until a /state/<name> URL or a user action fixes it
        self.keyring = copy.deepcopy(KEYRING)
        self.requests = copy.deepcopy(REQUESTS)
        self.current = "device"
        self.connected = True     # False: the USB key of the current authenticator is unplugged
        self.offline = False      # True: the gateway cannot be reached
        self.published = True
        self.backup = ("19 Nov 2026", "19 nov. 2026")   # date of the last export, or None
        self.passphrase = "recent"                     # today | recent | stale (last successful check)
        self.inbox = [3, 4, 5]    # ids of the requests the gateway returns
        self.snoozed = set()      # reminder cards dismissed with "Not now"
        self.fresh = False        # just created: the home greets the new guardian once
        self.gateway_url = GATEWAY_URL
        self.auto_check = True
        self.remind_passphrase = True
        self.wizard = {"where": "device", "name": "Alice Martin", "pp": "", "pp2": "", "hint": "", "promised": False}

    def apply(self, name):
        lang = self.lang
        self.__init__()
        self.lang = lang
        self.scenario = name
        for key, value in SCENARIOS.get(name, {}).items():
            setattr(self, key, copy.deepcopy(value))

    @property
    def auth(self):
        return next(a for a in self.keyring if a["key"] == self.current)

    def listed(self, *statuses):
        return [self.requests[i] for i in self.inbox if self.requests[i]["status"] in statuses]

    @property
    def pending(self):
        return self.listed("pending") if self.published and not self.offline and self.usable else []

    @property
    def usable(self):
        return self.connected and self.auth["state"] == "ready"
