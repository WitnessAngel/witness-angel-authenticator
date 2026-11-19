"""Texts and small widgets shared by the guardian-first screens (06 §3, §5, §8), plus the 1.5 formatting
functions that the new screens still use (information text, Check result, publication report)."""
import flet as ft
from jsonrpc_requests import JSONRPCError
from wacryptolib.exceptions import KeystoreDoesNotExist, AuthenticationError

from ..authenticator_services import ServiceError
from ..authenticator_session import RemoteState, LocalState, KIND_USER_PROFILE, KIND_CUSTOM, keystore_uid_of
from ..formatting import (
    COLON, format_keypair_label, format_utc_datetime_label, format_path_for_display, indent_text,
    convert_bytes_to_human_representation, shorten_uid,
)
from ..i18n import tr
from ..storage import LocationType

GATEWAY_ERROR_MSGID = "Error querying gateway server, please check its url and your connectivity"
FOREIGN_SECRET_MSGID = "This authenticator ID is already published with another secret"
NO_SECRET_MSGID = "This authenticator has no gateway secret and cannot be published or receive requests"

INVALID_REASON_MESSAGES = {  # 02 §3.3 texts of an invalid location
    "parent_missing": "Selected folder is invalid!",
    "parent_not_writable": "Beware, parent folder is NOT writable!",
    "not_a_folder": "Beware, this is not a folder!",
    "folder_not_writable": "Beware, this folder is NOT writable!",
}

REMOTE_CHIPS = {  # state -> (label msgid, icon, colour role); never colour alone (06 §8)
    RemoteState.CHECKING: ("Checking…", ft.Icons.HOURGLASS_EMPTY, "neutral"),
    RemoteState.NOT_PUBLISHED: ("Not published", ft.Icons.CLOUD_OFF_OUTLINED, "warning"),
    RemoteState.PUBLISHED: ("Published", ft.Icons.CLOUD_DONE_OUTLINED, "success"),
    RemoteState.OUT_OF_SYNC: ("Out of sync", ft.Icons.SYNC_PROBLEM, "error"),
    RemoteState.FOREIGN_SECRET: ("Published with another secret", ft.Icons.GPP_BAD_OUTLINED, "error"),
    RemoteState.NO_SECRET: ("Cannot be published", ft.Icons.BLOCK, "neutral"),
    RemoteState.OFFLINE: ("Offline", ft.Icons.WIFI_OFF, "neutral"),
    RemoteState.DISABLED: ("Automatic check off", ft.Icons.PAUSE_CIRCLE_OUTLINE, "neutral"),
}
CHIP_COLORS = {  # (background, foreground): 4.5:1 contrast in both themes through the scheme roles
    "neutral": (ft.Colors.SURFACE_CONTAINER_HIGHEST, ft.Colors.ON_SURFACE),
    "warning": (ft.Colors.AMBER_100, ft.Colors.BLACK),
    "success": (ft.Colors.GREEN_100, ft.Colors.BLACK),
    "error": (ft.Colors.ERROR_CONTAINER, ft.Colors.ON_ERROR_CONTAINER),
}
REQUEST_STATUS_LABELS = {"PENDING": "Pending", "ACCEPTED": "Accepted", "REJECTED": "Rejected"}
SYMKEY_STATUS_LABELS = {"PENDING": "Pending", "DECRYPTED": "Decrypted", "PRIVATE_KEY_MISSING": "Private key missing",
                        "CORRUPTED": "Corrupted", "METADATA_MISMATCH": "Metadata mismatch"}


# ---------------------------------------------------------------- error mapping

def gateway_error_msgid(exc):
    """Human msgid for an expected gateway/service failure, else None (02 §6.1 + OI-29)."""
    if isinstance(exc, KeystoreDoesNotExist):
        return "Authenticator does not exist in remote registry"
    if isinstance(exc, AuthenticationError):
        return "The keystore secret of authenticator is not valid"
    if isinstance(exc, (JSONRPCError, OSError)):
        return GATEWAY_ERROR_MSGID
    if isinstance(exc, ServiceError):
        return exc.msgid
    return None


map_listing_error = gateway_error_msgid  # 1.5 name, kept for the service tests


# ---------------------------------------------------------------- locations

def location_chip_text(app, location):
    """06 §5.2 location chip: On this device / USB key {drive} / Folder {path}."""
    kind = location.get("kind")
    if kind == KIND_USER_PROFILE:
        return tr._("On this device")
    if kind == KIND_CUSTOM:
        roots = app.storage_roots
        return tr.f("Folder {path}", path=format_path_for_display(location.get("custom_folder") or "", roots.home_dir,
                                                                  roots.external_app_root_prefix))
    device = location.get("authdevice")
    return tr.f("USB key {drive}", drive=device["partition_mountpoint"]) if device else tr._("USB key")


def format_location_texts(location):
    """(primary, secondary) texts of a location row (02 §3.2)."""
    kind = location["location_type"]
    if kind == LocationType.USER_PROFILE:
        return tr._("On this device"), tr._("Stored in the app's private storage")
    if kind == LocationType.CUSTOM_FOLDER:
        folder = location.get("custom_folder")
        return tr._("Custom location"), (format_path_for_display(folder) if folder else tr._("Please select a folder"))
    device = location["authdevice"]
    return (tr.f("Drive {drive} ({label})", drive=device["partition_mountpoint"],
                 label=device["partition_label"] or tr._("no name")),
            tr.f("Size: {size}, Filesystem: {filesystem}",
                 size=convert_bytes_to_human_representation(device["filesystem_size"]),
                 filesystem=str(device["filesystem_format"]).upper()))


def location_icon(location):
    return {LocationType.USER_PROFILE: ft.Icons.PHONE_ANDROID, LocationType.CUSTOM_FOLDER: ft.Icons.FOLDER_OUTLINED,
            LocationType.USB_DEVICE: ft.Icons.USB}[location["location_type"]]


def probe_summary(location):
    """What a probe found (06 §5.1 existing path, §5.3): owner and ID, Empty, Damaged data, or the 1.5 reason."""
    state = location.get("local_state")
    status = location.get("status") or {}
    if state in LocalState.USABLE:
        owner = (status.get("metadata") or {}).get("keystore_owner") or tr._("Unknown")
        return tr.f("{owner} — ID {uid}", owner=owner, uid=shorten_uid(keystore_uid_of(status)))
    if state == LocalState.NONE:
        return tr._("Empty")
    if state == LocalState.CORRUPTED:
        return tr._("Damaged data")
    reason = status.get("reason")
    if reason == "no_location":
        return tr._("Please select a folder")
    return tr._(INVALID_REASON_MESSAGES.get(reason, "Selected folder is invalid!"))


# ---------------------------------------------------------------- widgets

def chip(label, icon, role="neutral", greyed=False, progress=False):
    bg, fg = CHIP_COLORS[role]
    leading = ft.ProgressRing(width=14, height=14, stroke_width=2) if progress else ft.Icon(icon, size=16, color=fg)
    return ft.Container(
        content=ft.Row([leading, ft.Text(label, color=fg, size=13, weight=ft.FontWeight.W_500)], tight=True, spacing=6),
        bgcolor=bg, border_radius=16, padding=ft.Padding.symmetric(horizontal=10, vertical=4),
        opacity=0.5 if greyed else 1.0)


def remote_state_chip(state, greyed=False):
    label, icon, role = REMOTE_CHIPS[state]
    return chip(tr._(label), icon, role, greyed=greyed, progress=state == RemoteState.CHECKING)


def request_status_chip(status):
    role = {"ACCEPTED": "success", "REJECTED": "error"}.get(status, "warning")
    icon = {"ACCEPTED": ft.Icons.CHECK, "REJECTED": ft.Icons.CLOSE}.get(status, ft.Icons.SCHEDULE)
    return chip(tr._(REQUEST_STATUS_LABELS.get(status, status)), icon, role)


def card(*controls, title=None, padding=16, on_click=None, key=None):
    items = ([ft.Text(title, theme_style=ft.TextThemeStyle.TITLE_MEDIUM)] if title else []) + list(controls)
    return ft.Card(key=key, content=ft.Container(padding=padding, on_click=on_click,
                                                 content=ft.Column(items, spacing=10, tight=True)))


def banner(message, actions=(), role="error"):
    bg, fg = CHIP_COLORS[role]
    return ft.Container(bgcolor=bg, border_radius=8, padding=12, content=ft.Row(
        [ft.Icon(ft.Icons.ERROR_OUTLINE if role == "error" else ft.Icons.INFO_OUTLINE, color=fg),
         ft.Text(message, color=fg, expand=True), *actions], vertical_alignment=ft.CrossAxisAlignment.CENTER))


def muted(text, **kwargs):
    return ft.Text(text, color=ft.Colors.ON_SURFACE_VARIANT, size=13, **kwargs)


def key_value_rows(items):
    """Plain key/value list (instead of a raw dict, 06 §6.2)."""
    return ft.Column(spacing=2, controls=[
        ft.Row([ft.Text(str(k), weight=ft.FontWeight.W_500, size=13),
                ft.Text(str(v), size=13, selectable=True, expand=True)], vertical_alignment=ft.CrossAxisAlignment.START)
        for k, v in items])


# ---------------------------------------------------------------- 1.5 texts still used

def format_authenticator_info(status_result, display_path=format_path_for_display):
    """Information text of 02 §3.3 (shown in Technical details)."""
    reason = status_result["reason"]
    if reason == "no_location":
        return tr._("Please select an authenticator folder")
    authenticator_dir = status_result["authenticator_dir"]
    if reason == "invalid_data":
        return tr.f("Invalid authenticator data in {path}", path=authenticator_dir)  # Raw path, as in 1.5
    path_line = tr._("Path") + COLON() + display_path(authenticator_dir)
    if reason in INVALID_REASON_MESSAGES:
        return path_line + "\n\n" + tr._(INVALID_REASON_MESSAGES[reason])
    if reason == "not_initialized":
        return path_line
    metadata = status_result["metadata"]
    created = metadata.get("keystore_creation_datetime")
    keypairs = "\n".join(format_keypair_label(k["key_algo"], k["keychain_uid"], k["private_key_present"])
                         for k in status_result["keypairs"])
    lines = [
        path_line, "",
        tr._("User") + COLON() + metadata["keystore_owner"],
        tr._("Password hint") + COLON() + metadata.get("keystore_passphrase_hint", ""),  # OI-17
        tr._("Creation date") + COLON() + (format_utc_datetime_label(created, show_time=True) if created
                                           else tr._("Unknown")),  # OI-51
        tr._("ID") + COLON() + str(metadata["keystore_uid"]), "",
        tr._("Keypairs") + COLON().rstrip() + "\n" + indent_text(keypairs),
    ]
    text = "\n".join(lines)
    if not status_result["has_secret"]:
        text += "\n\n" + tr._(NO_SECRET_MSGID)
    return text


def format_check_result(result):
    """(title, text) of a Check result (02 §3.7), used inline in the Check sheet."""
    if result["success"]:
        return (tr.f("Checkup result: {result}", result=tr._("Success")),
                tr.f("Keypairs successfully tested: {count}", count=result["keypair_count"]))
    return (tr.f("Checkup result: {result}", result=tr._("Failure")),
            tr.f("Keypairs tested: {keypair_count}\nMissing private keys: {missing_private_keys}\n"
                 "Wrong passphrase for keys:  {undecodable_private_keys}",
                 keypair_count=result["keypair_count"],
                 missing_private_keys=", ".join(format_keypair_label(*k) for k in result["missing_private_keys"]) or "-",
                 undecodable_private_keys=", ".join(format_keypair_label(*k) for k in result["undecodable_private_keys"]) or "-"))


def format_key_list(items):
    """OI-33: plain comma-separated key tails."""
    return ", ".join(shorten_uid(uid) for uid, _algo in items) or "-"


def format_publication_report(status, display_path, gateway_url):
    """Synchronization report of 02 §5.2 (OI-33: plain comma-separated key lists)."""
    metadata = status["metadata"]
    published = status["remote_status"] == "PUBLISHED"
    inconsistent = bool(status["exceeding_keys"] or status["missing_keys"])
    if not published:
        message = tr._("The local authenticator does not exist in the remote repository.")
    elif inconsistent:
        message = tr._("An inconsistency has been detected between the local and remote authenticator.")
    else:
        message = tr._("The remote authenticator is up to date.")
    lines = [
        tr._("Authenticator path") + COLON() + display_path(status["authenticator_dir"]),
        tr._("User") + COLON() + metadata["keystore_owner"],
        tr._("ID") + COLON() + str(metadata["keystore_uid"]),
        "",
        tr._("Gateway") + COLON() + gateway_url,
        tr._("Remote status") + COLON() + (tr._("PUBLISHED") if published else tr._("NOT PUBLISHED")),
        tr._("Message") + COLON() + message,
    ]
    if published and inconsistent:
        lines += ["", tr._("Error details") + COLON().rstrip(), indent_text("\n".join([
            tr._("Exceeding key(s) in remote") + COLON() + format_key_list(status["exceeding_keys"]),
            tr._("Missing key(s) in remote") + COLON() + format_key_list(status["missing_keys"]),
        ]))]
    return "\n".join(lines)


def out_of_sync_details(exceeding, missing):
    return "\n".join([tr._("Exceeding key(s) in remote") + COLON() + format_key_list(exceeding),
                      tr._("Missing key(s) in remote") + COLON() + format_key_list(missing)])
