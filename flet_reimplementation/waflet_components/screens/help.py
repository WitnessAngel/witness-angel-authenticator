"""Help page (06 §7): the 02 help paragraphs regrouped by topic, plus a short glossary."""
import flet as ft

from ..app_base import Screen
from ..i18n import tr
from ..widgets import top_bar

HELP_TOPICS = [
    ("Your authenticator", [
        "On this page, you can manage your authenticators, which are actually digital keychains identified by unique IDs.",
        "These keychains contain both public keys, which can be freely shared, and their corresponding private keys, protected by passphrases, which must be kept hidden.",
        "Authenticators can be stored in your user profile or in a custom folder, especially at the root of removable devices.",
        "You can initialize new authenticators from scratch, import/export them from/to ZIP archives, or check their integrity by providing their passphrases.",
        "Note that if you destroy an authenticator, or lose its passphrase, the WitnessAngel recordings which used it as a trusted third party might not be decryptable anymore.",
    ]),
    ("Creating an authenticator", [
        "To proceed, you have to input your user name or pseudo, a long passphrase (e.g. consisting of 4 different words), and a public hint to help your remember your passphrase later.",
        "You should keep your passphrase somewhere safe (in a digital password manager, on a paper in a vault...), because if you forget any of its aspects (upper/lower case, accents, spaces...), there is no way to recover it.",
    ]),
    ("Publishing", [
        "This page allows to publish the PUBLIC part of an authenticator to a remote Witness Angel Gateway, so that other users may import it to secure their recordings.",
        "For now, a published authenticator can't be modified or deleted.",
        "In case of incoherences between the keys locally and remotely stored, these errors are displayed here.",
    ]),
    ("Authorization requests", [
        "This page summarizes the authorization requests that have been sent to the selected authenticator, by people wishing to decrypt some of their containers.",
        "These requests can be freely rejected. Else, to accept them, you must input your passphrase, which will be used to load your private keys and generate authorization tokens for the requester.",
        "For now, it is not possible to change the status of a request which has been accepted or rejected.",
    ]),
]
GLOSSARY = [
    ("Authenticator", "Your digital keychain: public keys that can be shared, and private keys protected by your passphrase."),
    ("Key Guardian", "A trusted person whose approval is needed to decrypt some recordings."),
    ("Gateway", "The Witness Angel server where authenticators are published and requests are exchanged."),
    ("Request", "A demand, sent by someone who wants to decrypt recordings, that you can approve or reject."),
]


class HelpScreen(Screen):
    name = "help"
    parent_screen = "shell"

    def build(self):
        controls = []
        for topic, paragraphs in HELP_TOPICS:
            controls.append(ft.Text(tr._(topic), theme_style=ft.TextThemeStyle.TITLE_MEDIUM))
            controls += [ft.Text(tr._(p), selectable=True) for p in paragraphs]
        controls.append(ft.Text(tr._("Glossary"), theme_style=ft.TextThemeStyle.TITLE_MEDIUM))
        for term, definition in GLOSSARY:
            controls.append(ft.Text(spans=[ft.TextSpan(tr._(term) + tr._(": "), style=ft.TextStyle(weight=ft.FontWeight.BOLD)),
                                           ft.TextSpan(tr._(definition))], selectable=True))
        return ft.ListView(expand=True, padding=8, spacing=10, controls=controls)

    def build_appbar(self):
        return top_bar(self.app, tr._("Help"), back=True)
