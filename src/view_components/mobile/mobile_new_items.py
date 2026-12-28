import flet as ft
from styles.buttons import PopupMenuItem
from styles.text_styles import popup_menu_text
from styles.icons import all_icons

def mobile_new_items(story, settings) -> list[ft.Control]:

    def show_new_item_dlg(e: ft.Event[ft.Control]):
    
        async def submit_item(e=None):
            ft.context.page.pop_dialog()
            # Grab our title from the textfield
            title = new_item_tf.value or ""
    
            # Protect against empty titles. They break things
            if title is None or title.strip() == "":
                return

            if new_item_type == "folder":
                await story.create_folder(name=title, color=settings.default_folder_color)
            else:
                kwargs = settings.widgets.get(new_item_type, {})
                await story.create_widget(title, new_item_type, **kwargs)

        new_item_type: str = e.control.data
        new_item_tf = ft.CupertinoTextField(autofocus=True, on_submit=submit_item, autocorrect=False, capitalization=ft.TextCapitalization.SENTENCES)

        ft.context.page.show_dialog(
            ft.CupertinoAlertDialog(
                title=ft.Text(f"Name your {new_item_type.replace('_', ' ').title()}"),
                content=new_item_tf,
                actions=[
                    ft.CupertinoDialogAction("Cancel", on_click=ft.context.page.pop_dialog, text_style=ft.TextStyle(color=ft.Colors.ERROR)),
                    ft.CupertinoDialogAction("Create", on_click=submit_item)
                ]
            )
        )

    return [
        popup_menu_text("Widgets"),    # Widgets label
        PopupMenuItem(
            icon=ft.Icon(ft.Icons.FOLDER_OUTLINED, ft.Colors.PRIMARY, ),
            content="Folder",
            data="folder", 
            on_click=show_new_item_dlg,
        )
    ] + [   # All our non-template widgets
        PopupMenuItem(
            icon=ft.Icon(all_icons.get(widget_data.get('icon', 'error'), 'error'), ft.Colors.PRIMARY,),
            content=str(widget_name).replace('_', ' ').title(),
            data=widget_name, 
            on_click=show_new_item_dlg,
        )
        for widget_name, widget_data in settings.widgets.items() if 'sections' not in widget_data
    ] + [
        ft.PopupMenuItem(),
        popup_menu_text("Templates")  # Templates label
    ] + [       # All template widgets
        PopupMenuItem(
            icon=ft.Icon(all_icons.get(widget_data.get('icon', 'error'), 'error'), ft.Colors.PRIMARY),
            content=str(widget_name).replace('_', ' ').title(),
            data=widget_name, 
            on_click=show_new_item_dlg,
        )
        for widget_name, widget_data in settings.widgets.items() if 'sections' in widget_data
    ] + [   # Coming Soon section
        ft.PopupMenuItem(),
        popup_menu_text("Coming Soon"),
        PopupMenuItem(
            content="Canvas",
            icon=ft.Icon(all_icons.get('canvas', 'error'), ft.Colors.PRIMARY, size=20),
            data="canvas", on_click=show_new_item_dlg,
            tooltip="Create a new Canvas for sketching, drawing, or visual note taking",
            disabled=True, 
        ),
        PopupMenuItem(
            content="Canvas Board",
            icon=ft.Icon(all_icons.get('canvas_board', 'error'), ft.Colors.PRIMARY, size=20), 
            data="canvas_board", on_click=show_new_item_dlg,
            tooltip="Create a new Canvas Board to organize your panels and plan your story visually",
            disabled=True,
        ),
        PopupMenuItem(
            icon=ft.Icon(all_icons.get('comic_preview', 'error'), ft.Colors.PRIMARY, size=20), content="Comic Preview", 
            data="comic_preview", on_click=show_new_item_dlg,
            tooltip="Preview the panels in your story as a comic strip",
            disabled=True, 
        ),
    ]