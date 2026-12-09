import flet as ft
from models.views.story import Story, Folder
import os
import json
from styles.colors import colors
from utils.new_canvas import new_canvas_alert_dlg
import asyncio
import flet_shadcn_ui as shad
from styles.text_fields import TextField
from styles.highlight_button import HighlightButton
from styles.tooltip import Tooltip
from styles.buttons import PopupMenuButton, PopupMenuItem
from styles.icons import widget_icons
from styles.text_styles import ContextMenuTextStyle
from contexts.contexts import StoryContext, SettingsContext



# Expansion tile for all sub directories (folders) in a directory
@ft.component
def RailFolder(folder: Folder, folder_path: str, load_directory_controls: callable, sort_method: str="alphabetical"):
    #from utils.load_directory import load_directory_controls
        
    story: Story = ft.use_context(StoryContext)
    settings = ft.use_context(SettingsContext)

    show_cm, set_show_cm = ft.use_state(False)

    show_new_item, set_show_new_item = ft.use_state(False)
        

    def new_items() -> list[shad.MenuItem]:
        
        return [
            
            shad.MenuItem(      # Folders
                leading=ft.Icon(ft.Icons.FOLDER_OUTLINED, ft.Colors.PRIMARY, size=20), content="Folder", 
                data="folder", on_click=new_item_clicked, close_on_click=True,
                tooltip="Create a new folder to organize your story",
            ), 
            shad.MenuItem(      # Manuscripts
                leading=ft.Icon(widget_icons.get('google_doc', 'error'), ft.Colors.PRIMARY, size=20),
                content="Google Doc",
                data="google_doc", on_click=new_item_clicked, close_on_click=True,
                tooltip=Tooltip("Create a new google document for text chapters or scenes in your story"),
            ), 
            shad.MenuItem(      # Manuscripts
                leading=ft.Icon(widget_icons.get('manuscript', 'error'), ft.Colors.PRIMARY, size=20),
                content="Manuscript",
                data="manuscript", on_click=new_item_clicked, close_on_click=True,
                tooltip="Create a new manuscript for text chapters or scenes in your story",
            ), 
            
            shad.MenuItem(      
                leading=ft.Icon(widget_icons.get('note', 'error'), ft.Colors.PRIMARY, size=20), content="Note", 
                data="note", on_click=new_item_clicked, close_on_click=True,
                tooltip="Create a new note for Ideas, Themes, Research, Points of Interest, etc.",
            ), 
            shad.MenuItem(
                leading=ft.Icon(widget_icons.get('kanban', 'error'), ft.Colors.PRIMARY, size=20), content="Kanban",
                data="kanban", on_click=new_item_clicked, close_on_click=True,
                tooltip="Create a new Kanban board for your story."
            ),
            shad.MenuItem(
                leading=ft.Icon(widget_icons.get('plotline', 'error'), ft.Colors.PRIMARY, size=20), content="Plotline",
                data="plotline", on_click=new_item_clicked, close_on_click=True, 
                tooltip="Create a new plotline to visualize and expand upon your sequence of events in your story"
            ),
            shad.MenuItem(
                leading=ft.Icon(widget_icons.get('plot_chart', 'error'), ft.Colors.PRIMARY, size=20), content="Plot Chart", 
                data="plot_chart", on_click=new_item_clicked, close_on_click=True,
                tooltip="New Items and Equipment for your story", 
            ),  
            
            shad.MenuItem(
                content="Map",
                leading=ft.Icon(widget_icons.get('map', 'error'), ft.Colors.PRIMARY, size=20), 
                trailing=ft.Icon(
                    ft.Icons.ERROR_OUTLINE_OUTLINED, ft.Colors.OUTLINE, size=14, 
                    tooltip=Tooltip("Drawing capabilities coming soon.")),
                data="map", on_click=new_item_clicked, close_on_click=True,
                tooltip="Create a new Map to visualize the locations of your story and the layout of your world",
            ),
            shad.MenuItem(
                leading=ft.Icon(widget_icons.get('radar_chart', 'error'), ft.Colors.PRIMARY, size=20), content="Radar Chart",
                data="radar_chart", on_click=new_item_clicked, close_on_click=True,
                tooltip="Create a new world for your story. Choose from templates or create a default world."
            ),
            shad.MenuItem(
                leading=ft.Icon(widget_icons.get('bar_chart', 'error'), ft.Colors.PRIMARY, size=20), content="Bar Chart",
                data="bar_chart", on_click=new_item_clicked, close_on_click=True,
                tooltip="Create a new world for your story. Choose from templates or create a default world."
            ),
            shad.MenuItem(
                leading=ft.Icon(widget_icons.get('connection_map', 'error'), ft.Colors.PRIMARY, size=20), content="Connection Map", 
                data="connection_map", on_click=new_item_clicked, close_on_click=True,
                tooltip="Visualize the connections between the characters in your story"
            ),  
            shad.MenuItem(
                content="Canvas Board",
                leading=ft.Icon(widget_icons.get('canvas_board', 'error'), ft.Colors.PRIMARY, size=20), 
                trailing=ft.Icon(
                    ft.Icons.ERROR_OUTLINE_OUTLINED, ft.Colors.OUTLINE, size=14, 
                    tooltip=Tooltip("Create a new Canvas Board to organize your panels and plan your story visually (coming soon)")),
                data="canvas_board", on_click=new_item_clicked, close_on_click=True,
                disabled=True
            ),
            shad.MenuItem(
                leading=ft.Icon(widget_icons.get('web_view', 'error'), ft.Colors.PRIMARY, size=20), content="Web View", 
                data="web_view", on_click=new_item_clicked, close_on_click=True,
                tooltip="Embed external web content within your story",
                visible=False
            ),

            shad.Separator(margin=ft.Margin.symmetric(vertical=4)),
            ft.Row([ft.Text(f"Templates")], alignment=ft.MainAxisAlignment.CENTER, margin=ft.Margin.only(bottom=4)),
            shad.MenuItem(
                leading=ft.Icon(widget_icons.get('character', 'error'), ft.Colors.PRIMARY, size=20), content="Character",
                data="character", on_click=new_item_clicked, close_on_click=True,
                tooltip="Create a new character for your story."
            ),
            shad.MenuItem(
                leading=ft.Icon(widget_icons.get('world', 'error'), ft.Colors.PRIMARY, size=20), content="World",
                data="world", on_click=new_item_clicked, close_on_click=True,
                tooltip="Create a new world for your story."
            ),
            shad.MenuItem(
                leading=ft.Icon(widget_icons.get('weapon', 'error'), ft.Colors.PRIMARY, size=20), content="Weapon", 
                data="weapon", on_click=new_item_clicked, close_on_click=True,
                tooltip="New Items and Equipment for your story"
            ),  
            shad.MenuItem(
                leading=ft.Icon(widget_icons.get('armor', 'error'), ft.Colors.PRIMARY, size=20), content="Armor", 
                data="armor", on_click=new_item_clicked, close_on_click=True,
                tooltip="New Items and Equipment for your story"
            ),  
            shad.MenuItem(
                leading=ft.Icon(widget_icons.get('item', 'error'), ft.Colors.PRIMARY, size=20), content="Item", 
                data="item", on_click=new_item_clicked, close_on_click=True,
                tooltip="New Items and Equipment for your story"
            ),  
            shad.MenuItem(
                leading=ft.Icon(widget_icons.get('macguffin', 'error'), ft.Colors.PRIMARY, size=20), content="MacGuffin", 
                data="macguffin", on_click=new_item_clicked, close_on_click=True,
                tooltip="New Items and Equipment for your story"
            ),  


            shad.Separator(margin=ft.Margin.symmetric(vertical=4), visible=False),
            ft.Row(
                [
                    ft.Text(f"Comic", italic=True),
                    ft.Text("(coming soon)", italic=True, color=ft.Colors.OUTLINE)
                ], 
                alignment=ft.MainAxisAlignment.CENTER, margin=ft.Margin.only(bottom=4),
                visible=False
            ),
            shad.MenuItem(
                content="Canvas",
                leading=ft.Icon(widget_icons.get('canvas', 'error'), ft.Colors.PRIMARY, size=20),
                data="canvas", on_click=new_item_clicked, close_on_click=True,
                tooltip="Create a new Canvas for sketching, drawing, or visual note taking",
                disabled=True, visible=False
            ),
            shad.MenuItem(
                content="Canvas Board",
                leading=ft.Icon(widget_icons.get('canvas_board', 'error'), ft.Colors.PRIMARY, size=20), 
                data="canvas_board", on_click=new_item_clicked, close_on_click=True,
                tooltip="Create a new Canvas Board to organize your panels and plan your story visually",
                disabled=True, visible=False
            ),
            shad.MenuItem(
                leading=ft.Icon(widget_icons.get('comic_preview', 'error'), ft.Colors.PRIMARY, size=20), content="Comic Preview", 
                data="comic_preview", on_click=new_item_clicked, close_on_click=True,
                tooltip="Preview the panels in your story as a comic strip",
                disabled=True, visible=False
            ),
        ]


    # Called when right clicking over our expansion tile
    def menu_items() -> list[ft.Control]:
        ''' Returns our built in menu options all tree view rails have, and any additional ones passed in '''

        def toggle_new_popover(e=None):
            new_popover.open = not new_popover.open
            new_popover.update()

        def toggle_color_popover(e=None):
            color_popover.open = not color_popover.open
            color_popover.update()
            
        # Add our remaining built in options: rename, color change, delete
        return [
            ft.Row([ft.Text(f"{folder.name}", style=ContextMenuTextStyle())], alignment=ft.MainAxisAlignment.CENTER, margin=ft.Margin.only(bottom=4)),
            new_popover := shad.Popover(
                shad.MenuItem(
                    leading=ft.Icon(ft.Icons.ADD_CIRCLE_OUTLINE_OUTLINED, ft.Colors.PRIMARY, size=20),
                    content=ft.Row([ft.Text("New"), ft.Icon(ft.Icons.ARROW_RIGHT, ft.Colors.OUTLINE, size=16)], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                    on_click=toggle_new_popover,
                    close_on_click=False,
                ),
                ft.Column(new_items(), tight=True, spacing=0, width=165, height=min(375, ft.context.page.height * 0.45), scroll=ft.ScrollMode.AUTO),
            ),
                
            #shad.Separator(margin=ft.Margin.symmetric(vertical=4)),
            color_popover := shad.Popover(
                shad.MenuItem(
                    leading=ft.Icon(ft.Icons.COLOR_LENS_OUTLINED, folder.color, size=20),
                    content=ft.Row([ft.Text("Color"), ft.Icon(ft.Icons.ARROW_RIGHT, ft.Colors.OUTLINE, size=16)], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                    on_click=toggle_color_popover,
                    close_on_click=False,
                ),
                ft.Column(_get_color_options(), tight=True, spacing=0, width=100, height=min(375, ft.context.page.height * 0.45), scroll=ft.ScrollMode.AUTO)
            ), 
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
    async def new_item_clicked(folder, e: ft.Event[ft.Control]):
        ''' Shows the textfield for creating new item. Requires what type of item (folder, chapter, note, etc.) '''

        tag = str(e.control.data)
                
        # Make textfield visible, reset its value, and give it right data for logic
        new_item_tf.visible = True
        new_item_tf.value = None
        new_item_tf.data = tag
        new_item_tf.error = None
        new_item_tf.label = None
        new_item_tf.icon = None
        
        if tag == "canvas":
            ft.context.page.show_dialog(new_canvas_alert_dlg(ft.context.page, story, folder_path))
            return
        elif tag == "google_doc":
            return
            if not app.is_cloud_authed():
                ft.context.page.show_dialog(shad.Toast("Connect to Google Drive to create a new Google Doc", variant=shad.ToastVariant.DESTRUCTIVE))
                return

        hint_text = tag.capitalize().replace("_", " ").replace(":", " ") + " Name"

        # Expand and focus the tf (text field) for new item creation
        if expansion_tile.expanded == False:
            expansion_tile.expanded = True
            expansion_tile.update()
            folder.__setattr__('expanded', not expansion_tile.expanded)

        new_item_tf.hint_text = hint_text
        new_item_tf.visible = True
        new_item_tf.update()
        await new_item_tf.focus()

    # Called whenever we submit a new item (Chapter, note, category, etc.) via enter key
    async def submit_item(e):
        ''' Sets our state to submitting, and creates new item if unique. Father is either Plotline or arc for creating mini widgets '''

        # Grab our title from the textfield
        title = new_item_tf.value or ""

        # Protect against empty titles. They break things
        if not title.strip():
            return
        
        tag = new_item_tf.data
            
        if tag == "folder":
            await story.create_folder(title, folder_path, color=settings.default_folder_color)
        else:
            await story.create_widget(title, tag, folder_path)

        ft.context.page.pop_dialog()  
        

    # Called when rename button is clicked
    async def rename_clicked(folder, e):

        # Track if our name is unique for checks, and if we're submitting or not
        folder.is_unique = True
        folder.are_submitting = False
       

        # Called everytime a change in textbox occurs
        def _name_check(e):
            ''' Checks if the name is unique within its type of widget '''

            nonlocal text_field

            # Grab the new name
            new_name = text_field.value.rstrip()

            # Set submitting to false, and unique to True
            folder.are_submitting = False
            folder.is_unique = True

            for key in story.data['folders'].keys():

                # If there is no change, skip the checks
                if new_name == folder.name:
                    break

                # Give us our would-be path to compare
                new_key = os.path.normpath(folder_path[:folder_path.rfind("\\")+1] + new_name)
                new_key = new_key.rstrip()  # Remove trailing spaces for folder names
                
                if os.path.normcase(os.path.normpath(key)) == os.path.normcase(os.path.normpath(new_key)):
                    
                    folder.is_unique = False

            # Give us our error text if not unique
            if not folder.is_unique:
                text_field.error_text = "Folder name already exists"
            else:
                text_field.error_text = None

            text_field.update()


        # Called when submitting our textfield.
        async def _submit_name(e):
            ''' Checks that we're unique and renames the widget if so. on_blur is auto called after this, so we handle that as well '''

            nonlocal text_field

            # Get our name and check if its unique
            new_name = text_field.value
            
            # Set submitting to True
            folder.are_submitting = True

            # If it is, call the rename function. It will do everything else
            if folder.is_unique:

                new_path = folder_path[:folder_path.rfind("\\")+1] + new_name
                
                story.rename_folder(
                    old_path=folder_path,
                    new_path=new_path
                )
                story.tree_view_rail.reload_rail()
                ft.context.page.pop_dialog()
                   
                
            # Otherwise make sure we show our error
            else:
                text_field.error = "Folder name already exists"
                await text_field.focus()                                  # Auto focus the textfield
                text_field.update()
                
        # Our text field that our functions use for renaming and referencing
        text_field = shad.Input(
            value=folder.name, 
            autofocus=True, 
            on_submit=_submit_name,
            on_change=_name_check, 
        )

        dlg = shad.Dialog(
            title=f"Rename '{folder.name}'",
            content=text_field,
            actions=[
                shad.Button("Cancel", on_click=lambda: ft.context.page.pop_dialog(), color=ft.Colors.ERROR, variant=shad.ButtonVariant.OUTLINE, size=shad.ButtonSize.SM),
                shad.Button("Submit", on_click=_submit_name, color=ft.Colors.PRIMARY, variant=shad.ButtonVariant.OUTLINE, size=shad.ButtonSize.SM),
            ],
        )

        ft.context.page.show_dialog(dlg)


    def _get_color_options() -> list[ft.Control]:
        ''' Returns a list of all available colors for icon changing '''

        # Called when a color option is clicked on popup menu to change icon color
        async def _change_icon_color(e):
            ''' Passes in our kwargs to the widget, and applies the updates '''
            color = e.control.data  

            # Change the data
            await story.update_folder_data(folder_path, 'color', color)
            
            # Change our icon to match, apply the update
            story.tree_view_rail.reload_rail()

        # List for our colors when formatted
        color_controls = [] 

        # Create our controls for our color options
        for color in colors:
            color_controls.append(
                shad.MenuItem(
                    content=ft.Icon(ft.Icons.CIRCLE, color=color, size=20),
                    on_click=_change_icon_color, close_on_click=True, data=color,
                    expand=True
                )
            )

        return color_controls
       
    
    # Called when the delete button is clicked in the menu options
    async def _delete_clicked(e):
        ''' Deletes this file from the story '''

        def _delete_confirmed(e=None):
            ''' Deletes the widget after confirmation '''

            ft.context.page.pop_dialog()
            story.delete_folder(folder_path)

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
    async def on_drag_accept(folder, e: ft.DragTargetEvent):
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
        if show_notes:
            await notes_text.focus()

    # Called when we need to reload this directory tile
    async def open_expansion_tile(e=None):
        expansion_tile.expanded = not expansion_tile.expanded
        expansion_tile.update()
        folder.__setattr__('expanded', expansion_tile.expanded)

    
    async def update_notes(e=None):
        return
        #folder.notes = notes_text.value
        #expansion_tile.title.tooltip = Tooltip(message=folder.notes)
        #expansion_tile.title.update()


    adding_new_item, set_adding_new_item = ft.use_state(False)

    new_item_tf = ft.TextField(     
        hint_text="", data="",                 # Hint text and data tag for logic                      
        autofocus=True, dense=True,                 
        capitalization=ft.TextCapitalization.SENTENCES,     # Capitalize sentences for names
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

    

    # The expansiontile that will hold everything
    expansion_tile = ft.ExpansionTile(
        title=ft.GestureDetector(
            on_enter=lambda _: set_show_cm(True),
            on_exit=lambda: set_show_cm(False),
            content=shad.ContextMenu(
                content=ft.Container(
                    on_click=open_expansion_tile,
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
        expanded=folder.expanded,
        tile_padding=ft.Padding(6, 2, 6, 2),
        icon_color=folder.color, adaptive=True,
        controls_padding=ft.Padding(16, 0, 0, 0),       # Keeps all sub children indented slightly
        expanded_cross_axis_alignment=ft.CrossAxisAlignment.START,
        shape=ft.RoundedRectangleBorder(radius=4),
        on_change=lambda: folder.__setattr__('expanded', expansion_tile.expanded),
        controls=[new_item_tf] + sub_folder_controls,
        animation_style=ft.AnimationStyle(
            ft.Duration(milliseconds=100), ft.Duration(milliseconds=100), 
            ft.AnimationCurve.DECELERATE, ft.AnimationCurve.DECELERATE
        ),
    )    

    # Wrap in all in a drag target so we can drag to move widgets into different folders
    drag_target = ft.DragTarget(
        group="widgets",
        on_accept=on_drag_accept,
        content=ft.Container(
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
        on_enter=lambda: set_show_cm(True),
        on_exit=lambda: set_show_cm(False),
    )

# TODO: Move, rename, delete folder all should be in story