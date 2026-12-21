'''
The main file to run the application.
Initializes the app, settings, page data, and renders our UI onto the page
'''

import flet as ft
from pathlib import Path
from models.app import App, AppView
import traceback

from flet.components.component import Component

#logging.basicConfig(level=logging.INFO)

_orig_update = Component.update
_orig_before_update = Component.before_update

def _traced(orig):
    def wrapper(self):
        try:
            orig(self)
        except Exception:
            fn = getattr(self, "fn", None)
            name = f"{fn.__module__}.{fn.__qualname__}" if fn else "?"
            print(f"\n--- Component render crashed in: {name} ---")
            traceback.print_exc()
            raise
    return wrapper

Component.update = _traced(_orig_update)
Component.before_update = _traced(_orig_before_update)

def main(page: ft.Page):
    page.render_views(AppView)
    

# Runs the app
if __name__ == "__main__":
    ft.run(main)