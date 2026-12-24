import flet as ft
from models.views.story import Story, Folder
import os
import json
from styles.colors import colors
from styles.popovers import ColorPopover
from utils.new_canvas import new_canvas_alert_dlg
import asyncio
import flet_shadcn_ui as shad
from styles.text_fields import TextField
from styles.highlight_button import HighlightButton
from styles.tooltip import Tooltip
from styles.buttons import PopupMenuButton, PopupMenuItem
from styles.icons import all_icons
from utils.sanitize import sanitize
from styles.text_styles import context_menu_text
from contexts.contexts import SettingsContext


@ft.component
def NewItemPopover(new_item_clicked: callable, settings, app):

    def new_items() -> list[shad.MenuItem]:
        ''' Return the shad.menuitems for new items context menu '''

        async def new_item_clicked_wrapper(e):
            set_new_items_open(False)
            await new_item_clicked(e)

        return [
            context_menu_text("Widgets"),    # Widgets label
            shad.MenuItem(
                leading=ft.Icon(ft.Icons.FOLDER_OUTLINED, ft.Colors.PRIMARY, size=20),
                content="Folder",
                data="folder", 
                on_click=new_item_clicked_wrapper,
            )
        ] + [   # All our non-template widgets
            shad.MenuItem(
                leading=ft.Icon(all_icons.get(widget_data.get('icon', 'error'), 'error'), ft.Colors.PRIMARY, size=20),
                content=str(widget_name).replace('_', ' ').title(),
                data=widget_name, 
                on_click=new_item_clicked_wrapper,
                trailing=ft.Icon(   # Show disabled tooltip for web views on Windows or Linux
                    ft.Icons.ERROR_OUTLINE_OUTLINED, 
                    ft.Colors.OUTLINE, 
                    16, 
                    tooltip=Tooltip("Web View is not supported on Windows or Linux")
                ) if widget_name == "web_view" and not app.can_use_web_view else None,
                # Web view doesnt work on windows or linux
                disabled=widget_name == "web_view" and not app.can_use_web_view,
            )
            for widget_name, widget_data in settings.widgets.items() if 'sections' not in widget_data
        ] + [
            shad.Separator(margin=ft.Margin.symmetric(vertical=4)),
            context_menu_text("Templates")  # Templates label
        ] + [       # All template widgets
            shad.MenuItem(
                leading=ft.Icon(all_icons.get(widget_data.get('icon', 'error'), 'error'), ft.Colors.PRIMARY, size=20),
                content=str(widget_name).replace('_', ' ').title(),
                data=widget_name, 
                on_click=new_item_clicked_wrapper,
            )
            for widget_name, widget_data in settings.widgets.items() if 'sections' in widget_data
        ] + [   # Coming Soon section
            shad.Separator(margin=ft.Margin.symmetric(vertical=4)),
            context_menu_text("Coming Soon"),
            shad.MenuItem(
                content="Canvas",
                leading=ft.Icon(all_icons.get('canvas', 'error'), ft.Colors.PRIMARY, size=20),
                data="canvas", on_click=new_item_clicked_wrapper, close_on_click=True,
                tooltip="Create a new Canvas for sketching, drawing, or visual note taking",
                disabled=True, 
            ),
            shad.MenuItem(
                content="Canvas Board",
                leading=ft.Icon(all_icons.get('canvas_board', 'error'), ft.Colors.PRIMARY, size=20), 
                data="canvas_board", on_click=new_item_clicked_wrapper, close_on_click=True,
                tooltip="Create a new Canvas Board to organize your panels and plan your story visually",
                disabled=True,
            ),
            shad.MenuItem(
                leading=ft.Icon(all_icons.get('comic_preview', 'error'), ft.Colors.PRIMARY, size=20), content="Comic Preview", 
                data="comic_preview", on_click=new_item_clicked_wrapper, close_on_click=True,
                tooltip="Preview the panels in your story as a comic strip",
                disabled=True, 
            ),
        ]
        

    new_items_open, set_new_items_open = ft.use_state(False)

    return shad.Popover(
        shad.MenuItem(
            leading=ft.Icon(ft.Icons.ADD_CIRCLE_OUTLINE_OUTLINED, ft.Colors.PRIMARY, size=20),
            content=ft.Row([ft.Text("New"), ft.Icon(ft.Icons.ARROW_RIGHT, ft.Colors.OUTLINE, size=16)], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            on_click=lambda: set_new_items_open(not new_items_open),
            close_on_click=False,
        ),
        ft.Column(new_items(), tight=True, spacing=0, width=165, height=min(375, ft.context.page.height * 0.45), scroll=ft.ScrollMode.AUTO),
        open=new_items_open,
        on_dismiss=lambda: set_new_items_open(False)
    )



# Expansion tile for all sub directories (folders) in a directory
@ft.component
def RailFolder(folder: Folder, folder_path: str, story: Story, folder_color: str, load_directory_controls: callable, settings, sort_method: str="alphabetical"):

    #print("RailFolder")

    # A queued render can run after this folder has moved to a new path.
    if story.folders.get(folder_path) is not folder:
        return ft.Container(visible=False)

    show_cm, set_show_cm = ft.use_state(False)
    hint_text, set_hint_text = ft.use_state("")
        

    # Called when right clicking over our expansion tile
    def menu_items() -> list[ft.Control]:
        ''' Returns our built in menu options all tree view rails have, and any additional ones passed in '''

            
        # Add our remaining built in options: rename, color change, delete
        return [
            context_menu_text(f"{folder.name}"),
            NewItemPopover(new_item_clicked, settings, story.app),
            ColorPopover(folder),
            shad.Separator(margin=ft.Margin.symmetric(vertical=4)), 

            # Rename the folder
            shad.MenuItem(
                leading=ft.Icon(ft.Icons.EDIT_OUTLINED, folder.color, size=20), 
                content="Rename", 
                on_click=rename_clicked,
            ),
            shad.MenuItem(
                leading=ft.Icon(ft.Icons.EDIT_NOTE_OUTLINED, folder.color, size=20), 
                content="Open Notes", 
                on_click=toggle_notes,
            ),
            shad.Separator(margin=ft.Margin.symmetric(vertical=4)),
            shad.MenuItem(
                leading=ft.Icon(ft.Icons.DELETE_OUTLINE_ROUNDED, ft.Colors.ERROR, size=20), 
                content="Delete", 
                on_click=_delete_clicked,
            ),
        ]
        
    
       
    # Called when creating new folder or when additional menu items are clicked
    async def new_item_clicked(e: ft.Event[ft.Control]):
        ''' Shows the textfield for creating new item. Requires what type of item (folder, chapter, note, etc.) '''

        tag = str(e.control.data)
        if tag == "canvas":
            ft.context.page.show_dialog(new_canvas_alert_dlg(ft.context.page, story, folder_path))
            return
        elif tag == "google_doc":
            if not story.app.is_cloud_authed():
                ft.context.page.show_dialog(shad.Toast("Connect to Google Drive to create a new Google Doc", variant=shad.ToastVariant.DESTRUCTIVE))
                return

        set_adding_new_item(True)
        set_new_item_tag(tag)
        set_hint_text(tag.capitalize().replace("_", " ").replace(":", " ") + " Name")

        # Expand and focus the tf (text field) for new item creation
        if not folder.expanded:
            folder.__setattr__('expanded', True)

        
        await new_item_tf_ref.current.focus()

    # Called whenever we submit a new item (Chapter, note, category, etc.) via enter key
    async def submit_item(e):
        ''' Sets our state to submitting, and creates new item if unique. Father is either Plotline or arc for creating mini widgets '''

        ft.context.page.pop_dialog()  

        # Grab our title from the textfield
        title = new_item_tf.value or ""

        # Protect against empty titles. They break things
        if not title.strip():
            return
        
        tag = new_item_tf.data
            
        if tag == "folder":
            await story.create_folder(title, folder_path, color=folder_color)
        else:
            await story.create_widget(title, tag, folder_path)

        
        

    # Called when rename button is clicked
    async def rename_clicked(e=None):

        async def submit_rename(e=None):
            new_name = sanitize(text_field.value or "")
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

        # Our text field that our functions use for renaming and referencing
        text_field = shad.Input(
            value=folder.name, 
            autofocus=True, 
            on_submit=submit_rename,
            #on_change=_name_check, 
        )

        dlg = shad.Dialog(
            title=f"Rename '{folder.name}'",
            content=text_field,
            actions=[
                shad.Button("Cancel", on_click=lambda: ft.context.page.pop_dialog(), color=ft.Colors.ERROR, variant=shad.ButtonVariant.OUTLINE, size=shad.ButtonSize.SM),
                shad.Button("Submit", on_click=submit_rename, color=ft.Colors.PRIMARY, variant=shad.ButtonVariant.OUTLINE, size=shad.ButtonSize.SM),
            ],
        )

        ft.context.page.show_dialog(dlg)
       
    
    # Called when the delete button is clicked in the menu options
    async def _delete_clicked(e):
        ''' Deletes this file from the story '''

        async def _delete_confirmed(e=None):
            ''' Deletes the folder after confirmation '''

            try:
                await story.delete_folder(folder_path)
            except OSError as ex:
                ft.context.page.show_dialog(shad.Toast(f"Could not delete folder: {ex}", variant=shad.ToastVariant.DESTRUCTIVE))
                return
            ft.context.page.pop_dialog()

        # Append an overlay to confirm the deletion
        dlg = shad.Dialog(
            title=f"Are you sure you want to delete folder '{folder.name}' forever?",
            description="Google Docs in this folder and its subfolders will be moved to the Google Drive trash.",
            actions=[
                shad.Button("Cancel", on_click=lambda: ft.context.page.pop_dialog(), color=ft.Colors.ERROR, variant=shad.ButtonVariant.OUTLINE, size=shad.ButtonSize.SM),
                shad.Button(f"Delete {folder.name}", on_click=_delete_confirmed, variant=shad.ButtonVariant.DESTRUCTIVE, size=shad.ButtonSize.SM),
            ]
        )
        ft.context.page.show_dialog(dlg)
        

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

    async def toggle_notes(e=None):
        set_show_notes(not show_notes)
        folder.__setattr__('notes', notes_tf_ref.current.value)
        yield
        await notes_tf_ref.current.focus()

    adding_new_item, set_adding_new_item = ft.use_state(False)
    new_item_tag, set_new_item_tag = ft.use_state("")

    new_item_tf_ref = ft.use_ref(ft.Ref(ft.TextField()))

    new_item_tf = ft.TextField(     
        hint_text=hint_text, data=new_item_tag,                 # Hint text and data tag for logic                      
        autofocus=True, dense=True,    
        ref=new_item_tf_ref,             
        capitalization=ft.TextCapitalization.SENTENCES,     # Capitalize sentences for names
        bgcolor=ft.Colors.TRANSPARENT,
        visible=adding_new_item,                                      # Hidden by default
        text_style=ft.TextStyle(
            size=14,
            color=ft.Colors.ON_SURFACE,
            weight=ft.FontWeight.BOLD,
        ),                         # Text style for consistency
        on_blur=lambda: set_adding_new_item(False),                      # Called when clicking off the textfield and after submitting
        on_submit=submit_item,                         # Called when enter is pressed and textfield is focused
        suffix_icon=ft.IconButton(
            ft.Icons.ADD_OUTLINED, ft.Colors.PRIMARY,
            on_click=submit_item,
            mouse_cursor="click",
        ),
    )

    notes_tf_ref = ft.use_ref(ft.Ref(shad.Textarea()))

    notes_text = shad.Textarea(
        value=folder.notes, 
        width=300, autofocus=True,
        ref=notes_tf_ref,
        label=ft.Row([
            ft.Text(f"{folder.name} Notes"), 
            shad.Button(
                ft.Icon(ft.Icons.CLOSE, ft.Colors.OUTLINE, size=16), 
                height=24, size=shad.ButtonSize.SM, variant=shad.ButtonVariant.GHOST, 
                on_click=toggle_notes, gap=0
            )
        ], width=300, alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
        resizable=False,
    )

    show_notes, set_show_notes = ft.use_state(False)

    notes_popover = shad.Popover(
        ft.Container(),
        notes_text,
        open=show_notes,
        on_dismiss=toggle_notes,
        width=0,
        #margin=ft.Margin(left=6),
    )

    sub_folder_controls = ft.use_memo(
        lambda: load_directory_controls(
            story=story,
            directory=folder_path,
            sort_method=sort_method,
            settings=settings,
        ),
        dependencies=[story.folders, story.widgets, sort_method, folder_path]
    )

    context_menu = shad.ContextMenu(   # CM for opening menu when right clicking title of expansion tile
        HighlightButton(ft.Icon(ft.Icons.MORE_HORIZ, ft.Colors.ON_SURFACE_VARIANT)),
        items=menu_items(),
        open_on_tap=True,
        opacity=1 if show_cm else 0,
        margin=ft.Margin(left=6),
    )

    # The expansiontile that will hold everything
    expansion_tile = ft.ExpansionTile(
        title=ft.GestureDetector(
            on_enter=lambda _: set_show_cm(True),
            on_exit=lambda: set_show_cm(False),
            content=shad.ContextMenu(
                content=ft.Container(
                    on_click=lambda: folder.__setattr__('expanded', not folder.expanded),
                    content=ft.Row(
                        [
                            ft.Icon(ft.Icons.FOLDER_OUTLINED, folder.color, margin=ft.Margin(right=6)),  # icon
                            ft.Text(value=folder.name, weight=ft.FontWeight.BOLD, text_align="left", expand=True, overflow=ft.TextOverflow.ELLIPSIS),
                            context_menu,
                            notes_popover,  # Shows the notes
                        ], 
                        expand=True, 
                        spacing=0, 
                        tooltip=Tooltip(message=folder.notes)
                    ),
                ),
                items=menu_items(),
            )
        ),
        #show_trailing_icon=False,
        #affinity=ft.TileAffinity.LEADING,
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
        controls=[new_item_tf, *sub_folder_controls],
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
                hover_color=ft.Colors.with_opacity(0.1, ft.Colors.ON_SURFACE),
                focus_color=ft.Colors.TRANSPARENT,
                list_tile_theme=ft.ListTileTheme(min_vertical_padding=0),   # Clamp the padding on the tile down
            ),
            dark_theme=ft.Theme(
                hover_color=ft.Colors.with_opacity(0.1, ft.Colors.ON_SURFACE),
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
        content_feedback=ft.TextButton(
            ft.Row([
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
        ),
    )
    
    # Draggable needs a wrapper for some reason
    return ft.Container(
        content=draggable,
        expand=True,
    )