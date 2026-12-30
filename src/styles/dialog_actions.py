import flet as ft
from styles.colors import colors
from dataclasses import dataclass
from flet_color_pickers import BlockPicker


# Cupertino dialog action for picking new colors for dataclasses
def color_action(obj: dataclass, set_color: callable=None):

    # Opens the color picker in a dialog
    def open_color_picker(e=None):

        # Saves the selected color and closes the dialog
        def save_and_close(e=None):
            nonlocal color_ref
            if not set_color:
                obj.__setattr__('color', color_ref) # Default to change the widgets color
            else:
                set_color(color_ref)   # Run the provided set_color callback if available
            ft.context.page.pop_dialog()

        # Changes the color reference when the color picker value changes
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

    # Returns a Cupertino context menu action for picking a color
    return ft.CupertinoContextMenuAction(
        "Color", 
        on_click=open_color_picker,
        trailing_icon=ft.Icons.COLOR_LENS_OUTLINED
    )


# Cupertino dialog action for adding new items from folders or widgets
def new_items_action(folder: dataclass):

    def open_new_items_dlg(e=None):
        ft.context.page.show_dialog(
            ft.CupertinoAlertDialog(
                title="New Item",
                content=ft.Text("Select the type of new item to add."),
            )
        )
    return ft.CupertinoContextMenuAction(
        "New", 
        on_click=open_new_items_dlg,
        trailing_icon=ft.Icons.ADD_CIRCLE_OUTLINE_OUTLINED
    )