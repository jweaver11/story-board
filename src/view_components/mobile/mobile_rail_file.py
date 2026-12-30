import flet as ft
from models.widget import Widget
from styles.icons import all_icons
import flet_shadcn_ui as shad
from styles.text_styles import context_menu_text
from styles.popovers import ColorPopover
from styles.dialog_actions import color_action
from contexts.constants import MOBILE_FILE_ITEM_HEIGHT


@ft.component
def MobileRailFile(widget: Widget, show_widget: callable, rename_widget: callable, delete_widget: callable, should_indent: bool = False):

    # Called when this item is right clicked
    def get_menu_options() -> list[ft.Control]:
        ''' Pops open a column of the menu options for this tree view item'''

        

        return [
            color_action(widget),
            ft.CupertinoContextMenuAction(
                trailing_icon=ft.Icons.EDIT_OUTLINED,
                content="Rename", 
                on_click=rename_clicked, 
            ),   
            ft.CupertinoContextMenuAction(
                "Export",
                trailing_icon=ft.Icons.FILE_DOWNLOAD_OUTLINED,
                tooltip="Export Manuscripts as other file formats",
                on_click=handle_export,
                visible=widget.tag == "manuscript"
            ),
            ft.CupertinoContextMenuAction(
                trailing_icon=ft.Icons.DELETE_OUTLINE_ROUNDED,
                content="Delete", 
                destructive=True,
                on_click=delete_clicked, 
            ),   
        ]

    # Handles opening a dialog to rename this widget
    def rename_clicked(e=None):

        async def submit_rename(e=None):
            new_title = new_title_tf.value
            ft.context.page.pop_dialog()
            await rename_widget(widget.id, new_title)
                
        new_title_tf = ft.CupertinoTextField(value=widget.title, autofocus=True, on_submit=submit_rename, autocorrect=False, capitalization=ft.TextCapitalization.SENTENCES)
    
        ft.context.page.show_dialog(
            ft.CupertinoAlertDialog(
                title=f"Rename {widget.title}",
                content=new_title_tf,
                actions=[
                    ft.CupertinoDialogAction("Cancel", destructive=True, on_click=lambda: ft.context.page.pop_dialog()),
                    ft.CupertinoDialogAction("Rename", default=True, on_click=submit_rename)
                ]
            )
        )

    # Handles exporting this widget (only manuscripts right now)
    async def handle_export(e=None):
        if ft.context.page.route == "/tutorial":
            return ft.context.page.show_dialog(shad.Toast("Action not possible during tutorial", variant=shad.ToastVariant.DESTRUCTIVE))
        await widget.handle_export()

    async def delete_clicked(e=None):
        async def delete_confirmed(_=None):
            ''' Deletes the widget after confirmation '''
            ft.context.page.pop_dialog()
            await delete_widget(widget.id)

        ft.context.page.show_dialog(
            ft.CupertinoAlertDialog(
                title=f"Are you sure you want to delete {widget.title} forever? This cannot be undone!",
                actions=[
                    ft.CupertinoDialogAction("Cancel", on_click=lambda: ft.context.page.pop_dialog()),
                    ft.CupertinoDialogAction("Delete", default=True, destructive=True, on_click=delete_confirmed)
                ]
            )
        )


    icon = all_icons.get(widget.icon)

    text_style = ft.TextStyle(
        size=14,
        color=ft.Colors.ON_SURFACE,
        weight=ft.FontWeight.W_500,
        overflow=ft.TextOverflow.ELLIPSIS,
    )

    leading_control = ft.Icon(icon, color=widget.color, margin=ft.Margin.only(left=6, right=6))
    title_text = ft.Text(widget.title, style=text_style, expand=True, overflow=ft.TextOverflow.ELLIPSIS)
    indent_ctrl = ft.Container(
        bgcolor=ft.Colors.OUTLINE_VARIANT, 
        width=2, 
        height=MOBILE_FILE_ITEM_HEIGHT, 
        clip_behavior=ft.ClipBehavior.NONE,
        visible=should_indent
    )
    return ft.Draggable( 
        group="widgets",
        data=widget.id,
        content_feedback=ft.Row(
            controls=[ft.Icon(icon, widget.color, expand=True), ft.Text(widget.title, style=text_style)], 
            expand=True,
            width=200
        ),
        content=ft.CupertinoContextMenu(
            ft.Container(
                ft.Row([
                    indent_ctrl,
                    leading_control, 
                    title_text,
                ], spacing=0),
                on_click=show_widget,
                data=widget.id,
                height=MOBILE_FILE_ITEM_HEIGHT,
                #border=ft.Border.all(width=1, color="red"),
            ),
            actions=get_menu_options(),
        ),
    )