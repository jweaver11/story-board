import flet as ft
from models.views.story import Folder
from models.views.story import Story
import flet_shadcn_ui as shad
from utils.sanitize import sanitize
import os
from styles.dialog_actions import color_action

@ft.component
def MobileRailFolder(folder: Folder, folder_path: str, story: Story, folder_color: str, load_directory_controls: callable, settings, sort_method: str="alphabetical"):

    # Called when right clicking over our expansion tile
    def menu_items() -> list[ft.Control]:
        ''' Returns our built in menu options all tree view rails have, and any additional ones passed in '''
            
        # Add our remaining built in options: rename, color change, delete
        return [
            #NewItemPopover(new_item_clicked, settings, story.app),
            #ColorPopover(folder),
            color_action(folder),

            # Rename the folder
            ft.CupertinoContextMenuAction(
                trailing_icon=ft.Icons.EDIT_OUTLINED,
                content="Rename", 
                on_click=rename_clicked,
            ),
            ft.CupertinoContextMenuAction(
                trailing_icon=ft.Icons.EDIT_NOTE_OUTLINED, 
                content="Open Notes", 
                on_click=toggle_notes,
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
            new_name = sanitize(new_title_tf.value or "")
            if not new_name or new_name in (".", ".."):
                ft.context.page.show_dialog(shad.Toast("Folder name cannot be empty or invalid", variant=shad.ToastVariant.DESTRUCTIVE))
                return

            new_path = os.path.join(os.path.dirname(os.path.normpath(folder_path)), new_name)
            if os.path.normpath(folder_path) == os.path.normpath(new_path):
                ft.context.page.pop_dialog()
                return
            if os.path.normcase(os.path.normpath(folder_path)) != os.path.normcase(os.path.normpath(new_path)) and os.path.lexists(new_path):
                ft.context.page.show_dialog(shad.Toast("Folder already exists", variant=shad.ToastVariant.DESTRUCTIVE))
                return
            try:
                await story.rename_folder(folder_path, new_path)
            except OSError as ex:
                ft.context.page.show_dialog(shad.Toast(f"Could not rename folder: {ex}", variant=shad.ToastVariant.DESTRUCTIVE))
                return
            ft.context.page.pop_dialog()
                
        new_title_tf = ft.CupertinoTextField(value=folder.name, autofocus=True, on_submit=submit_rename, autocorrect=False, capitalization=ft.TextCapitalization.SENTENCES)
    
        ft.context.page.show_dialog(
            ft.CupertinoAlertDialog(
                title=f"Rename {folder.name}",
                content=new_title_tf,
                actions=[
                    ft.CupertinoDialogAction("Cancel", destructive=True, on_click=lambda: ft.context.page.pop_dialog()),
                    ft.CupertinoDialogAction("Rename", default=True, on_click=submit_rename)
                ]
            )
        )

    async def delete_clicked(e=None):
        async def delete_confirmed(_=None):
            ft.context.page.pop_dialog()
            try:
                await story.delete_folder(folder_path)
            except OSError as e:
                ft.context.page.show_dialog(shad.Toast(f"Could not delete folder: {e}", variant=shad.ToastVariant.DESTRUCTIVE))

        ft.context.page.show_dialog(
            ft.CupertinoAlertDialog(
                title=f"Are you sure you want to delete {folder.name} forever? This cannot be undone!",
                actions=[
                    ft.CupertinoDialogAction("Cancel", on_click=lambda: ft.context.page.pop_dialog()),
                    ft.CupertinoDialogAction("Delete", default=True, destructive=True, on_click=delete_confirmed)
                ]
            )
        )

    # Called when a widget is dragged and dropped into this directory
    async def accept_drag(e: ft.DragTargetEvent):
        ''' Moves our widgets or folders into this directory from wherever they were '''
        
        draggable = e.page.get_control(e.src_id)
        identifier = draggable.data

        # Moving widgets
        if identifier in story.widgets:
            await story.move_widget(identifier, folder_path)
            return

        # Otherwise it must be a folder
        if identifier in story.folders:
            try:
                await story.move_folder(identifier, folder_path)
            except (OSError, ValueError) as ex:
                ft.context.page.show_dialog(shad.Toast(f"Could not move folder: {ex}", variant=shad.ToastVariant.DESTRUCTIVE))
    
    def toggle_notes(e=None):

        def save_notes(e=None):
            folder.notes = notes_tf.value
            ft.context.page.pop_dialog()

        notes_tf = shad.Textarea(
            value=folder.notes, 
            width=300, autofocus=True,
            on_blur=save_notes,
            label=ft.Row([
                ft.Text(f"{folder.name} Notes"), 
                shad.Button(
                    ft.Icon(ft.Icons.CLOSE, ft.Colors.OUTLINE, size=16), 
                    height=24, size=shad.ButtonSize.SM, variant=shad.ButtonVariant.GHOST, 
                    on_click=lambda: ft.context.page.pop_dialog(), 
                    gap=0
                )
            ], width=300, alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            resizable=False,
        )

        ft.context.page.show_dialog(
            ft.CupertinoAlertDialog(
                content=notes_tf
            )
        )
    

    sub_folder_controls = ft.use_memo(
        lambda: load_directory_controls(
            story=story,
            directory=folder_path,
            sort_method=sort_method,
            settings=settings,
            is_mobile=True
        ),
        dependencies=[story.folders, story.widgets, sort_method, folder_path]
    )
    
    # The expansiontile that will hold everything
    expansion_tile = ft.ExpansionTile(
        title=ft.CupertinoContextMenu(
            content=ft.Container(
                on_click=lambda: folder.__setattr__('expanded', not folder.expanded),
                content=ft.Row(
                    [
                        ft.Icon(ft.Icons.FOLDER_OUTLINED, folder.color, margin=ft.Margin(right=6)),  # icon
                        ft.Text(value=folder.name, weight=ft.FontWeight.BOLD, text_align="left", expand=True, overflow=ft.TextOverflow.ELLIPSIS),
                    ], 
                    expand=True, 
                    spacing=0, 
                ),
            ),
            actions=menu_items(),
        ),
        
        dense=True, 
        min_tile_height=0,
        collapsed_shape=ft.RoundedRectangleBorder(radius=4),
        visual_density=ft.VisualDensity.COMPACT,
        expanded=folder.expanded,
        tile_padding=ft.Padding(6, 2, 6, 2),
        icon_color=folder.color, 
        adaptive=True,
        controls_padding=ft.Padding(16, 0, 0, 0),       # Keeps all sub children indented
        expanded_cross_axis_alignment=ft.CrossAxisAlignment.START,
        shape=ft.RoundedRectangleBorder(radius=4),
        on_change=lambda e: folder.__setattr__('expanded', e.control.expanded),
        controls=[*sub_folder_controls],
        animation_style=ft.AnimationStyle(
            ft.Duration(milliseconds=100), ft.Duration(milliseconds=100), 
            ft.AnimationCurve.DECELERATE, ft.AnimationCurve.DECELERATE
        ),
    )    
    
    # Wrap in all in a drag target so we can drag to move widgets into different folders
    drag_target = ft.DragTarget(
        group="widgets",
        on_accept=accept_drag,
        expand=True,
        content=ft.Container(
            expand=True,
            content=expansion_tile,
            theme=ft.Theme(
                hover_color=ft.Colors.TRANSPARENT,
                focus_color=ft.Colors.TRANSPARENT,
                list_tile_theme=ft.ListTileTheme(min_vertical_padding=0),   # Clamp the padding on the tile down
            ),
            dark_theme=ft.Theme(
                hover_color=ft.Colors.TRANSPARENT,
                focus_color=ft.Colors.TRANSPARENT,
                list_tile_theme=ft.ListTileTheme(min_vertical_padding=0),   # Clamp the padding on the tile down
            ),
        ), 
    )
    
    draggable = ft.Draggable(
        group="widgets",
        content=drag_target,
        data=folder_path,  # Store reference to this RailFolder for identification
        expand=True,
        content_feedback=ft.Row([
            ft.Icon(ft.Icons.FOLDER_OUTLINED, folder.color, expand=True), 
            ft.Text(
                folder.name, 
                expand=True,
                style=ft.TextStyle(
                    size=14,
                    color=ft.Colors.ON_SURFACE,
                    weight=ft.FontWeight.BOLD,
                ), 
                
            )
        ], expand=True)
    )
    
    
    # Draggable needs a wrapper for some reason
    return ft.Container(
        content=draggable,
        expand=True,
    )