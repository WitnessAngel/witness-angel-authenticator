"""Splash (06 §2.2): logo and "Looking for your authenticator…" while detection runs on the worker."""
import flet as ft

from ..app_base import Screen
from ..i18n import tr


class SplashScreen(Screen):
    name = "splash"

    def build(self):
        return ft.Container(expand=True, alignment=ft.Alignment.CENTER, content=ft.Column(
            tight=True, horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=20, controls=[
                ft.Icon(ft.Icons.SHIELD_OUTLINED, size=96, color=ft.Colors.PRIMARY),
                ft.ProgressRing(),
                ft.Text(tr._("Looking for your authenticator…"), theme_style=ft.TextThemeStyle.TITLE_MEDIUM)]))

    def on_enter(self):
        self.app.start_detection(self.app.apply_detection)
