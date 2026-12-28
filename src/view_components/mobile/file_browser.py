# Navigation Drawer

import flet as ft
from styles.buttons import PopupMenuButton
from view_components.mobile.new_items import new_items
from contexts.contexts import SettingsContext
from styles.text_styles import context_menu_text
from styles.buttons import PopupMenuItem
import math

def TreeViewDrawer(story):
    return ft.NavigationDrawer(
        tile_padding=0,
        adaptive=True,
        controls=[FileBrowser(story)] 
    )

@ft.component
def FileBrowser(story):

    print("FileBrowser")

    def change_sort_method(e: ft.Event[ft.MenuItemButton]):
        sort_method = e.control.data
        settings.__setattr__('rail_sort_method', sort_method)

    settings = ft.use_context(SettingsContext)

    # Button for adding new items
    new_items_button = PopupMenuButton(
        icon=ft.Icons.ADD_CIRCLE_OUTLINE_OUTLINED,
        icon_color=ft.Colors.PRIMARY,
        margin=ft.Margin(top=10),
        items=new_items(story, settings)
    )

    # Sort button for the rail
    sort_button = PopupMenuButton(
        icon=ft.Icons.SORT_OUTLINED,
        icon_color=ft.Colors.PRIMARY,
        margin=ft.Margin(top=10),
        items=[
            context_menu_text("Sort"),
            PopupMenuItem(
                icon=ft.Icon(ft.Icons.SORT_BY_ALPHA_OUTLINED, ft.Colors.PRIMARY), 
                content=ft.Row([ft.Text("Alphabetical"), ft.Icon(ft.Icons.ARROW_RIGHT_ALT, ft.Colors.OUTLINE, 16, rotate=ft.Rotate(math.pi/2))], alignment=ft.MainAxisAlignment.SPACE_BETWEEN, vertical_alignment=ft.CrossAxisAlignment.CENTER), 
                on_click=change_sort_method, data="alphabetical", 
            ),  
            PopupMenuItem(
                icon=ft.Icon(ft.Icons.SORT_BY_ALPHA_OUTLINED, ft.Colors.PRIMARY), 
                content=ft.Row([ft.Text("Alphabetical"), ft.Icon(ft.Icons.ARROW_RIGHT_ALT, ft.Colors.OUTLINE, 16, rotate=ft.Rotate(-math.pi/2))], alignment=ft.MainAxisAlignment.SPACE_BETWEEN, vertical_alignment=ft.CrossAxisAlignment.CENTER), 
                on_click=change_sort_method, data="alphabetical_reversed", 
            ),  
            ft.PopupMenuItem(),
            PopupMenuItem(
                icon=ft.Icon(ft.Icons.COLOR_LENS_OUTLINED, ft.Colors.PRIMARY),
                content=ft.Row([ft.Text("Color"), ft.Icon(ft.Icons.ARROW_RIGHT_ALT, ft.Colors.OUTLINE, 16, rotate=ft.Rotate(math.pi/2))], alignment=ft.MainAxisAlignment.SPACE_BETWEEN, vertical_alignment=ft.CrossAxisAlignment.CENTER), 
                on_click=change_sort_method,  data="color",
            ),
            PopupMenuItem(
                icon=ft.Icon(ft.Icons.COLOR_LENS_OUTLINED, ft.Colors.PRIMARY), 
                content=ft.Row([ft.Text("Color"), ft.Icon(ft.Icons.ARROW_RIGHT_ALT, ft.Colors.OUTLINE, 16, rotate=ft.Rotate(-math.pi/2))], alignment=ft.MainAxisAlignment.SPACE_BETWEEN, vertical_alignment=ft.CrossAxisAlignment.CENTER), 
                on_click=change_sort_method,  data="color_reversed",
            ),
            ft.PopupMenuItem(),
            PopupMenuItem(
                icon=ft.Icon(ft.Icons.UPDATE_OUTLINED, ft.Colors.PRIMARY),
                content=ft.Row([ft.Text("Creation Date"), ft.Icon(ft.Icons.ARROW_RIGHT_ALT, ft.Colors.OUTLINE, 16, rotate=ft.Rotate(math.pi/2))], alignment=ft.MainAxisAlignment.SPACE_BETWEEN, vertical_alignment=ft.CrossAxisAlignment.CENTER), 
                on_click=change_sort_method,  data="creation_date",
            ),
            PopupMenuItem(
                icon=ft.Icon(ft.Icons.UPDATE_OUTLINED, ft.Colors.PRIMARY), 
                content=ft.Row([ft.Text("Creation Date"), ft.Icon(ft.Icons.ARROW_RIGHT_ALT, ft.Colors.OUTLINE, 16, rotate=ft.Rotate(-math.pi/2))], alignment=ft.MainAxisAlignment.SPACE_BETWEEN, vertical_alignment=ft.CrossAxisAlignment.CENTER), 
                on_click=change_sort_method,  data="creation_date_reversed",
            ),
        ]
    )

    header = ft.Row(
        expand=True,
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        controls=[
            ft.IconButton(ft.Icons.CLOSE_OUTLINED, opacity=0, disabled=True),   # Spacer
            new_items_button, 
            sort_button, 
            ft.IconButton(ft.Icons.CLOSE_OUTLINED, ft.Colors.OUTLINE, on_click=lambda: ft.context.page.close_drawer())
        ]
    )

    # Load directory controls here
    return ft.Column(
        expand=True,
        scroll=ft.ScrollMode.ALWAYS,
        spacing=0,
        controls=[
            header,
            ft.Divider(thickness=2)
        ]
    )