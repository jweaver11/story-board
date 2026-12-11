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
from styles.icons import all_icons, all_icons
from styles.text_styles import ContextMenuTextStyle
from utils.sanitize import sanitize


@ft.component
def NewItemPopover(new_item_clicked: callable):

    def new_items() -> list[shad.MenuItem]:
        ''' Return the shad.menuitems for new items context menu '''

        async def new_item_clicked_wrapper(e):
            set_new_items_open(False)
            await new_item_clicked(e)

        return [
            shad.MenuItem(      # Folders
                leading=ft.Icon(ft.Icons.FOLDER_OUTLINED, ft.Colors.PRIMARY, size=20), content="Folder", 
                data="folder", on_click=new_item_clicked_wrapper, close_on_click=True,
                tooltip="Create a new folder to organize your story",
            ), 
            shad.MenuItem(      # Manuscripts
                leading=ft.Icon(all_icons.get('google_doc', 'error'), ft.Colors.PRIMARY, size=20),
                content="Google Doc",
                data="google_doc", on_click=new_item_clicked_wrapper, close_on_click=True,
                tooltip=Tooltip("Create a new google document for text chapters or scenes in your story"),
            ), 
            shad.MenuItem(      # Manuscripts
                leading=ft.Icon(all_icons.get('manuscript', 'error'), ft.Colors.PRIMARY, size=20),
                content="Manuscript",
                data="manuscript", on_click=new_item_clicked_wrapper, close_on_click=True,
                tooltip="Create a new manuscript for text chapters or scenes in your story",
            ), 
            shad.MenuItem(      
                leading=ft.Icon(all_icons.get('note', 'error'), ft.Colors.PRIMARY, size=20), content="Note", 
                data="note", on_click=new_item_clicked_wrapper, close_on_click=True,
                tooltip="Create a new note for Ideas, Themes, Research, Points of Interest, etc.",
            ), 
            shad.MenuItem(
                leading=ft.Icon(all_icons.get('kanban', 'error'), ft.Colors.PRIMARY, size=20), content="Kanban",
                data="kanban", on_click=new_item_clicked_wrapper, close_on_click=True,
                tooltip="Create a new Kanban board for your story."
            ),
            shad.MenuItem(
                leading=ft.Icon(all_icons.get('plotline', 'error'), ft.Colors.PRIMARY, size=20), content="Plotline",
                data="plotline", on_click=new_item_clicked_wrapper, close_on_click=True, 
                tooltip="Create a new plotline to visualize and expand upon your sequence of events in your story"
            ),
            shad.MenuItem(
                leading=ft.Icon(all_icons.get('plot_chart', 'error'), ft.Colors.PRIMARY, size=20), content="Plot Chart", 
                data="plot_chart", on_click=new_item_clicked_wrapper, close_on_click=True,
                tooltip="New Items and Equipment for your story", 
            ),  
            shad.MenuItem(
                content="Map",
                leading=ft.Icon(all_icons.get('map', 'error'), ft.Colors.PRIMARY, size=20), 
                trailing=ft.Icon(
                    ft.Icons.ERROR_OUTLINE_OUTLINED, ft.Colors.OUTLINE, size=14, 
                    tooltip=Tooltip("Drawing capabilities coming soon.")),
                data="map", on_click=new_item_clicked_wrapper, close_on_click=True,
                tooltip="Create a new Map to visualize the locations of your story and the layout of your world",
            ),
            shad.MenuItem(
                leading=ft.Icon(all_icons.get('radar_chart', 'error'), ft.Colors.PRIMARY, size=20), content="Radar Chart",
                data="radar_chart", on_click=new_item_clicked_wrapper, close_on_click=True,
                tooltip="Create a new world for your story. Choose from templates or create a default world."
            ),
            shad.MenuItem(
                leading=ft.Icon(all_icons.get('bar_chart', 'error'), ft.Colors.PRIMARY, size=20), content="Bar Chart",
                data="bar_chart", on_click=new_item_clicked_wrapper, close_on_click=True,
                tooltip="Create a new world for your story. Choose from templates or create a default world."
            ),
            shad.MenuItem(
                leading=ft.Icon(all_icons.get('connection_map', 'error'), ft.Colors.PRIMARY, size=20), content="Connection Map", 
                data="connection_map", on_click=new_item_clicked_wrapper, close_on_click=True,
                tooltip="Visualize the connections between the characters in your story"
            ),  
            shad.MenuItem(
                content="Canvas Board",
                leading=ft.Icon(all_icons.get('canvas_board', 'error'), ft.Colors.PRIMARY, size=20), 
                trailing=ft.Icon(
                    ft.Icons.ERROR_OUTLINE_OUTLINED, ft.Colors.OUTLINE, size=14, 
                    tooltip=Tooltip("Create a new Canvas Board to organize your panels and plan your story visually (coming soon)")),
                data="canvas_board", on_click=new_item_clicked_wrapper, close_on_click=True,
                disabled=True
            ),
            shad.MenuItem(
                leading=ft.Icon(all_icons.get('web_view', 'error'), ft.Colors.PRIMARY, size=20), content="Web View", 
                data="web_view", on_click=new_item_clicked_wrapper, close_on_click=True,
                tooltip="Embed external web content within your story",
                visible=False
            ),
            shad.Separator(margin=ft.Margin.symmetric(vertical=4)),
            ft.Row([ft.Text(f"Templates", style=ContextMenuTextStyle())], alignment=ft.MainAxisAlignment.CENTER, margin=ft.Margin.only(bottom=4)),
            shad.MenuItem(
                leading=ft.Icon(all_icons.get('character', 'error'), ft.Colors.PRIMARY, size=20), content="Character",
                data="character", on_click=new_item_clicked_wrapper, close_on_click=True,
                tooltip="Create a new character for your story."
            ),
            shad.MenuItem(
                leading=ft.Icon(all_icons.get('world', 'error'), ft.Colors.PRIMARY, size=20), content="World",
                data="world", on_click=new_item_clicked_wrapper, close_on_click=True,
                tooltip="Create a new world for your story."
            ),
            shad.MenuItem(
                leading=ft.Icon(all_icons.get('weapon', 'error'), ft.Colors.PRIMARY, size=20), content="Weapon", 
                data="weapon", on_click=new_item_clicked_wrapper, close_on_click=True,
                tooltip="New Items and Equipment for your story"
            ),  
            shad.MenuItem(
                leading=ft.Icon(all_icons.get('armor', 'error'), ft.Colors.PRIMARY, size=20), content="Armor", 
                data="armor", on_click=new_item_clicked_wrapper, close_on_click=True,
                tooltip="New Items and Equipment for your story"
            ),  
            shad.MenuItem(
                leading=ft.Icon(all_icons.get('item', 'error'), ft.Colors.PRIMARY, size=20), content="Item", 
                data="item", on_click=new_item_clicked_wrapper, close_on_click=True,
                tooltip="New Items and Equipment for your story"
            ),  
            shad.MenuItem(
                leading=ft.Icon(all_icons.get('macguffin', 'error'), ft.Colors.PRIMARY, size=20), content="MacGuffin", 
                data="macguffin", on_click=new_item_clicked_wrapper, close_on_click=True,
                tooltip="New Items and Equipment for your story"
            ),  
            shad.Separator(margin=ft.Margin.symmetric(vertical=4), visible=False),
            shad.MenuItem(
                content="Canvas Board",
                leading=ft.Icon(all_icons.get('canvas_board', 'error'), ft.Colors.PRIMARY, size=20), 
                data="canvas_board", on_click=new_item_clicked_wrapper, close_on_click=True,
                tooltip="Create a new Canvas Board to organize your panels and plan your story visually",
                disabled=True, visible=False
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
def RailFolder(folder: Folder, folder_path: str, story: Story, folder_color: str, load_directory_controls: callable, sort_method: str="alphabetical"):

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
            ft.Row([ft.Text(f"{folder.name}", style=ContextMenuTextStyle())], alignment=ft.MainAxisAlignment.CENTER, margin=ft.Margin.only(bottom=4)),
            NewItemPopover(new_item_clicked),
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
                on_click=toggle_open_notes,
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

        set_adding_new_item(True)
        

        set_new_item_tag(str(e.control.data))
        
        if new_item_tag == "canvas":
            ft.context.page.show_dialog(new_canvas_alert_dlg(ft.context.page, story, folder_path))
            return
        elif new_item_tag == "google_doc":
            return
            if not app.is_cloud_authed():
                ft.context.page.show_dialog(shad.Toast("Connect to Google Drive to create a new Google Doc", variant=shad.ToastVariant.DESTRUCTIVE))
                return

        set_hint_text(new_item_tag.capitalize().replace("_", " ").replace(":", " ") + " Name")

        # Expand and focus the tf (text field) for new item creation
        if expanded == False:
            set_expanded(True)
            folder.__setattr__('expanded', expanded)

        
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
            actions=[
                shad.Button("Cancel", on_click=lambda: ft.context.page.pop_dialog(), color=ft.Colors.ERROR, variant=shad.ButtonVariant.OUTLINE, size=shad.ButtonSize.SM),
                shad.Button(f"Delete {folder.name}", on_click=_delete_confirmed, variant=shad.ButtonVariant.DESTRUCTIVE, size=shad.ButtonSize.SM),
            ]
        )
        ft.context.page.show_dialog(dlg)
        

    # Called when a widget is dragged and dropped into this directory
    async def on_drag_accept(e: ft.DragTargetEvent):
        ''' Moves our widgets or folders into this directory from wherever they were '''
        
        draggable = e.page.get_control(e.src_id)

        # Check if the data is a RailFolder instance
        if isinstance(draggable.data, RailFolder):
            # Handle folder movement
            await move_folder(draggable.data, folder_path)
            return

        # Otherwise treat as a widget (RailFile) - data contains the widget ID
        widget = story.get_widget_by_id(draggable.data)

        if widget is None:
            print("Error: Widget not found for drag accept")
            return

        # Call the move file using the new directory path
        #await widget.move_file(new_directory=folder_path)

    async def move_folder(new_parent_path: str):
        ''' Moves a folder and all its contents to a new parent directory '''

        new_folder_path = os.path.join(new_parent_path, os.path.basename(folder_path))
        try:
            await story.move_folder(folder_path, new_folder_path)
        except (OSError, ValueError) as e:
            print(f"Error moving folder: {e}")
            return

    async def toggle_open_notes(e=None):
        set_show_notes(not show_notes)
        folder.__setattr__('notes', notes_tf_ref.current.value)
        if show_notes:
            await notes_tf_ref.current.focus()

    # Called when we need to reload this directory tile
    async def toggle_expansion_tile(e=None):
        set_expanded(not expanded)
        folder.__setattr__('expanded', expanded)

    
    async def update_notes(e=None):
        return
        #folder.notes = notes_text.value
        #expansion_tile.title.tooltip = Tooltip(message=folder.notes)
        #expansion_tile.title.update()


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
        value=folder.notes, on_blur=update_notes, width=300, autofocus=True,
        ref=notes_tf_ref,
        label=ft.Row([
            ft.Text(f"{folder.name} Notes"), 
            shad.Button(
                ft.Icon(ft.Icons.CLOSE, ft.Colors.OUTLINE, size=16), 
                height=24, size=shad.ButtonSize.SM, variant=shad.ButtonVariant.GHOST, 
                on_click=toggle_open_notes, gap=0
            )
        ], width=300, alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
        resizable=False,
    )



    show_notes, set_show_notes = ft.use_state(False)

    notes_popover = shad.Popover(
        ft.Container(),
        notes_text,
        open=show_notes,
        on_dismiss=toggle_open_notes,
    )

    sub_folder_controls = load_directory_controls(
        story=story,
        directory=folder_path,
        sort_method=sort_method,
    )

    context_menu = shad.ContextMenu(   # CM for opening menu when right clicking title of expansion tile
        HighlightButton(ft.Icon(ft.Icons.MORE_HORIZ, ft.Colors.ON_SURFACE_VARIANT)),
        items=menu_items(),
        open_on_tap=True,
        opacity=1 if show_cm else 0
    )

    expanded, set_expanded = ft.use_state(folder.expanded)
    

    # The expansiontile that will hold everything
    expansion_tile = ft.ExpansionTile(
        title=ft.GestureDetector(
            on_enter=lambda _: set_show_cm(True),
            on_exit=lambda: set_show_cm(False),
            content=shad.ContextMenu(
                content=ft.Container(
                    on_click=toggle_expansion_tile,
                    content=ft.Row(
                        [
                            ft.Icon(ft.Icons.FOLDER_OUTLINED, folder.color),  # icon
                            ft.Text(value=folder.name, weight=ft.FontWeight.BOLD, text_align="left", expand=True, overflow=ft.TextOverflow.ELLIPSIS),
                            notes_popover, # Shows the popover for the textarea for the notes
                            context_menu,
                        ], 
                        expand=True, spacing=6, 
                        tooltip=Tooltip(message=folder.notes)
                    ),
                ),
                items=menu_items(),
            )
        ),
        dense=True, min_tile_height=0,
        collapsed_shape=ft.RoundedRectangleBorder(radius=4),
        visual_density=ft.VisualDensity.COMPACT,
        expanded=expanded,
        tile_padding=ft.Padding(6, 2, 6, 2),
        icon_color=folder.color, 
        adaptive=True,
        controls_padding=ft.Padding(16, 0, 0, 0),       # Keeps all sub children indented slightly
        expanded_cross_axis_alignment=ft.CrossAxisAlignment.START,
        shape=ft.RoundedRectangleBorder(radius=4),
        on_change=lambda: folder.__setattr__('expanded', folder.expanded),
        controls=[new_item_tf, *sub_folder_controls],
        animation_style=ft.AnimationStyle(
            ft.Duration(milliseconds=100), ft.Duration(milliseconds=100), 
            ft.AnimationCurve.DECELERATE, ft.AnimationCurve.DECELERATE
        ),
    )    

    # Wrap in all in a drag target so we can drag to move widgets into different folders
    drag_target = ft.DragTarget(
        group="widgets",
        on_accept=on_drag_accept,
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
        data=folder,  # Store reference to this RailFolder for identification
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
    
    # Set the content
    return ft.GestureDetector(
        content=draggable,
        #on_enter=lambda: set_show_cm(True),
        #on_exit=lambda: set_show_cm(False),
        expand=True,
        mouse_cursor=ft.MouseCursor.CLICK,
    )

# TODO: Move, rename, delete folder all should be in story