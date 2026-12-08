'''
UI model for our active rail, which is stored at app.active_story.active_rail
Keeps consistent styling and width between different workspace rails, 
And gives us the correct rail on startup based on selected workspace
'''

import flet as ft
from contexts.contexts import AppContext, SettingsContext
from models.views.story import Story
from utils.load_directory import load_directory_controls
from styles.menu_item import MenuItemButton
from models.isolated_controls.column import IsolatedColumn
from models.isolated_controls.list_view import IsolatedListView
from utils.new_canvas import new_canvas_alert_dlg
from styles.snack_bar import SnackBar
import os
import flet_shadcn_ui as shad
import asyncio
from styles.tooltip import Tooltip
from styles.icons import widget_icons
from styles.text_styles import ContextMenuTextStyle

RAIL_RESIZER_WIDTH = 8

# Class is created in main on program startup
@ft.component
def TreeViewRail(story: Story):

    app = ft.use_context(AppContext)
    settings = ft.use_context(SettingsContext)
    page = ft.context.page
    
    
    # Called when a widget is dragged and dropped into this directory
    def move_widget_file(e: ft.DragTargetEvent, new_directory: str):
        ''' Moves our widgets or folders into this directory from wherever they were '''

        draggable = e.page.get_control(e.src_id)
        stop_highlight_rail()

        # Import RailFolder here to avoid circular imports
        from styles.rail_folder import RailFolder

        # Check if the data is a RailFolder instance
        if isinstance(draggable.data, RailFolder):
            # Handle folder movement
            page.run_task(_move_folder_to_directory, draggable.data, new_directory)
            return

        # Otherwise treat as a widget (RailFile) - data contains the widget ID
        widget = story.get_widget_by_id(draggable.data)

        if widget is None:
            print("Error, file not found.")
            return

        page.run_task(widget.move_file, new_directory)

    # Helper method to move a folder to a new directory
    async def _move_folder_to_directory(folder, new_directory: str):
        ''' Moves a folder and all its contents to a new directory '''

        new_folder_path = os.path.join(new_directory, os.path.basename(folder.full_path))
        try:
            if await story.move_folder(folder.full_path, new_folder_path):
                story.tree_view_rail.reload_rail()
        except (OSError, ValueError) as ex:
            page.show_dialog(shad.Toast(f"Error moving folder: {ex}", variant=shad.ToastVariant.DESTRUCTIVE))


    # Called when new category button or menu option is clicked
    async def new_item_clicked(e: ft.Event[ft.Control]):
        ''' Handles setting our textfield for new category creation '''

        tag = str(e.control.data)
        
        # Make textfield visible, reset its value, and give it right data for logic
        new_item_tf.visible = True
        new_item_tf.value = None
        new_item_tf.data = tag
        new_item_tf.error = None
        new_item_tf.label = None
        new_item_tf.icon = None

        if tag == "canvas":
            page.show_dialog(new_canvas_alert_dlg(page, story))
            return
        elif tag == "google_doc":
            if not app.is_cloud_authed():
                page.show_dialog(shad.Toast("Connect to Google Drive to create a new Google Doc", variant=shad.ToastVariant.DESTRUCTIVE))
                return

        hint_text = tag.capitalize().replace("_", " ") + " Name"
        new_item_tf.hint_text = hint_text

        # Open the textfield early since we have to wait for async close menu
        new_item_tf.update()
        await directory_view.scroll_to(offset=0, duration=200)
        directory_view.update()
        await asyncio.sleep(0.1)

        await new_item_tf.focus()
        
        

    # Called when clicking off the textfield and after submission
    def on_new_item_blur(e=None):
        new_item_tf.visible = False
        new_item_tf.update()


    # Called whenever we submit a new item (Chapter, note, category, etc.) via enter key
    async def submit_item(e=None):
        ''' Sets our state to submitting, and creates new item if unique. Father is either Plotline or arc for creating mini widgets '''

        # Grab our title from the textfield
        title = new_item_tf.value or ""

        # Protect against empty titles. They break things
        if title is None or title.strip() == "":
            return
        
        tag = new_item_tf.data
            
        if tag == "folder":
            await story.create_folder(name=title)
        else:
            await story.create_widget(title, tag)
            

        

            
    # Called when new character button or menu option is clicked
    def new_canvas_clicked(e: ft.Event=None):
        ''' Handles setting our textfield for new character creation '''

        # Close the menu (if ones is open), which will update the page as well
        page.show_dialog(new_canvas_alert_dlg(page, story))
        


    async def change_sort_method(e: ft.Event[ft.MenuItemButton]):
        sort_method = e.control.data
        app.update_settings_data(**{'story': {'rail_sort_method': sort_method}})
        story.tree_view_rail.reload_rail()

    def new_item_options() -> list[ft.Control]:

        

        return [
            ft.Row([ft.Text(f"Widgets", style=ContextMenuTextStyle())], alignment=ft.MainAxisAlignment.CENTER, margin=ft.Margin.only(bottom=4)),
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
            ft.Row([ft.Text(f"Templates", style=ContextMenuTextStyle())], alignment=ft.MainAxisAlignment.CENTER, margin=ft.Margin.only(bottom=4)),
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


    def sort_options() -> list[ft.Control]:
        return [
            ft.Row([ft.Text(f"Sort", style=ContextMenuTextStyle())], alignment=ft.MainAxisAlignment.CENTER, margin=ft.Margin.only(bottom=4)),
             
            shad.MenuItem(
                leading=ft.Icon(ft.Icons.SORT_BY_ALPHA_OUTLINED, ft.Colors.PRIMARY, size=20), content="Alphabetical", 
                trailing="Desc",
                on_click=change_sort_method, close_on_click=True, data="alphabetical", 
            ),  
            shad.MenuItem(
                leading=ft.Icon(ft.Icons.SORT_BY_ALPHA_OUTLINED, ft.Colors.PRIMARY, size=20), content="Alphabetical", 
                trailing="Asc",
                on_click=change_sort_method, close_on_click=True, data="alphabetical_reversed", 
            ),  
            shad.Separator(margin=ft.Margin.symmetric(vertical=4)),
            shad.MenuItem(
                leading=ft.Icon(ft.Icons.COLOR_LENS_OUTLINED, ft.Colors.PRIMARY, size=20), content="Color", 
                trailing="Desc",
                on_click=change_sort_method, close_on_click=True, data="color",
            ),
            shad.MenuItem(
                leading=ft.Icon(ft.Icons.COLOR_LENS_OUTLINED, ft.Colors.PRIMARY, size=20), content="Color", 
                trailing="Asc",
                on_click=change_sort_method, close_on_click=True, data="color_reversed",
            ),
            shad.Separator(margin=ft.Margin.symmetric(vertical=4)),
            shad.MenuItem(
                leading=ft.Icon(ft.Icons.UPDATE_OUTLINED, ft.Colors.PRIMARY, size=20), content="Creation Date", 
                trailing="Desc",
                on_click=change_sort_method, close_on_click=True, data="creation_date",
            ),
            shad.MenuItem(
                leading=ft.Icon(ft.Icons.UPDATE_OUTLINED, ft.Colors.PRIMARY, size=20), content="Creation Date", 
                trailing="Asc",
                on_click=change_sort_method, close_on_click=True, data="creation_date_reversed",
            ),
        ]
     

    def highlight_rail(_=None):
        ''' Changes our rails background to a transparent color on hover '''
        highlight_container.bgcolor = ft.Colors.with_opacity(0.1, ft.Colors.ON_SURFACE_VARIANT)
        highlight_container.update()

    def stop_highlight_rail(_=None):  
        ''' Changes our rails background back to normal when not hovering '''
        highlight_container.bgcolor = ft.Colors.with_opacity(0.0, ft.Colors.ON_SURFACE)
        highlight_container.update()
      

    # Reload our rail on startup

    
    def highlight_header_button(e: ft.Event[ft.GestureDetector]):
        e.control.content.bgcolor = ft.Colors.with_opacity(0.1, ft.Colors.ON_SURFACE)
        e.control.update()

    def unhighlight_header_button(e: ft.Event[ft.GestureDetector]):
        e.control.content.bgcolor = None
        e.control.update()


    header = ft.Row(
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
        alignment=ft.MainAxisAlignment.CENTER, spacing=20,
        controls=[
            shad.ContextMenu(
                ft.GestureDetector(
                    ft.Container(ft.Icon(ft.Icons.ADD_CIRCLE_OUTLINE_OUTLINED, ft.Colors.PRIMARY), border_radius=6, padding=6),
                    on_enter=highlight_header_button, on_exit=unhighlight_header_button, mouse_cursor=ft.MouseCursor.CLICK
                ),
                open_on_tap=True,
                items=new_item_options(),
            ),
            shad.ContextMenu(
                ft.GestureDetector(
                    ft.Container(ft.Icon(ft.Icons.SORT_OUTLINED, ft.Colors.PRIMARY), border_radius=6, padding=6),
                    on_enter=highlight_header_button, on_exit=unhighlight_header_button, mouse_cursor=ft.MouseCursor.CLICK
                ),
                open_on_tap=True,
                items=sort_options(),
            ),
        ]
    )


    # Textfield for creating new folders and widgets
    new_item_tf = ft.TextField(     
        hint_text="", data="",                 # Hint text and data tag for logic                      
        autofocus=True, dense=True,                 
        capitalization=ft.TextCapitalization.SENTENCES,     # Capitalize sentences for names
        visible=False,                                      # Hidden by default
        text_style=ft.TextStyle(
            size=14,
            color=ft.Colors.ON_SURFACE,
            weight=ft.FontWeight.BOLD,
        ),                         # Text style for consistency
        on_blur=on_new_item_blur,                      # Called when clicking off the textfield and after submitting
        on_submit=submit_item,                         # Called when enter is pressed and textfield is focused
        suffix_icon=ft.IconButton(
            ft.Icons.ADD_OUTLINED, ft.Colors.PRIMARY,
            on_click=submit_item,
            mouse_cursor="click",
        ),
        margin=ft.Margin.only(left=10, right=10, top=6),
    )

    directory_view = IsolatedListView(
        scroll=ft.ScrollMode.HIDDEN,
        spacing=0, 
        expand=True,
        controls=[new_item_tf] + load_directory_controls(
            story=story,
            directory=story.get_content_directory_path(),
            in_base_directory=True,
        )
    )


    # Add container to the bottom to make sure the drag target and gesture detector fill the rest of the space
    #directory_view.controls.append(
        #ft.Container(
            #shad.ContextMenu(
                #ft.Container(expand=True), # Force CM to work until bottom of page
                #expand=True,
                #items=new_item_options()
            #),
            #expand=True, 
            #min_height=page.height * 0.75,     # Min height for scroll padding
            #max_height=page.height
        #)
    #) 

    # Container for highlighting the rail when we would accept a dragged widget 
    highlight_container = ft.Container(
        border_radius=6, expand=True,
        content=ft.DragTarget(      # Accept the dragged widgets
            group="widgets", on_will_accept=highlight_rail, on_leave=stop_highlight_rail,
            content=directory_view,     # Our content is the content we built above
            on_accept=lambda e: move_widget_file(e, story.data.get('content_directory_path')),
            expand=True
        ),
    )


    # Called when resizing the active rail by dragging the resizer
    def resize_tree_view_rail(e: ft.DragUpdateEvent):
        ''' Responsible for altering the width of the active rail '''
        
        # Grab the new rail width value
        new_width = rail_width + int(e.local_delta.x)

        # Clamp width
        if new_width <= 120:
            new_width = 120
        elif new_width > ft.context.page.width / 2:
            new_width = ft.context.page.width / 2

        # Set the new value
        set_rail_width(new_width)

    rail_width, set_rail_width = ft.use_state(settings.tree_view_rail_width)

    # The actual resizer for the active rail (gesture detector)
    tree_view_rail_resizer = ft.GestureDetector(
        content=ft.Column(width=RAIL_RESIZER_WIDTH),
        mouse_cursor=ft.MouseCursor.RESIZE_LEFT_RIGHT,  # Show horizontal resize cursor when hovering over the resizer
        on_pan_update=resize_tree_view_rail, # Resize the active rail as app is dragging
        on_pan_end=lambda: settings.set_tree_view_width(rail_width),  # Save the resize when app is done dragging
        drag_interval=40,
        width=RAIL_RESIZER_WIDTH,
        visible=not ft.context.page.platform.is_mobile()
    )

    rail_container = ft.Container(
        alignment=ft.Alignment.TOP_CENTER,
        padding=ft.Padding.only(top=10, bottom=10),
        width=rail_width,
        animate_size=ft.Animation(500, ft.AnimationCurve.FAST_LINEAR_TO_SLOW_EASE_IN),
        animate=ft.Animation(500, ft.AnimationCurve.FAST_LINEAR_TO_SLOW_EASE_IN),
        bgcolor=ft.Colors.SURFACE,
        clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
        visible=not ft.context.page.platform.is_mobile(),
        border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
        border_radius=6,
        margin=ft.Margin.only(left=6, bottom=6),
        content=ft.Column(
            expand=True, spacing=0,
            controls=[
                header, 
                ft.Divider(thickness=2, leading_indent=8),
                highlight_container,
            ],
        )
    )

    # Set our content
    return ft.Row(
        spacing=0,
        tight=True,
        controls=[
            rail_container,
            tree_view_rail_resizer
        ]
    )
    
    
# Loads our directory conntrols when we mount the page
#def did_mount(self):
    #reload_rail()