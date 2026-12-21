import flet as ft

@ft.component
def NewItemButton(story):
    return ft.FloatingActionButton(
        icon=ft.Icons.ADD, 
        shape=ft.CircleBorder(),
        bgcolor=ft.Colors.OUTLINE_VARIANT,
    )