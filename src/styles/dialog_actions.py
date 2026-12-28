import flet as ft
from styles.colors import colors
from dataclasses import dataclass
from flet_color_pickers import BlockPicker

def color_action(obj: dataclass, set_color: callable=None):

    def open_color_picker(e=None):

        def save_and_close(e=None):
            nonlocal color_ref
            if not set_color:
                obj.__setattr__('color', color_ref) # Default to change the widgets color
            else:
                set_color(color_ref)   # Run the provided set_color callback if available
            ft.context.page.pop_dialog()

        def change_color(e: ft.ControlEvent):
            nonlocal color_ref
            color_ref = e.data

        color_ref = obj.color
        cp = BlockPicker(color=obj.color, available_colors=colors, on_color_change=change_color)

        ft.context.page.show_dialog(
            ft.CupertinoAlertDialog(
                title="Select Color",
                content=cp,
                actions=[
                    ft.CupertinoDialogAction("Cancel", destructive=True, on_click=lambda: ft.context.page.pop_dialog()),
                    ft.CupertinoDialogAction("Save", default=True, on_click=save_and_close)
                ]
            )
        )


    return ft.CupertinoContextMenuAction(
        "Color", 
        on_click=open_color_picker,
        trailing_icon=ft.Icons.COLOR_LENS_OUTLINED
    )