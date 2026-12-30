import flet as ft
from models.widget import Widget
from styles.popovers import ColorPopover
import flet_shadcn_ui as shad
from styles.highlight_button import HighlightButton
from styles.icons import all_icons
from styles.text_styles import context_menu_text
from contexts.constants import DESKTOP_FILE_ITEM_HEIGHT

# Class for items within a tree view on the rail
@ft.component
def RailFile(widget: Widget, show_widget: callable, rename_widget: callable, delete_widget: callable, run_google_doc_cloud_action: callable, should_indent: bool=False):

    #print("RailFile")

    # Called when this item is right clicked
    def get_menu_options() -> list[ft.Control]:
        ''' Pops open a column of the menu options for this tree view item'''

        async def handle_export(e=None):
            if ft.context.page.route == "/tutorial":
                return ft.context.page.show_dialog(shad.Toast("Action not possible during tutorial", variant=shad.ToastVariant.DESTRUCTIVE))
            await widget.handle_export()

        async def delete_clicked(e=None):
            async def delete_confirmed(_=None):
                ''' Deletes the widget after confirmation '''
                ft.context.page.pop_dialog()
                await delete_widget(widget.id)

            # Append an overlay to confirm the deletion
            dlg = shad.Dialog(
                title=f"Are you sure you want to delete {widget.title} forever? This cannot be undone!",
                actions=[
                    shad.Button("Cancel", on_click=lambda: ft.context.page.pop_dialog(), color=ft.Colors.ERROR, variant=shad.ButtonVariant.OUTLINE, size=shad.ButtonSize.SM),
                    shad.Button(f"Delete", on_click=delete_confirmed, variant=shad.ButtonVariant.DESTRUCTIVE, size=shad.ButtonSize.SM),
                ]
            )

            ft.context.page.show_dialog(dlg)

        async def open_in_browser(e=None):
            if ft.context.page.route == "/tutorial":
                return ft.context.page.show_dialog(shad.Toast("Action not possible during tutorial", variant=shad.ToastVariant.DESTRUCTIVE))
            await run_google_doc_cloud_action(widget, 'open_in_browser')

        return [
            context_menu_text(f"{widget.title}"),
            ColorPopover(widget),
            shad.Separator(margin=ft.Margin.symmetric(vertical=4)),
            shad.MenuItem(
                leading=ft.Icon(ft.Icons.EDIT_OUTLINED, widget.color, size=20), 
                content="Rename", 
                on_click=rename_clicked, 
            ),   
            shad.MenuItem(  # Export option for manuscripts
                "Export",
                leading=ft.Icon(ft.Icons.FILE_DOWNLOAD_OUTLINED, widget.color, size=20),
                tooltip="Export Manuscripts as other file formats",
                on_click=handle_export,
                visible=widget.tag == "manuscript"
            ),
            shad.MenuItem(  # Export option for manuscripts
                "Open in Browser",
                leading=ft.Icon(ft.Icons.OPEN_IN_BROWSER_OUTLINED, widget.color, size=20),
                tooltip="Export Manuscripts as other file formats",
                on_click=open_in_browser,
                visible=widget.tag == "google_doc"
            ),
            shad.Separator(margin=ft.Margin.symmetric(vertical=4)),
            shad.MenuItem(
                leading=ft.Icon(ft.Icons.DELETE_OUTLINE_ROUNDED, ft.Colors.ERROR, size=20), content="Delete", 
                close_on_click=True, 
                on_click=delete_clicked, 
            ),   
        ]

    async def rename_clicked(e=None):
        set_title(widget.title)
        set_renaming(True)
        await edit_title_tf_ref.current.focus()

    async def rename(e=None):
        new_title = e.control.value if e else edit_title_tf_ref.current.value
        if await rename_widget(widget.id, new_title):
            set_renaming(False) 
        else:
            set_title(widget.title)

    # State variables
    highlighting, set_highlighting = ft.use_state(False)    # If we're highlighting this rail file
    renaming, set_renaming = ft.use_state(False)    # If we're renaming this rail file

    # Set our widget reference and tag
    icon = all_icons.get(widget.icon)

    # Set our text style
    text_style = ft.TextStyle(
        size=14,
        color=ft.Colors.ON_SURFACE,
        weight=ft.FontWeight.W_500,
        overflow=ft.TextOverflow.ELLIPSIS,
    )
   
    leading_control = ft.Icon(icon, color=widget.color, margin=ft.Margin.only(left=6, right=6))

    edit_title_tf_ref = ft.use_ref(ft.Ref(ft.TextField()))

    title, set_title = ft.use_state(widget.title)

    def stop_renaming(e=None):
        set_renaming(False)
        set_title(widget.title)

    edit_title_tf = ft.TextField(
        value=title,
        expand=True,
        autofocus=True, 
        ref=edit_title_tf_ref,
        visible=renaming, 
        on_change=lambda e: set_title(e.control.value),
        on_blur=stop_renaming,
        on_submit=rename,
        key=f"rail_file_title_{widget.id}",
        bgcolor=ft.Colors.SURFACE_CONTAINER_HIGH,
        border=ft.OutlineInputBorder(side=ft.BorderSide(color=ft.Colors.TRANSPARENT), border_radius=4),
        dense=True, capitalization=ft.TextCapitalization.SENTENCES,
    )

    title_text = ft.Text(widget.title, style=text_style, expand=True, overflow=ft.TextOverflow.ELLIPSIS, visible=not renaming, margin=ft.Margin.only(right=6))

    context_menu = shad.ContextMenu(   # CM for opening menu when right clicking title of expansion tile
        HighlightButton(ft.Icon(ft.Icons.MORE_HORIZ, ft.Colors.ON_SURFACE_VARIANT)),
        items=get_menu_options(),
        open_on_tap=True,
        opacity=1 if highlighting else 0,
        margin=ft.Margin.only(right=6)
    )

    indent_ctrl = ft.Container(
        bgcolor=ft.Colors.OUTLINE_VARIANT, 
        width=2, 
        height=DESKTOP_FILE_ITEM_HEIGHT, 
        clip_behavior=ft.ClipBehavior.NONE,
        visible=should_indent
    )

    return ft.GestureDetector(
        on_enter=lambda: set_highlighting(True),
        on_exit=lambda: set_highlighting(False),
        on_tap=show_widget,
        data=widget.id,
        mouse_cursor=ft.MouseCursor.CLICK,
        expand=True,
        content=ft.Draggable( 
            group="widgets",
            data=widget.id,
            content_feedback=ft.TextButton(
                ft.Row(
                    controls=[ft.Icon(icon, widget.color, expand=True), ft.Text(widget.title, style=text_style, expand=True)], 
                    expand=True
                )
            ),
            content=shad.ContextMenu(
                ft.Container(
                    ft.Row([
                        indent_ctrl,
                        leading_control, 
                        title_text,
                        edit_title_tf,
                        context_menu
                    ], spacing=0),
                    border_radius=4 if not should_indent else ft.BorderRadius(top_left=0, bottom_left=0, top_right=4, bottom_right=4),
                    on_click=show_widget,
                    data=widget.id,
                    bgcolor=ft.Colors.with_opacity(0.1, ft.Colors.ON_SURFACE) if highlighting else None,
                    height=DESKTOP_FILE_ITEM_HEIGHT,
                    alignment=ft.Alignment.CENTER_LEFT,
                ),
                items=get_menu_options(),  
            ),
            
        )
    )