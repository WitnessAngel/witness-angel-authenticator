"""Build every route of the prototype on a stub page, at both widths: catches API mistakes without a browser.

Usage: <python> tools/smoke.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import app as proto  # noqa: E402
from shots import SHOTS  # noqa: E402


class StubPage:
    def __init__(self, route, width):
        self.route, self.width, self.views, self.tasks = route, width, [], []

    def update(self):
        pass

    def run_task(self, handler, *args):
        self.tasks.append((handler, args))

    def show_dialog(self, dialog):
        pass


def main():
    failures = 0
    extra = ["/", "/filter/security", "/filter/publication", "/publish", "/check/wrong", "/settings/tested", "/switch/startup",
             "/fr/night/help", "/state/not-published/publish", "/state/healthy/requests", "/palette/zzz"]
    routes = sorted({route for _name, route, _widths in SHOTS} | set(extra))
    for route in routes:
        for width in (400, 1280):
            page = StubPage(route, width)
            journal = proto.JournalApp(page)
            journal.start()
            root = journal.view.controls[0].content
            if isinstance(root, proto.ft.Container) and isinstance(root.content, proto.ft.Text) and route in (root.content.value or ""):
                failures += 1
                print("FAILED", route, width, root.content.value)
    print("%d routes x 2 widths built, %d failures" % (len(routes), failures))
    return failures


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
