import flet as ft
from styles.tooltip import Tooltip
from contexts.constants import MAX_CONTEXT_MENU_WIDTH, MAX_CONTEXT_MENU_HEIGHT, CONTEXT_MENU_PADDING


# Styling for our menu option buttons
class MenuItemButton(ft.MenuItemButton):

    # Constructor
    def __init__(self, *args, **kwargs):
        
        # Pass in our styling to the parent
        super().__init__(
            *args,
            **kwargs,
            height=30,
            style=ft.ButtonStyle(
                padding=ft.Padding.symmetric(vertical=6, horizontal=6), 
                shape=ft.RoundedRectangleBorder(radius=4),
                mouse_cursor=ft.MouseCursor.CLICK,
                text_style=ft.TextStyle(overflow=ft.TextOverflow.ELLIPSIS),
            ),
            clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
            tooltip=Tooltip(kwargs.get('tooltip', None)) if isinstance(kwargs.get('tooltip', None), str) else kwargs.get('tooltip', None),
        )

# For dividers between items
class MenuDivider(ft.Divider):
    def __init__(self, *args, **kwargs):
        super().__init__(
            *args,
            **kwargs,
            height=22,
            thickness=2,
        )

# Popupmenubuttons for the context menu
class MenuPopupMenuButton(ft.PopupMenuButton):
    def __init__(self, *args, **kwargs):
        super().__init__(
            *args,
            **kwargs,
            style=ft.ButtonStyle(
                padding=ft.Padding.symmetric(vertical=6, horizontal=6), 
                shape=ft.RoundedRectangleBorder(radius=4),
                mouse_cursor=ft.MouseCursor.CLICK,
                text_style=ft.TextStyle(overflow=ft.TextOverflow.ELLIPSIS),
            ),
            clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
            popup_animation_style=ft.AnimationStyle.no_animation(),
            menu_padding = ft.Padding.symmetric(vertical=6, horizontal=6), 
            menu_position=ft.PopupMenuPosition.OVER,
        )

   