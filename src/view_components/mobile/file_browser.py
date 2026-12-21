# Navigation Drawer

import flet as ft

#@ft.component
def TreeViewDrawer(story):
    return ft.NavigationDrawer(
        tile_padding=0,
        adaptive=True,
        controls=[
            ft.Row([ft.Text("New"), ft.Text("Sort"), ft.Text("Close")]),
            FileBrowser(story),
            # Add your tree view or file browser controls here
        ]
    )

@ft.component
def FileBrowser(story):

    # Load directory controls here
    return ft.Column(
        expand=True,
        scroll=ft.ScrollMode.ALWAYS,
        spacing=0
    )