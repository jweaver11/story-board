import flet as ft
from view_components.desktop.menu_bar import MenuBar
from styles.colors import dark_gradient
import flet_shadcn_ui as shad
from contexts.contexts import AppContext, SettingsContext
from utils.check_unique import check_story_unique
from view_components.mobile.mobile_app_bar import MobileMenuBar
from utils.dialogs import new_story_dlg, open_story_dlg


# Called when creating our home view (No stories exist or none active)
@ft.component
def HomeView() -> ft.View: 
    ''' Creates a custom menu bar with new, open, and import new story buttons, and a create new story button in the middle'''

    app = ft.use_context(AppContext)

    # State for the open dialog
    show_open_dlg, set_show_open_dlg = ft.use_state(False)
    can_open, set_can_open = ft.use_state(False)    # Whether we have selected a story or not
    selected_story = ft.use_ref(None)   # The story we have selected
    ft.use_dialog(open_story_dlg(ft.context.page, app, set_show_open_dlg, can_open, set_can_open, selected_story) if show_open_dlg else None)

    # New story button
    new_story_button = ft.FloatingActionButton(
        ft.Text("Create Story", weight=ft.FontWeight.BOLD),
        ft.Icons.ADD_OUTLINED,
        on_click=lambda: ft.context.page.show_dialog(new_story_dlg(ft.context.page, app)),
        bgcolor=ft.Colors.SURFACE,
        mouse_cursor=ft.MouseCursor.CLICK,
        shape=ft.RoundedRectangleBorder(radius=10),  
    )

    # Open story button
    open_story_button = ft.FloatingActionButton(
        ft.Text("Open Story", weight=ft.FontWeight.BOLD),
        ft.Icons.FOLDER_OPEN_OUTLINED,
        on_click=lambda: set_show_open_dlg(True),
        bgcolor=ft.Colors.SURFACE,
        mouse_cursor=ft.MouseCursor.CLICK,
        shape=ft.RoundedRectangleBorder(radius=10),  
    )

    # Container to hold the gradient background and buttons
    background_container = ft.Container(
        expand=True,
        alignment=ft.Alignment.CENTER,
        gradient=dark_gradient,
        content=ft.Column([
            new_story_button,
            open_story_button
        ], expand=True, horizontal_alignment=ft.CrossAxisAlignment.CENTER, alignment=ft.MainAxisAlignment.CENTER)
    )

    
    # Return the view
    return ft.View(
        route=ft.use_view_path(),
        disabled=app.cloud_syncing,
        spacing=0,                                             # No spacing between menubar and rest of page
        padding=ft.Padding.all(0), 
        expand=True,
        controls=[      # Desktop view controls
            MenuBar(),
            background_container,
        ] if ft.context.page.platform.is_desktop() else [    # Mobile view controls
            ft.SafeArea(   
                expand=True,
                content=ft.Column(
                    expand=True,
                    spacing=0,
                    controls=[
                        background_container,
                        MobileMenuBar()
                    ]
                ),
            )
        ],
    )