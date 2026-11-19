"""Witness Angel Authenticator, Flet edition: app class, persisted preferences, screen registration."""
import json
import logging
from pathlib import Path
from urllib.parse import urlparse

from waflet_components.app_base import WaFletApp, run_app
from waflet_components.authenticator_controller import AuthenticatorControllerMixin
from waflet_components.authenticator_services import get_gateway_proxy
from waflet_components.i18n import detect_language, SUPPORTED_LANGUAGES
from waflet_components.screens.danger_zone import DangerZoneScreen
from waflet_components.screens.help import HelpScreen
from waflet_components.screens.request_detail import RequestDetailScreen
from waflet_components.screens.settings import SettingsScreen
from waflet_components.screens.shell import ShellScreen
from waflet_components.screens.splash import SplashScreen
from waflet_components.screens.technical_details import TechnicalDetailsScreen
from waflet_components.screens.wizard import WizardScreen
from waflet_components.storage import migrate_custom_dir

from . import PROGRAM_VERSION, locale_fr

logger = logging.getLogger(__name__)


class WaAuthenticatorApp(AuthenticatorControllerMixin, WaFletApp):
    title = "Witness Angel - Authenticator"  # Never translated
    config_filename = "wakeygen_config.ini"  # Historical name, same keys as 1.5 plus those of 06 §2.1
    config_defaults_path = Path(__file__).parent / "config_defaults.ini"
    app_catalogs = [locale_fr.CATALOG]
    program_version = PROGRAM_VERSION
    screen_classes = [SplashScreen, ShellScreen, WizardScreen, RequestDetailScreen, SettingsScreen,
                      TechnicalDetailsScreen, DangerZoneScreen, HelpScreen]
    home_screen = SplashScreen.name

    def __init__(self, page, storage_roots=None):
        super().__init__(page, storage_roots)
        self.init_session()

    def on_start(self):
        stored = self.config.get("authenticator", "custom_authenticator_dir")
        migrated = migrate_custom_dir(stored, self.storage_roots)
        if migrated != stored:
            self.config.set("authenticator", "custom_authenticator_dir", migrated)

    def initial_language(self):
        return self.language or detect_language()  # A persisted choice wins (06 §2.1, OI-25 now persisted)

    def on_language_switched(self, lang):
        self.language = lang

    # ------------------------------------------------------------ persisted preferences (D2)

    @property
    def custom_folder(self):
        value = self.config.get("authenticator", "custom_authenticator_dir")
        return str(Path(value).absolute()) if value else ""  # Empty is "none", never the cwd

    @custom_folder.setter
    def custom_folder(self, value):
        self.config.set("authenticator", "custom_authenticator_dir", value or "")  # Persisted immediately

    @property
    def current_location(self):
        value = self.config.get("authenticator", "current_location")
        return value if value in ("user_profile", "custom", "usb") else ""

    @current_location.setter
    def current_location(self, value):
        self.config.set("authenticator", "current_location", value or "")

    @property
    def current_keystore_uid(self):
        return self.config.get("authenticator", "current_keystore_uid")

    @current_keystore_uid.setter
    def current_keystore_uid(self, value):
        self.config.set("authenticator", "current_keystore_uid", str(value) if value else "")

    @property
    def language(self):
        value = self.config.get("app", "language")
        return value if value in SUPPORTED_LANGUAGES else ""

    @language.setter
    def language(self, value):
        self.config.set("app", "language", value or "")

    @property
    def auto_status_check(self):
        return self.config.get("network", "auto_status_check", fallback="1").strip() != "0"

    @auto_status_check.setter
    def auto_status_check(self, value):
        self.config.set("network", "auto_status_check", "1" if value else "0")

    def _get_json_map(self, section, key):
        raw = self.config.get(section, key)
        try:
            value = json.loads(raw) if raw else {}
        except ValueError:
            logger.warning("Ignoring invalid JSON in [%s] %s", section, key)  # A cache: dropping it is safe
            return {}
        return value if isinstance(value, dict) else {}

    @property
    def status_cache(self):
        return self._get_json_map("network", "status_cache")

    @status_cache.setter
    def status_cache(self, value):
        self.config.set("network", "status_cache", json.dumps(value, sort_keys=True) if value else "")

    @property
    def last_backup(self):
        return self._get_json_map("authenticator", "last_backup")

    @last_backup.setter
    def last_backup(self, value):
        self.config.set("authenticator", "last_backup", json.dumps(value, sort_keys=True) if value else "")

    @property
    def gateway_url(self):
        return self.config.get("network", "wagateway_url")  # Read at every call: changes apply at once

    @gateway_url.setter
    def gateway_url(self, value):
        self.config.set("network", "wagateway_url", value)

    def get_gateway_proxy(self, url=None):
        return get_gateway_proxy(url or self.gateway_url)  # New proxy per operation, like 1.5

    def validate_gateway_url(self, value):
        """OI-47: https with a host, else an error msgid."""
        parsed = urlparse(value or "")
        if parsed.scheme != "https" or not parsed.netloc:
            return "The gateway URL must start with https://"
        return None


def main(**run_kwargs):
    return run_app(WaAuthenticatorApp, **run_kwargs)
