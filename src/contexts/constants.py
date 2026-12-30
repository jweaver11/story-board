import os
import flet as ft

# Set our data path for the app, and our path to our settings file
APP_DATA_PATH = os.getenv("FLET_APP_STORAGE_DATA")

# Set our path for all stories, and our active story
SETTINGS_FILE_PATH = os.path.join(APP_DATA_PATH, "settings.json")
STORIES_DIRECTORY_PATH = os.path.join(APP_DATA_PATH, "stories")
FONTS_DIRECTORY_PATH = os.path.join(APP_DATA_PATH, "fonts")

# Size for stacks with fixed sizes (plot chart and character relationship map)
FIXED_STACK_WIDTH = 5000
FIXED_STACK_HEIGHT = 3000
FIXED_STACK_PADDING = 50
STACK_CUSHION = 25

# Context menu constants
MAX_CONTEXT_MENU_WIDTH = 200
MAX_CONTEXT_MENU_HEIGHT = 400
CONTEXT_MENU_PADDING = 4
CONTEXT_MENU_MAX_HEIGHT = 745   # Max height of a context menu when its expanded and showing all items for new items on the rail.

# Heights of items in the ra
DESKTOP_FILE_ITEM_HEIGHT = 29
MOBILE_FILE_ITEM_HEIGHT = 50

# Minimum width a mobile device must have for certain layouts. Mostly for the sidebars to be included in widget views
MIN_MOBILE_WIDTH = 900

# Paint of edges drawn on canvas for plot chart and connection maps
EDGE_PAINT: dict[str, ft.Paint] = {
    'line': ft.Paint(ft.Colors.ON_SURFACE, stroke_width=3, style="stroke", anti_alias=True, stroke_cap=ft.StrokeCap.ROUND),    # main line
    'highlight': ft.Paint(ft.Colors.with_opacity(0.1, ft.Colors.ON_SURFACE), stroke_width=5, style="stroke", anti_alias=True, blur_image=10, stroke_cap=ft.StrokeCap.ROUND),   # highlight line
    'shadow': ft.Paint(ft.Colors.with_opacity(0.02, ft.Colors.ON_SURFACE), stroke_width=50, style="stroke", anti_alias=True, blur_image=30, stroke_cap=ft.StrokeCap.ROUND),   # shadow line
}

# Map of icon sizes for plot points and locations
ICON_SIZES = {"small": 30, "medium": 65, "large": 100, "beefy": 150, "Small": 30, "Medium": 65, "Large": 100, "Beefy": 150}

# Highlight and unhighlight shadows for stack items
def STACK_ITEM_HIGHLIGHT_SHADOW(color: str, spread_radius: int=5, blur_radius: int=20) -> ft.BoxShadow:
    return ft.BoxShadow(spread_radius, blur_radius, color)
def STACK_ITEM_UNHIGHLIGHT_SHADOW(color: str) -> ft.BoxShadow:
    return ft.BoxShadow(1, 10, color)