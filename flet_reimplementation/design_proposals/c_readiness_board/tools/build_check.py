"""Build every route of the prototype on a stub page, in the three layouts, to catch Python errors
without starting a server. Usage: python tools/build_check.py"""
import os
import sys
import traceback

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import app as proto  # noqa: E402
from shots import ROUTES_TO_CHECK  # noqa: E402


class StubPage:
    def __init__(self, width):
        self.width, self.height, self.route, self.controls = width, 800, "/", []

    def add(self, *controls):
        self.controls.extend(controls)

    def run_task(self, *args, **kwargs):
        pass

    def show_dialog(self, dialog):
        pass

    def update(self, *args):
        pass


failures = 0
for width in (400, 800, 1280):
    for route in ROUTES_TO_CHECK:
        page = StubPage(width)
        page.route = route
        try:
            proto.App(page).render()
            assert page.controls, "nothing rendered"
        except Exception:
            failures += 1
            print("FAILED", width, route)
            traceback.print_exc()
print("checked %d routes x 3 widths, %d failure(s)" % (len(ROUTES_TO_CHECK), failures))
sys.exit(1 if failures else 0)
