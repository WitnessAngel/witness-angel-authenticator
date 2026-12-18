"""Fake, in-memory data of the Readiness board prototype. Nothing here touches the disk, the network,
wacryptolib or the real application: every "operation" only mutates these objects."""
import copy
from dataclasses import dataclass, field

TODAY = "10 Dec 2026"
GATEWAY_URL = "https://api.witnessangel.com/gateway/jsonrpc/"
GATEWAY_HOST = "api.witnessangel.com"
RECHECK_DAYS = 90  # A passphrase verified longer ago than this is "due" again

_lang = "en"


def set_lang(lang):
    global _lang
    _lang = lang


def get_lang():
    return _lang


def T(en, fr=None):
    """Tiny bilingual helper: French where a translation was written, else English."""
    return fr if (_lang == "fr" and fr is not None) else en


_FR_MONTHS = {"Jan": "janv.", "Mar": "mars", "Sep": "sept.", "Oct": "oct.", "Nov": "nov.", "Dec": "déc."}


def D(date):
    """Fake dates are written in English; show them the French way when needed."""
    if _lang != "fr":
        return date
    for en, fr in _FR_MONTHS.items():
        date = date.replace(" %s " % en, " %s " % fr)
    return date


@dataclass
class Recording:
    name: str
    uid_tail: str
    keys: list  # Key labels
    meta: dict


@dataclass
class Request:
    id: str
    description: str
    received: str
    waited: str
    status: str = "PENDING"  # PENDING | ACCEPTED | REJECTED
    answered: str = ""
    uid: str = ""
    requester: str = ""
    response_key: str = ""
    recordings: list = field(default_factory=list)

    @property
    def key_count(self):
        return sum(len(r.keys) for r in self.recordings)


@dataclass
class Keyring:
    key: str
    owner: str
    kind: str  # device | usb | folder
    drive: str = ""  # "E:" for a USB key
    label: str = ""  # Volume label of a USB key
    uid: str = ""
    created: str = ""
    path: str = ""
    hint: str = ""
    keys: int = 3
    connected: bool = True
    last_seen: str = ""
    verified_days: int | None = None  # Days since the passphrase was last proven; None = never
    backup: str = ""  # Date of the last backup, "" = never
    published: bool = False
    offline: bool = False
    checked: str = "2 min ago"
    requests: list = field(default_factory=list)

    @property
    def uid_tail(self):
        return "…" + self.uid[-12:]

    @property
    def initials(self):
        parts = [p for p in self.owner.replace("(", " ").replace(")", " ").split() if p[0].isalpha()]
        return "".join(p[0].upper() for p in parts[:2]) or "?"

    @property
    def place(self):
        if self.kind == "device":
            return T("On this device", "Sur cet appareil")
        if self.kind == "usb":
            return T("USB key {drive}", "Clé USB {drive}").format(drive=self.drive or self.label)
        return T("Folder {path}", "Dossier {path}").format(path=self.path)

    @property
    def pending(self):
        if not self.published or not self.connected:
            return []
        return [r for r in self.requests if r.status == "PENDING"]

    @property
    def answered(self):
        return [r for r in self.requests if r.status != "PENDING"]

    def request(self, request_id):
        return next((r for r in self.requests if r.id == request_id), None)


# ---------------------------------------------------------------- readiness model

STEP_IDS = ("created", "passphrase", "backup", "publish")


def steps(kr):
    """The four readiness steps of a keyring, in the recommended order, each with a state:
    done | due (was done, must be renewed) | next (the one to do now) | later."""
    raw = {
        "created": "done",
        "passphrase": "todo" if kr.verified_days is None else ("due" if kr.verified_days > RECHECK_DAYS else "done"),
        "backup": "done" if kr.backup else "todo",
        "publish": "done" if kr.published else "todo",
    }
    result, next_given = [], False
    for step_id in STEP_IDS:
        state = raw[step_id]
        if state == "todo":
            state = "later" if next_given else "next"
            next_given = True
        result.append({"id": step_id, "state": state, "index": len(result) + 1})
    return result


def score(kr):
    return sum(1 for s in steps(kr) if s["state"] == "done")


def ring_states(kr):
    if not kr.connected:
        return ["off"] * 4
    return [s["state"] for s in steps(kr)]


def focus_queue(kr):
    """Everything that needs the guardian right now for this keyring, most urgent first."""
    if not kr.connected:
        return []
    queue = [("request", r.id) for r in kr.pending]
    ordered = sorted(steps(kr), key=lambda s: {"due": 0, "next": 1, "later": 2, "done": 3}[s["state"]])
    queue += [("step", s["id"]) for s in ordered if s["state"] != "done"]
    return queue


def todo_count(kr):
    return sum(1 for kind, _ in focus_queue(kr) if kind == "step")


# ---------------------------------------------------------------- fake content

def _requests():
    key_a, key_b, key_c = "RSA_OAEP …5b3b767dc3f2a06d", "RSA_OAEP …8b03bffbdf7ff1d8", "RSA_OAEP …0464b9af4f6bfc42"
    return [
        Request(
            id="1", status="PENDING", received="8 Dec 2026, 09:41", waited="2 days",
            description="Burglary of 14 November, police report no. 2026/118-B. Please unlock the hallway "
                        "camera recordings of that night.",
            uid="0f6a1c3e-91d4-7b02-a6f0-3d2c9e51b7aa", requester="…c1d27f3a91c2",
            response_key="RSA_OAEP …e73ef2775b3b",
            recordings=[
                Recording("20261114_221500_hallway_cam.mp4.crypt", "…4be2a8d0c613", [key_a, key_b],
                          {"Camera": "Hallway", "Started": "14 Nov 2026, 22:15", "Duration": "60 min"}),
                Recording("20261114_231500_hallway_cam.mp4.crypt", "…9c07f1e5a244", [key_a],
                          {"Camera": "Hallway", "Started": "14 Nov 2026, 23:15", "Duration": "60 min"}),
            ]),
        Request(
            id="2", status="PENDING", received="9 Dec 2026, 18:02", waited="18 hours",
            description="Insurance claim AXA no. FR-88213: water damage in the shop during the night of 2 December.",
            uid="0f6b77a0-22c8-41de-9b15-7a0e4d6c8f31", requester="…5e0b8a44d9f0",
            response_key="RSA_OAEP …1a2ccf09d3e8",
            recordings=[
                Recording("20261202_030000_shop_cam.mp4.crypt", "…d81f30c7a5e2", [key_c],
                          {"Camera": "Shop", "Started": "2 Dec 2026, 03:00", "Duration": "60 min"}),
            ]),
        Request(
            id="3", status="ACCEPTED", received="11 Oct 2026, 14:20", waited="", answered="12 Oct 2026",
            description="Judicial request no. 42: harassment case, stairwell camera, 3 to 5 October.",
            uid="0f4c9e12-6a7b-4f3d-8e21-5c9d0b7a1e66", requester="…a7730be219c4",
            response_key="RSA_OAEP …77c0a91e4d52",
            recordings=[
                Recording("20261003_180000_stairwell_cam.mp4.crypt", "…77083ebd5268", [key_a],
                          {"Camera": "Stairwell", "Started": "3 Oct 2026, 18:00", "Duration": "60 min"}),
                Recording("20261004_180000_stairwell_cam.mp4.crypt", "…f2b037232614", [key_b],
                          {"Camera": "Stairwell", "Started": "4 Oct 2026, 18:00", "Duration": "60 min"}),
            ]),
        Request(
            id="4", status="REJECTED", received="28 Sep 2026, 10:05", waited="", answered="29 Sep 2026",
            description="Test request from the recorder demo, please ignore.",
            uid="0f3e51d7-0b2a-4c68-9d4f-1e7a3c5b9d20", requester="…09bb41c7e3d8",
            response_key="RSA_OAEP …c4410d7be6a9",
            recordings=[
                Recording("20260928_090000_demo_cam.mp4.crypt", "…3aa91c05e7f4", [key_a],
                          {"Camera": "Demo", "Started": "28 Sep 2026, 09:00", "Duration": "10 min"}),
            ]),
    ]


def _device(**changes):
    keyring = Keyring(
        key="device", owner="Alice Martin", kind="device", uid="0f1a7c52-3d9e-4b6a-8c1f-ebaf11a92f8e",
        created="2 Mar 2026", path="~/.witnessangel/internal_authenticator",
        hint="The summer we drove to Lisbon", verified_days=12, backup="2 Mar 2026", published=True,
        requests=[r for r in _requests() if r.status != "PENDING"])
    for name, value in changes.items():
        setattr(keyring, name, value)
    return keyring


def _usb_work(**changes):
    keyring = Keyring(
        key="usb-e", owner="Alice Martin (work)", kind="usb", drive="E:", label="WA-KEY",
        uid="0f2b90e4-77a1-4d3c-b5e8-06d2f41bc841", created="21 Nov 2026", path="E:\\authenticator",
        hint="Office plant + street of the first shop", verified_days=19, backup="", published=False)
    for name, value in changes.items():
        setattr(keyring, name, value)
    return keyring


def _usb_safe(**changes):
    keyring = Keyring(
        key="usb-safe", owner="Martin family", kind="usb", drive="", label="SAFE-BOX",
        uid="0e9d44b1-5c02-4e7f-a931-c70be5d2a9f3", created="14 Jan 2025", path="F:\\authenticator",
        hint="Grandma's recipe, second line", verified_days=40, backup="14 Jan 2025", published=True,
        connected=False, last_seen="18 Nov 2026")
    for name, value in changes.items():
        setattr(keyring, name, value)
    return keyring


PRESETS = {
    # name: (keyrings factory, current key)
    "ready": lambda: ([_device(), _usb_work(), _usb_safe()], "device"),
    "not-published": lambda: ([_device(published=False, backup="2 Mar 2026", requests=[]), _usb_work(), _usb_safe()],
                              "device"),
    "requests": lambda: ([_device(requests=_requests()), _usb_work(), _usb_safe()], "device"),
    "recheck": lambda: ([_device(verified_days=97), _usb_work(), _usb_safe()], "device"),
    "new": lambda: ([_device(created=TODAY, verified_days=None, backup="", published=False, requests=[])], "device"),
    "usb-missing": lambda: ([_device(), _usb_work(), _usb_safe()], "usb-safe"),
    "usb": lambda: ([_device(), _usb_work(), _usb_safe()], "usb-e"),
    "offline": lambda: ([_device(offline=True, checked="2 hours ago"), _usb_work(), _usb_safe()], "device"),
    "empty": lambda: ([], None),
}


class Session:
    """State of one browser tab."""

    def __init__(self):
        self.lang = "en"
        self.applied_route = None
        self.toast = None
        self.generating = False
        self.wizard = {"where": "device", "name": "", "hint": ""}
        self.settings = {"gateway": GATEWAY_URL, "auto_check": True, "recheck": "90", "gateway_test": ""}
        self.load("ready")

    def load(self, preset):
        self.keyrings, self.current_key = PRESETS.get(preset, PRESETS["ready"])()
        self.keyrings = copy.deepcopy(self.keyrings)

    @property
    def current(self):
        return next((k for k in self.keyrings if k.key == self.current_key), None)

    def keyring(self, key):
        return next((k for k in self.keyrings if k.key == key), None)

    def parse_route(self, route):
        """`/fr/state/<preset>/<screen>/…`: optional language and preset prefixes, then the screen path.
        The prefixes are applied once per navigation, so that a re-render of the same route keeps the
        changes made by clicking."""
        segments = [s for s in (route or "/").split("?")[0].strip("/").split("/") if s]
        fresh = route != self.applied_route
        if segments and segments[0] in ("fr", "en"):
            if fresh:
                self.lang = segments[0]
            segments = segments[1:]
        if len(segments) >= 2 and segments[0] == "state":
            if fresh:
                self.load(segments[1])
            segments = segments[2:]
        self.applied_route = route
        return segments
