import flet as ft
from models.widget import MobileSidebar

# Sidebar navigation drawer, only used if the page.width < constants.MIN_MOBILE_WIDTH
def sidebar_end_drawer(story):

    widget = story.get_widget_by_id(story.visible_mobile_widget)
    if not widget:
        content = ft.Container(
            ft.Text("Select a widget to view its sidebar", weight=ft.FontWeight.W_500),
            expand=True,
            alignment=ft.Alignment.CENTER,
            padding=20,
        )
    else:
        content = MobileSidebar(widget, story)

    return ft.NavigationDrawer(
        tile_padding=0,
        adaptive=True,
        elevation=0,
        controls=[content]
    )

