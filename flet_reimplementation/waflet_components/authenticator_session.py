"""GUI-free "session" model of the guardian-first UI (06 §2, §3; design D1).

Holds the current authenticator and its derived states, and the pure functions that the screens call:
startup detection, local/remote state mapping, the throttled and cached remote check, the local update after an
Accept/Reject, and the inline validation of the creation wizard. Everything business-related goes through
`authenticator_services`; nothing here touches Flet.
"""
import logging
import unicodedata
from dataclasses import dataclass, field
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Optional

from .authenticator_services import (
    compute_authenticator_status, get_publication_status, list_revelation_requests, MAX_WA_CHARFIELD_LENGTH,
    PASSPHRASE_MIN_LENGTH, REVELATION_REQUEST_STATUSES, NoGatewaySecretError,
)
from .storage import list_authenticator_locations, LocationType

logger = logging.getLogger(__name__)

RESUME_THROTTLE = timedelta(minutes=5)

# Location kinds as persisted in `[authenticator] current_location` (06 §2.1)
KIND_USER_PROFILE, KIND_CUSTOM, KIND_USB = "user_profile", "custom", "usb"
LOCATION_KINDS = {LocationType.USER_PROFILE: KIND_USER_PROFILE, LocationType.CUSTOM_FOLDER: KIND_CUSTOM,
                  LocationType.USB_DEVICE: KIND_USB}


class LocalState:
    READY = "READY"
    READY_NO_SECRET = "READY_NO_SECRET"
    KEYS_INCOMPLETE = "KEYS_INCOMPLETE"
    CORRUPTED = "CORRUPTED"
    UNAVAILABLE = "UNAVAILABLE"
    NONE = "NONE"  # Valid location, no authenticator in it

    USABLE = (READY, READY_NO_SECRET, KEYS_INCOMPLETE)


class RemoteState:
    CHECKING = "CHECKING"
    NOT_PUBLISHED = "NOT_PUBLISHED"
    PUBLISHED = "PUBLISHED"
    OUT_OF_SYNC = "OUT_OF_SYNC"
    FOREIGN_SECRET = "FOREIGN_SECRET"
    NO_SECRET = "NO_SECRET"
    OFFLINE = "OFFLINE"
    DISABLED = "DISABLED"


# ---------------------------------------------------------------- local state

def map_local_state(status_result: Optional[dict]) -> str:
    """06 §3 local state of a `compute_authenticator_status` result."""
    if not status_result:
        return LocalState.UNAVAILABLE
    status = status_result.get("status")
    if status is True:
        keypairs = status_result.get("keypairs") or []
        if not keypairs or not all(k["private_key_present"] for k in keypairs):  # OI-28, OI-32
            return LocalState.KEYS_INCOMPLETE
        return LocalState.READY if status_result.get("has_secret") else LocalState.READY_NO_SECRET
    if status is False:
        return LocalState.NONE
    if status_result.get("reason") == "invalid_data":  # OI-18
        return LocalState.CORRUPTED
    return LocalState.UNAVAILABLE


def location_kind(location) -> str:
    return LOCATION_KINDS[location["location_type"]]


def keystore_uid_of(status_result) -> Optional[str]:
    metadata = (status_result or {}).get("metadata") or {}
    return str(metadata["keystore_uid"]) if metadata.get("keystore_uid") else None


def probe_location(location) -> dict:
    """Return a copy of `location` with its status (02 §3.3) and local state."""
    status = compute_authenticator_status(location.get("authenticator_dir"))
    return dict(location, kind=location_kind(location), status=status, local_state=map_local_state(status))


def probe_locations(roots, custom_folder, authdevices=None) -> list:
    return [probe_location(location) for location in list_authenticator_locations(roots, custom_folder, authdevices)]


# ---------------------------------------------------------------- startup detection (06 §2.2)

@dataclass
class DetectionResult:
    outcome: str  # "selected" | "several" | "none" | "corrupted" | "unavailable"
    location: Optional[dict] = None  # Probed location for selected / corrupted / unavailable
    candidates: list = field(default_factory=list)  # Probed locations (all of them when a probe ran)
    other_uid_found: bool = False  # The remembered location now holds another authenticator


def unavailable_location(kind, roots=None, custom_folder=None):
    """Placeholder location for a remembered authenticator that cannot be reached."""
    location_type = {v: k for k, v in LOCATION_KINDS.items()}[kind]
    authenticator_dir = None
    if kind == KIND_CUSTOM and custom_folder:
        authenticator_dir = Path(custom_folder) / "authenticator.keystore"
    status = dict(status=None, reason="usb_missing" if kind == KIND_USB else "folder_missing")
    return dict(location_type=location_type, kind=kind, authenticator_dir=authenticator_dir,
                custom_folder=custom_folder or None, status=status, local_state=LocalState.UNAVAILABLE)


def detect_current_authenticator(roots, current_location, current_keystore_uid, custom_folder,
                                 authdevices=None) -> DetectionResult:
    """Find the current authenticator: the remembered one first, else a probe of every candidate.

    A remembered USB key is matched by keystore uid on every connected partition, and never silently replaced.
    A remembered folder with damaged data is reported as such; a remembered custom folder that vanished is
    "unavailable"; a remembered location that became empty falls back to the probe.
    """
    if authdevices is None:
        from .storage import list_usb_authdevices
        authdevices = list_usb_authdevices(roots.platform)
    candidates = probe_locations(roots, custom_folder, authdevices)
    if current_location:
        same_kind = [c for c in candidates if c["kind"] == current_location]
        if current_location == KIND_USB:
            matching = [c for c in same_kind if keystore_uid_of(c["status"]) == current_keystore_uid]
            if matching:
                return DetectionResult("selected", matching[0], candidates)
            return DetectionResult("unavailable", unavailable_location(KIND_USB), candidates)
        remembered = same_kind[0] if same_kind else None
        if current_location == KIND_CUSTOM and (not custom_folder or not Path(custom_folder).is_dir()):
            return DetectionResult("unavailable", unavailable_location(KIND_CUSTOM, roots, custom_folder), candidates)
        if remembered is not None:
            if remembered["local_state"] in LocalState.USABLE:
                other = bool(current_keystore_uid) and keystore_uid_of(remembered["status"]) != current_keystore_uid
                return DetectionResult("selected", remembered, candidates, other_uid_found=other)
            if remembered["local_state"] == LocalState.CORRUPTED:
                return DetectionResult("corrupted", remembered, candidates)
        # Remembered location now empty (or unusable): probe, as if nothing was remembered
    valid = [c for c in candidates if c["local_state"] in LocalState.USABLE]
    if len(valid) == 1:
        return DetectionResult("selected", valid[0], candidates)
    if len(valid) > 1:
        return DetectionResult("several", None, candidates)
    corrupted = [c for c in candidates if c["local_state"] == LocalState.CORRUPTED]
    if corrupted:
        return DetectionResult("corrupted", corrupted[0], candidates)
    return DetectionResult("none", None, candidates)


# ---------------------------------------------------------------- remote check (06 §2.3)

def cache_key(gateway_url, keystore_uid) -> str:
    return "%s|%s" % (gateway_url, keystore_uid)


def utcnow():
    return datetime.now(timezone.utc)


def parse_iso(value) -> Optional[datetime]:
    try:
        return datetime.fromisoformat(value) if value else None
    except (TypeError, ValueError):
        return None


@dataclass
class RemoteCheckResult:
    remote_state: str
    grouped_requests: Optional[dict] = None  # None when the requests were not listed
    pending_count: int = 0
    cache_entry: Optional[dict] = None  # New entry to store; None means "drop the entry"
    keep_cache: bool = False  # True: leave the cache untouched (offline, no secret)
    last_known_state: Optional[str] = None  # For OFFLINE: the state shown greyed
    exceeding_keys: list = field(default_factory=list)
    missing_keys: list = field(default_factory=list)
    error: Optional[BaseException] = None
    checked_at: Optional[datetime] = None
    publication_lookups: int = 0  # For diagnostics/tests


def _is_transport_error(exc):
    from jsonrpc_requests import JSONRPCError
    return isinstance(exc, (JSONRPCError, OSError))


def run_remote_check(authenticator_dir, gateway_proxy, cache_entry=None, manual=False, now=None,
                     previous_state=None) -> RemoteCheckResult:
    """Publication lookup (skipped when cached as published and in sync, unless manual) + request listing.

    Never raises for gateway problems: they map to a remote state. Unexpected errors propagate.
    """
    from wacryptolib.exceptions import AuthenticationError, KeystoreDoesNotExist

    now = now or utcnow()
    status = compute_authenticator_status(authenticator_dir)
    if status.get("status") is not True:
        raise ValueError("No initialized authenticator in %s" % authenticator_dir)
    if not status["has_secret"]:  # OI-17: nothing to ask the gateway
        return RemoteCheckResult(RemoteState.NO_SECRET, keep_cache=True, checked_at=now)

    def _offline(exc):
        last = previous_state if previous_state not in (None, RemoteState.CHECKING, RemoteState.OFFLINE,
                                                        RemoteState.DISABLED) else None
        if last is None and cache_entry is not None:
            last = RemoteState.PUBLISHED if cache_entry.get("published_synced") else RemoteState.NOT_PUBLISHED
        logger.warning("Remote check failed: %r", exc)
        return RemoteCheckResult(RemoteState.OFFLINE, keep_cache=True, last_known_state=last, error=exc,
                                 checked_at=now, pending_count=(cache_entry or {}).get("pending_count", 0))

    def _entry(published_synced, pending_count):
        return dict(published_synced=published_synced, pending_count=pending_count, checked_at=now.isoformat())

    def _listing(remote_state, lookups, exceeding=(), missing=()):
        grouped = list_revelation_requests(authenticator_dir, gateway_proxy)
        pending = len(grouped["PENDING"])
        return RemoteCheckResult(remote_state, grouped, pending, _entry(remote_state == RemoteState.PUBLISHED, pending),
                                 exceeding_keys=list(exceeding), missing_keys=list(missing), checked_at=now,
                                 publication_lookups=lookups)

    try:
        if cache_entry and cache_entry.get("published_synced") and not manual:
            try:
                return _listing(RemoteState.PUBLISHED, 0)
            except KeystoreDoesNotExist:  # Gateway reset, or another server behind the URL: full check
                logger.info("Cached publication of %s is stale, dropping it", authenticator_dir)
        publication = get_publication_status(authenticator_dir, gateway_proxy)
        if publication["remote_status"] == "NOT_PUBLISHED":
            return RemoteCheckResult(RemoteState.NOT_PUBLISHED, dict((s, []) for s in REVELATION_REQUEST_STATUSES),
                                     0, _entry(False, 0), checked_at=now, publication_lookups=1)
        exceeding, missing = publication["exceeding_keys"], publication["missing_keys"]
        state = RemoteState.OUT_OF_SYNC if (exceeding or missing) else RemoteState.PUBLISHED
        return _listing(state, 1, exceeding, missing)
    except AuthenticationError as exc:  # OI-29: the same uid is published with another secret
        return RemoteCheckResult(RemoteState.FOREIGN_SECRET, cache_entry=_entry(False, 0), error=exc, checked_at=now)
    except NoGatewaySecretError:
        return RemoteCheckResult(RemoteState.NO_SECRET, keep_cache=True, checked_at=now)
    except Exception as exc:
        if _is_transport_error(exc):
            return _offline(exc)
        raise


def should_auto_check(last_checked_at, now, trigger, auto_enabled) -> bool:
    """06 §2.3 "When". `trigger`: launch, switch, created, restored, url_change, decision, resume or manual."""
    if trigger == "manual":
        return True
    if not auto_enabled:
        return False
    if trigger == "resume":
        return last_checked_at is None or now - last_checked_at >= RESUME_THROTTLE
    return True


# ---------------------------------------------------------------- session state

class AuthenticatorSession:
    """In-memory state of the current authenticator, shared by the dashboard, the inbox and the badge."""

    def __init__(self):
        self.clear()

    def clear(self):
        self.location = None  # Probed location dict (see probe_location)
        self.remote_state = None
        self.last_known_state = None
        self.grouped_requests = None
        self.pending_count = 0
        self.checked_at = None
        self.exceeding_keys, self.missing_keys = [], []
        self.error = None

    # Local side
    def set_location(self, location):
        self.clear()
        self.location = location

    @property
    def status(self):
        return (self.location or {}).get("status") or {}

    @property
    def local_state(self):
        return (self.location or {}).get("local_state", LocalState.NONE)

    @property
    def is_usable(self):
        return self.location is not None and self.local_state in LocalState.USABLE

    @property
    def authenticator_dir(self):
        return self.status.get("authenticator_dir")

    @property
    def metadata(self):
        return self.status.get("metadata") or {}

    @property
    def keystore_uid(self):
        return keystore_uid_of(self.status)

    @property
    def has_secret(self):
        return bool(self.status.get("has_secret"))

    @property
    def keypairs(self):
        return self.status.get("keypairs") or []

    # Remote side
    def start_check(self):
        if self.remote_state not in (None, RemoteState.CHECKING, RemoteState.OFFLINE, RemoteState.DISABLED):
            self.last_known_state = self.remote_state
        self.remote_state = RemoteState.CHECKING

    def apply_remote_result(self, result: RemoteCheckResult):
        self.remote_state = result.remote_state
        self.error = result.error
        self.checked_at = result.checked_at or self.checked_at
        if result.remote_state == RemoteState.OFFLINE:
            self.last_known_state = result.last_known_state or self.last_known_state
            if self.grouped_requests is None:
                self.pending_count = result.pending_count
            return
        self.last_known_state = None
        self.exceeding_keys, self.missing_keys = result.exceeding_keys, result.missing_keys
        if result.grouped_requests is not None:
            self.grouped_requests = result.grouped_requests
        self.pending_count = result.pending_count

    @property
    def effective_state(self):
        """The state the requests features rely on: the last known one while checking or offline."""
        if self.remote_state in (RemoteState.CHECKING, RemoteState.OFFLINE):
            return self.last_known_state
        return self.remote_state

    @property
    def is_published(self):
        return self.effective_state in (RemoteState.PUBLISHED, RemoteState.OUT_OF_SYNC)

    def apply_decision(self, request_uid, new_status) -> int:
        """D6: move a request out of PENDING at once, return the new pending count."""
        self.grouped_requests = apply_request_decision(self.grouped_requests, request_uid, new_status)
        self.pending_count = len(self.grouped_requests["PENDING"])
        return self.pending_count


def apply_request_decision(grouped, request_uid, new_status) -> dict:
    """Return a new grouped dict where the pending request `request_uid` moved to `new_status`."""
    grouped = {status: list((grouped or {}).get(status, [])) for status in REVELATION_REQUEST_STATUSES}
    for request in grouped["PENDING"]:
        if request["revelation_request_uid"] == request_uid:
            grouped["PENDING"].remove(request)
            moved = dict(request, revelation_request_status=new_status)
            grouped[new_status].insert(0, moved)
            grouped[new_status].sort(key=lambda r: r["created_at"], reverse=True)
            break
    return grouped


def update_cache_after_decision(cache: dict, key: str, pending_count: int, now=None) -> dict:
    cache = dict(cache)
    if key in cache:
        cache[key] = dict(cache[key], pending_count=pending_count)
    return cache


def history_requests(grouped) -> list:
    """ACCEPTED and REJECTED merged, newest first (06 §6.1)."""
    items = list((grouped or {}).get("ACCEPTED", [])) + list((grouped or {}).get("REJECTED", []))
    return sorted(items, key=lambda r: r["created_at"], reverse=True)


# ---------------------------------------------------------------- wizard validation (03 §4.1, 06 §5.1)

def normalize_for_comparison(text) -> str:
    return unicodedata.normalize("NFKC", text or "").casefold()


def validate_owner(owner) -> Optional[str]:
    """Error msgid for the owner field, or None."""
    owner = (owner or "").strip()
    if not owner:
        return "Please enter your name"
    if len(owner) > MAX_WA_CHARFIELD_LENGTH:
        return "100 characters maximum"
    return None


def validate_passphrase_step(passphrase, confirmation, hint) -> dict:
    """Field -> error msgid for the passphrase step; an empty dict means valid. No `¤` back door (OI-10)."""
    errors = {}
    passphrase, confirmation, hint = (passphrase or "").strip(), (confirmation or "").strip(), (hint or "").strip()
    if len(passphrase) < PASSPHRASE_MIN_LENGTH:
        errors["passphrase"] = "Passphrase must be at least 20 characters long."
    elif len(passphrase) > MAX_WA_CHARFIELD_LENGTH:
        errors["passphrase"] = "100 characters maximum"
    if confirmation != passphrase:
        errors["confirmation"] = "The passphrases do not match"
    if not hint:
        errors["hint"] = "Please enter a passphrase hint"
    elif len(hint) > MAX_WA_CHARFIELD_LENGTH:
        errors["hint"] = "100 characters maximum"
    elif passphrase and normalize_for_comparison(passphrase) in normalize_for_comparison(hint):
        errors["hint"] = "The hint must not contain the passphrase"
    return errors
