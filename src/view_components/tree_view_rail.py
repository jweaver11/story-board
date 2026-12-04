'''
UI model for our active rail, which is stored at app.active_story.active_rail
Keeps consistent styling and width between different workspace rails, 
And gives us the correct rail on startup based on selected workspace
'''

import flet as ft
from models.app import app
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

# Class is created in main on program startup
class TreeViewRail(ft.Container):
    
    # Constructor
    def __init__(self, story: Story):
    
        self.story = story  # Store the story reference
  
        # Consistent styling for all our rails
        super().__init__(
            alignment=ft.Alignment.TOP_CENTER,
            padding=ft.Padding.only(top=10, bottom=10),
            width=app.settings.get('story', {}).get('tree_view_rail_width', 250),
            animate_size=ft.Animation(500, ft.AnimationCurve.FAST_LINEAR_TO_SLOW_EASE_IN),
            animate=ft.Animation(500, ft.AnimationCurve.FAST_LINEAR_TO_SLOW_EASE_IN),
            bgcolor=ft.Colors.SURFACE,
            clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
            visible=not ft.context.page.platform.is_mobile(),
            border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
            border_radius=6,
            margin=ft.Margin.only(left=6, bottom=6),
        )

        self.new_item_tf: ft.TextField  # TextField for adding new items
        self.highlight_container: ft.Container  # Container used to highlight the rail during drag-and-drop operations
        self.directory_view: IsolatedListView   # List that holds our directory controls

    def is_isolated(self):
        return True
        
    # Called when a new workspace is selected
    def reload_rail(self, update: bool=True):
        ''' Clears the directory view to reload its controls to maintain persistance for scroll positions '''

        self.directory_view.controls.clear()

        self.directory_view.controls.append(self.new_item_tf)
        self.directory_view.controls.extend(
            load_directory_controls(
                story=self.story,
                directory=self.story.data.get('content_directory_path'),
                in_base_directory=True,
            )
        )

        # Add container to the bottom to make sure the drag target and gesture detector fill the rest of the space
        #self.directory_view.controls.append(
            #ft.Container(
                #shad.ContextMenu(
                    #ft.Container(expand=True), # Force CM to work until bottom of page
                    #expand=True,
                    #items=self.new_item_options()
                #),
                #expand=True, 
                #min_height=self.page.height * 0.75,     # Min height for scroll padding
                #max_height=self.page.height
            #)
        #)

        if update:
            self.update()
        
        
    
    # Called when a widget is dragged and dropped into this directory
    def move_widget_file(self, e: ft.DragTargetEvent, new_directory: str):
        ''' Moves our widgets or folders into this directory from wherever they were '''

        draggable = e.page.get_control(e.src_id)
        self.stop_highlight_rail()

        # Import RailFolder here to avoid circular imports
        from styles.rail_folder import RailFolder

        # Check if the data is a RailFolder instance
        if isinstance(draggable.data, RailFolder):
            # Handle folder movement
            self.page.run_task(self._move_folder_to_directory, draggable.data, new_directory)
            return

        # Otherwise treat as a widget (RailFile) - data contains the widget ID
        widget = self.story.get_widget_by_id(draggable.data)

        if widget is None:
            print("Error, file not found.")
            return

        self.page.run_task(widget.move_file, new_directory)

    # Helper method to move a folder to a new directory
    async def _move_folder_to_directory(self, folder, new_directory: str):
        ''' Moves a folder and all its contents to a new directory '''

        new_folder_path = os.path.join(new_directory, os.path.basename(folder.full_path))
        try:
            if await self.story.move_folder(folder.full_path, new_folder_path):
                self.story.tree_view_rail.reload_rail()
        except (OSError, ValueError) as ex:
            self.page.show_dialog(shad.Toast(f"Error moving folder: {ex}", variant=shad.ToastVariant.DESTRUCTIVE))


    # Called when new category button or menu option is clicked
    async def new_item_clicked(self, e: ft.Event[ft.Control]):
        ''' Handles setting our textfield for new category creation '''

        tag = str(e.control.data)
        
        # Make textfield visible, reset its value, and give it right data for logic
        self.new_item_tf.visible = True
        self.new_item_tf.value = None
        self.new_item_tf.data = tag
        self.new_item_tf.error = None
        self.new_item_tf.label = None
        self.new_item_tf.icon = None

        if tag == "canvas":
            self.page.show_dialog(new_canvas_alert_dlg(self.page, self.story))
            return
        elif tag == "google_doc":
            if not app.is_cloud_authed():
                self.page.show_dialog(shad.Toast("Connect to Google Drive to create a new Google Doc", variant=shad.ToastVariant.DESTRUCTIVE))
                return

        hint_text = tag.capitalize().replace("_", " ") + " Name"
        self.new_item_tf.hint_text = hint_text

        # Open the textfield early since we have to wait for async close menu
        self.new_item_tf.update()
        await self.directory_view.scroll_to(offset=0, duration=200)
        self.directory_view.update()
        await asyncio.sleep(0.1)

        await self.new_item_tf.focus()
        
        

    # Called when clicking off the textfield and after submission
    def on_new_item_blur(self, e=None):
        self.new_item_tf.visible = False
        self.new_item_tf.update()


    # Called whenever we submit a new item (Chapter, note, category, etc.) via enter key
    async def submit_item(self, e=None):
        ''' Sets our state to submitting, and creates new item if unique. Father is either Plotline or arc for creating mini widgets '''

        # Grab our title from the textfield
        title = self.new_item_tf.value or ""

        # Protect against empty titles. They break things
        if title is None or title.strip() == "":
            return
        
        tag = self.new_item_tf.data
            
        if tag == "folder":
            await self.story.create_folder(name=title)
        else:
            await self.story.create_widget(title, tag)
            

        

            
    # Called when new character button or menu option is clicked
    def new_canvas_clicked(self, e: ft.Event=None):
        ''' Handles setting our textfield for new character creation '''

        # Close the menu (if ones is open), which will update the page as well
        self.page.show_dialog(new_canvas_alert_dlg(self.page, self.story))
        


    async def change_sort_method(self, e: ft.Event[ft.MenuItemButton]):
        sort_method = e.control.data
        app.update_settings_data(**{'story': {'rail_sort_method': sort_method}})
        self.story.tree_view_rail.reload_rail()

    def new_item_options(self) -> list[ft.Control]:

        

        return [
            ft.Row([ft.Text(f"Widgets", style=ContextMenuTextStyle())], alignment=ft.MainAxisAlignment.CENTER, margin=ft.Margin.only(bottom=4)),
            shad.MenuItem(      # Folders
                leading=ft.Icon(ft.Icons.FOLDER_OUTLINED, ft.Colors.PRIMARY, size=20), content="Folder", 
                data="folder", on_click=self.new_item_clicked, close_on_click=True,
                tooltip="Create a new folder to organize your story",
            ), 
            shad.MenuItem(      # Manuscripts
                leading=ft.Icon(widget_icons.get('google_doc', 'error'), ft.Colors.PRIMARY, size=20),
                content="Google Doc",
                data="google_doc", on_click=self.new_item_clicked, close_on_click=True,
                tooltip=Tooltip("Create a new google document for text chapters or scenes in your story"),
            ), 
            shad.MenuItem(      # Manuscripts
                leading=ft.Icon(widget_icons.get('manuscript', 'error'), ft.Colors.PRIMARY, size=20),
                content="Manuscript",
                data="manuscript", on_click=self.new_item_clicked, close_on_click=True,
                tooltip="Create a new manuscript for text chapters or scenes in your story",
            ), 
            
            shad.MenuItem(      
                leading=ft.Icon(widget_icons.get('note', 'error'), ft.Colors.PRIMARY, size=20), content="Note", 
                data="note", on_click=self.new_item_clicked, close_on_click=True,
                tooltip="Create a new note for Ideas, Themes, Research, Points of Interest, etc.",
            ), 
            shad.MenuItem(
                leading=ft.Icon(widget_icons.get('kanban', 'error'), ft.Colors.PRIMARY, size=20), content="Kanban",
                data="kanban", on_click=self.new_item_clicked, close_on_click=True,
                tooltip="Create a new Kanban board for your story."
            ),
            shad.MenuItem(
                leading=ft.Icon(widget_icons.get('plotline', 'error'), ft.Colors.PRIMARY, size=20), content="Plotline",
                data="plotline", on_click=self.new_item_clicked, close_on_click=True, 
                tooltip="Create a new plotline to visualize and expand upon your sequence of events in your story"
            ),
            shad.MenuItem(
                leading=ft.Icon(widget_icons.get('plot_chart', 'error'), ft.Colors.PRIMARY, size=20), content="Plot Chart", 
                data="plot_chart", on_click=self.new_item_clicked, close_on_click=True,
                tooltip="New Items and Equipment for your story", 
            ),  
            
            
            shad.MenuItem(
                content="Map",
                leading=ft.Icon(widget_icons.get('map', 'error'), ft.Colors.PRIMARY, size=20), 
                trailing=ft.Icon(
                    ft.Icons.ERROR_OUTLINE_OUTLINED, ft.Colors.OUTLINE, size=14, 
                    tooltip=Tooltip("Drawing capabilities coming soon.")),
                data="map", on_click=self.new_item_clicked, close_on_click=True,
                tooltip="Create a new Map to visualize the locations of your story and the layout of your world",
            ),
            shad.MenuItem(
                leading=ft.Icon(widget_icons.get('radar_chart', 'error'), ft.Colors.PRIMARY, size=20), content="Radar Chart",
                data="radar_chart", on_click=self.new_item_clicked, close_on_click=True,
                tooltip="Create a new world for your story. Choose from templates or create a default world."
            ),
            shad.MenuItem(
                leading=ft.Icon(widget_icons.get('bar_chart', 'error'), ft.Colors.PRIMARY, size=20), content="Bar Chart",
                data="bar_chart", on_click=self.new_item_clicked, close_on_click=True,
                tooltip="Create a new world for your story. Choose from templates or create a default world."
            ),
            shad.MenuItem(
                leading=ft.Icon(widget_icons.get('connection_map', 'error'), ft.Colors.PRIMARY, size=20), content="Connection Map", 
                data="connection_map", on_click=self.new_item_clicked, close_on_click=True,
                tooltip="Visualize the connections between the characters in your story"
            ),  
            shad.MenuItem(
                content="Canvas Board",
                leading=ft.Icon(widget_icons.get('canvas_board', 'error'), ft.Colors.PRIMARY, size=20), 
                trailing=ft.Icon(
                    ft.Icons.ERROR_OUTLINE_OUTLINED, ft.Colors.OUTLINE, size=14, 
                    tooltip=Tooltip("Create a new Canvas Board to organize your panels and plan your story visually (coming soon)")),
                data="canvas_board", on_click=self.new_item_clicked, close_on_click=True,
                disabled=True
            ),
            shad.MenuItem(
                leading=ft.Icon(widget_icons.get('web_view', 'error'), ft.Colors.PRIMARY, size=20), content="Web View", 
                data="web_view", on_click=self.new_item_clicked, close_on_click=True,
                tooltip="Embed external web content within your story",
                visible=False
            ),
            shad.Separator(margin=ft.Margin.symmetric(vertical=4)),
            ft.Row([ft.Text(f"Templates", style=ContextMenuTextStyle())], alignment=ft.MainAxisAlignment.CENTER, margin=ft.Margin.only(bottom=4)),
            shad.MenuItem(
                leading=ft.Icon(widget_icons.get('character', 'error'), ft.Colors.PRIMARY, size=20), content="Character",
                data="character", on_click=self.new_item_clicked, close_on_click=True,
                tooltip="Create a new character for your story."
            ),
            shad.MenuItem(
                leading=ft.Icon(widget_icons.get('world', 'error'), ft.Colors.PRIMARY, size=20), content="World",
                data="world", on_click=self.new_item_clicked, close_on_click=True,
                tooltip="Create a new world for your story."
            ),
            shad.MenuItem(
                leading=ft.Icon(widget_icons.get('weapon', 'error'), ft.Colors.PRIMARY, size=20), content="Weapon", 
                data="weapon", on_click=self.new_item_clicked, close_on_click=True,
                tooltip="New Items and Equipment for your story"
            ),  
            shad.MenuItem(
                leading=ft.Icon(widget_icons.get('armor', 'error'), ft.Colors.PRIMARY, size=20), content="Armor", 
                data="armor", on_click=self.new_item_clicked, close_on_click=True,
                tooltip="New Items and Equipment for your story"
            ),  
            shad.MenuItem(
                leading=ft.Icon(widget_icons.get('item', 'error'), ft.Colors.PRIMARY, size=20), content="Item", 
                data="item", on_click=self.new_item_clicked, close_on_click=True,
                tooltip="New Items and Equipment for your story"
            ),  
            shad.MenuItem(
                leading=ft.Icon(widget_icons.get('macguffin', 'error'), ft.Colors.PRIMARY, size=20), content="MacGuffin", 
                data="macguffin", on_click=self.new_item_clicked, close_on_click=True,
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
                data="canvas", on_click=self.new_item_clicked, close_on_click=True,
                tooltip="Create a new Canvas for sketching, drawing, or visual note taking",
                disabled=True, visible=False
            ),
            shad.MenuItem(
                content="Canvas Board",
                leading=ft.Icon(widget_icons.get('canvas_board', 'error'), ft.Colors.PRIMARY, size=20), 
                data="canvas_board", on_click=self.new_item_clicked, close_on_click=True,
                tooltip="Create a new Canvas Board to organize your panels and plan your story visually",
                disabled=True, visible=False
            ),
            shad.MenuItem(
                leading=ft.Icon(widget_icons.get('comic_preview', 'error'), ft.Colors.PRIMARY, size=20), content="Comic Preview", 
                data="comic_preview", on_click=self.new_item_clicked, close_on_click=True,
                tooltip="Preview the panels in your story as a comic strip",
                disabled=True, visible=False
            ),
        ]


    def sort_options(self) -> list[ft.Control]:
        return [
            ft.Row([ft.Text(f"Sort", style=ContextMenuTextStyle())], alignment=ft.MainAxisAlignment.CENTER, margin=ft.Margin.only(bottom=4)),
             
            shad.MenuItem(
                leading=ft.Icon(ft.Icons.SORT_BY_ALPHA_OUTLINED, ft.Colors.PRIMARY, size=20), content="Alphabetical", 
                trailing="Desc",
                on_click=self.change_sort_method, close_on_click=True, data="alphabetical", 
            ),  
            shad.MenuItem(
                leading=ft.Icon(ft.Icons.SORT_BY_ALPHA_OUTLINED, ft.Colors.PRIMARY, size=20), content="Alphabetical", 
                trailing="Asc",
                on_click=self.change_sort_method, close_on_click=True, data="alphabetical_reversed", 
            ),  
            shad.Separator(margin=ft.Margin.symmetric(vertical=4)),
            shad.MenuItem(
                leading=ft.Icon(ft.Icons.COLOR_LENS_OUTLINED, ft.Colors.PRIMARY, size=20), content="Color", 
                trailing="Desc",
                on_click=self.change_sort_method, close_on_click=True, data="color",
            ),
            shad.MenuItem(
                leading=ft.Icon(ft.Icons.COLOR_LENS_OUTLINED, ft.Colors.PRIMARY, size=20), content="Color", 
                trailing="Asc",
                on_click=self.change_sort_method, close_on_click=True, data="color_reversed",
            ),
            shad.Separator(margin=ft.Margin.symmetric(vertical=4)),
            shad.MenuItem(
                leading=ft.Icon(ft.Icons.UPDATE_OUTLINED, ft.Colors.PRIMARY, size=20), content="Creation Date", 
                trailing="Desc",
                on_click=self.change_sort_method, close_on_click=True, data="creation_date",
            ),
            shad.MenuItem(
                leading=ft.Icon(ft.Icons.UPDATE_OUTLINED, ft.Colors.PRIMARY, size=20), content="Creation Date", 
                trailing="Asc",
                on_click=self.change_sort_method, close_on_click=True, data="creation_date_reversed",
            ),
        ]
     

    def highlight_rail(self, _=None):
        ''' Changes our rails background to a transparent color on hover '''
        self.highlight_container.bgcolor = ft.Colors.with_opacity(0.1, ft.Colors.ON_SURFACE_VARIANT)
        self.highlight_container.update()

    def stop_highlight_rail(self, _=None):  
        ''' Changes our rails background back to normal when not hovering '''
        self.highlight_container.bgcolor = ft.Colors.with_opacity(0.0, ft.Colors.ON_SURFACE)
        self.highlight_container.update()
      
   

    # Reload our rail on startup
    def build(self):
        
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
                    items=self.new_item_options(),
                ),
                shad.ContextMenu(
                    ft.GestureDetector(
                        ft.Container(ft.Icon(ft.Icons.SORT_OUTLINED, ft.Colors.PRIMARY), border_radius=6, padding=6),
                        on_enter=highlight_header_button, on_exit=unhighlight_header_button, mouse_cursor=ft.MouseCursor.CLICK
                    ),
                    open_on_tap=True,
                    items=self.sort_options(),
                ),
            ]
        )


        # Textfield for creating new folders and widgets
        self.new_item_tf = ft.TextField(     
            hint_text="", data="",                 # Hint text and data tag for logic                      
            autofocus=True, dense=True,                 
            capitalization=ft.TextCapitalization.SENTENCES,     # Capitalize sentences for names
            visible=False,                                      # Hidden by default
            text_style=ft.TextStyle(
                size=14,
                color=ft.Colors.ON_SURFACE,
                weight=ft.FontWeight.BOLD,
            ),                         # Text style for consistency
            on_blur=self.on_new_item_blur,                      # Called when clicking off the textfield and after submitting
            on_submit=self.submit_item,                         # Called when enter is pressed and textfield is focused
            suffix_icon=ft.IconButton(
                ft.Icons.ADD_OUTLINED, ft.Colors.PRIMARY,
                on_click=self.submit_item,
                mouse_cursor="click",
            ),
            margin=ft.Margin.only(left=10, right=10, top=6),
        )

        self.directory_view = IsolatedListView(
            scroll=ft.ScrollMode.HIDDEN,
            spacing=0, 
            expand=True,
            controls=[] # We'll load them when we're done building
        )

        # Container for highlighting the rail when we would accept a dragged widget 
        self.highlight_container = ft.Container(
            border_radius=6, expand=True,
            content=ft.DragTarget(      # Accept the dragged widgets
                group="widgets", on_will_accept=self.highlight_rail, on_leave=self.stop_highlight_rail,
                content=self.directory_view,     # Our content is the content we built above
                on_accept=lambda e: self.move_widget_file(e, self.story.data.get('content_directory_path')),
                expand=True
            ),
        )

        # Set our content
        self.content = ft.Column(
            expand=True, spacing=0,
            controls=[
                header, 
                ft.Divider(thickness=2, leading_indent=8),
                self.highlight_container,
            ],
        )
        
        
    # Loads our directory conntrols when we mount the page
    def did_mount(self):
        self.reload_rail()