# Navigation Drawer

import flet as ft
from styles.buttons import PopupMenuButton
from view_components.mobile.mobile_new_items import mobile_new_items
from contexts.contexts import SettingsContext
from styles.text_styles import context_menu_text
from styles.buttons import PopupMenuItem
import math
from utils.load_tree_view_ctrls import load_folder_ctrls
import flet_shadcn_ui as shad

def tree_view_drawer(story):

    return ft.NavigationDrawer(
        tile_padding=0,
        adaptive=True,
        bgcolor=ft.Colors.SURFACE,
        controls=[FileBrowser(story)] 
    )

@ft.component
def FileBrowser(story):

    # Called when a widget is dragged and dropped into this directory
    async def accept_drag(e: ft.DragTargetEvent):
        ''' Accepts a rail file or folder to move into the base content directory '''

        draggable = e.page.get_control(e.src_id)
        identifier = draggable.data
        set_highlighting_rail(False)

        # Moving widgets
        if identifier in story.widgets:
            await story.move_widget(identifier, 'base')
            return

        # Otherwise it must be a folder
        if identifier in story.folders:
            try:
                story.move_folder(identifier, 'base')
            except (OSError, ValueError) as ex:
                ft.context.page.show_dialog(shad.Toast(f"Could not move folder: {ex}", variant=shad.ToastVariant.DESTRUCTIVE))

    def change_sort_method(e: ft.Event[ft.MenuItemButton]):
        sort_method = e.control.data
        settings.__setattr__('rail_sort_method', sort_method)

    # Contexts and state
    settings = ft.use_context(SettingsContext)
    highlighting_rail, set_highlighting_rail = ft.use_state(False)

    # Button for adding new items
    new_items_button = PopupMenuButton(
        icon=ft.Icons.ADD_CIRCLE_OUTLINE_OUTLINED,
        icon_color=ft.Colors.PRIMARY,
        margin=ft.Margin(top=10),
        items=mobile_new_items(story, settings)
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
            ft.IconButton(ft.Icons.CLOSE_OUTLINED, ft.Colors.OUTLINE, scale=0.7, on_click=lambda: ft.context.page.close_drawer())
        ]
    )

    rail_item_ctrls = ft.use_memo(
        lambda: load_folder_ctrls(
            sort_method=settings.rail_sort_method,
            story=story,
            folder=story.folders['base'],
            settings=settings,
            should_indent=False,
            is_mobile=True,
        ),
        dependencies=[story.get_folder_by_id('base').children, settings.rail_sort_method]
    )

    directory_view = ft.ListView(
        scroll=ft.ScrollMode.HIDDEN,
        spacing=0, 
        expand=True,
        controls=rail_item_ctrls
    )


    # Container for highlighting the rail when we would accept a dragged widget 
    highlight_container = ft.Container(
        border_radius=6, 
        expand=True,
        bgcolor=ft.Colors.with_opacity(0.1, ft.Colors.ON_SURFACE) if highlighting_rail else None,
        content=ft.DragTarget(      # Accept the dragged widgets
            content=directory_view,     # Our content is the content we built above
            group="widgets", 
            on_will_accept=lambda: set_highlighting_rail(True), 
            on_leave=lambda: set_highlighting_rail(False),
            on_accept=accept_drag,
            expand=True
        ),
    )

    # Load directory controls here
    return ft.Column(
        expand=True,
        spacing=0,
        margin=ft.Margin.symmetric(horizontal=8),
        controls=[
            header,
            ft.Divider(thickness=2),
            highlight_container,
        ]
    )