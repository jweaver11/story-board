''' 
Master Story class that contains data and methods for the entire story 
Our story is an extended ft.View, meaning new routes can display the story object directly
The Story object creates widgets (characters, documents, notes, etc.) objects that are stored inside of itself.
Stories contain metadata, ui elements, and all the widgets, as well as methods to create new widgets only
'''

import flet as ft
import os
import shutil
import json
import contexts.constants as constants
from styles.snack_bar import SnackBar
from utils.safe_string_checker import return_safe_name
import asyncio
import uuid
from styles.colors import dark_gradient
from concurrent.futures import ThreadPoolExecutor
import time
import flet_shadcn_ui as shad
from styles.menu_item import MenuItemButton, MenuDivider
from contexts.constants import MAX_CONTEXT_MENU_WIDTH, MAX_CONTEXT_MENU_HEIGHT, CONTEXT_MENU_PADDING

RAIL_RESIZER_WIDTH = 6


 
class Story(ft.View):

    # Constructor.
    def __init__(
        self, 
        title: str,             # Title of our story
        data: dict = None,        # Data to load our story with (if any)
        template: str = ""   # Template used for creating the story
    ):        
        
        # Parent constructor
        super().__init__(
            padding=ft.Padding.all(0),      # No padding for the page
            spacing=0,                                                      # No spacing between menubar and rest of page
            bgcolor=ft.Colors.SURFACE_CONTAINER_HIGH,
        )  

        self.data = data                # Sets our data (if any) passed in. New stories just have none

        

        # Verifies this object has the required data fields, and creates them if not
        if data is None:
            id = str(uuid.uuid4())
            self.data = {
                'title': title,
                'tag': "story",
                'id': id,

                # Directory paths and file paths
                'directory_path': self.get_directory_path(title),
                'content_directory_path': os.path.join(self.get_directory_path(title), "content"),   # Path to store widget json files
                'created_at': time.time(),

                'visible_widgets': [],      # List of widgets in our workspace
                'workspace_selected_index': 0,   # Index of the selected widget in the main pin, used for switching between tabs in the main pin

                'last_modified': str(),

                # Sort methods for our specialized rails
                'character_rail_sort_method': "Index",
                'character_rail_sort_direction': "Ascending",
                'plotline_rail_sort_method': "Index",
                'plotline_rail_sort_direction': "Ascending",
                'world_building_rail_sort_method': "Index",
                'world_building_rail_sort_direction': "Ascending",
                
                # Dict of our folders an their metadata
                'folders': {
                    'path': {                   # Path to the folder (used as the key, since all will be unique)
                        'name': str(),            # Name of folder just in case
                        'color': str(),           # Color of that folder
                        'is_expanded': True,     # Whether this folder is expanded in the tree view
                        'created_at': time.time()
                    }
                },        
            }

        # Set our route after we have generated an id if we are a new Story
        self.route = return_safe_name(f"/{self.data.get('id', '')}")
        self.template = template
        self.active_widget_id: str = ""    # Widget ID of the currently visible widget in the main workspace
        
        
            
        # Our UI Elements
        self.menubar: ft.Container     # Menu bar at top of page
        self.tree_view_rail: ft.Container    # Rail showing whichever workspace is selected
        self.workspace: ft.Container       # Main workspace area where our pins display our widgets

        
        # Custom context menu state and controls
        self.context_menu_position: ft.Offset = ft.Offset(0, 0)
        self.context_menu: ft.Container  # Context menu for right-click actions
        self.context_menu_closer: ft.GestureDetector    # Handle events to close the context menu

        # Block the app from any interactions during rebuilds
        self.blocker = ft.Container(
            ft.Row([ft.ProgressRing(width=100, height=100)], alignment=ft.MainAxisAlignment.CENTER), 
            expand=True, visible=False, blur=5, left=0, right=0, top=0, bottom=0
        )
        
        # Store all our widgets above in a master list for easier rendering in the UI
        self.widgets: dict = {} 

        ft.context.page.run_task(self.create_template_content)

    def get_directory_path(self, title: str='untitled') -> str:
        return os.path.join(constants.STORIES_DIRECTORY_PATH, return_safe_name(f"{title}"))

    # Returns our filename for comparison or file saving purposes (title+tag+id)
    def get_filename(self) -> str:
        return "metadata.json"
          
    # Isolates stories from page.update calls. Needed for keeping performance when opening menus
    def is_isolated(self): 
        return True
    
    # Updates data for this widget and marks it as dirty for the next file save
    def update_data(self, **kwargs):
        
        # Allow updating of nested dicts without overriding the entire dict
        def _merge_data(target: dict, updates: dict):
            for key, value in updates.items():
                current_value = target.get(key)
                if isinstance(current_value, dict) and isinstance(value, dict):
                    _merge_data(current_value, value)
                else:
                    target[key] = value

        _merge_data(self.data, kwargs)  # Merge the new data into the existing data

        #self.page.run_task(self.save_file)  # Save the updated data to the file

    # Called whenever there are changes in our data that need to be saved
    async def save_file(self):
        ''' Saves the data of our story to its JSON File, and all its folders as well '''

        try: 

            # Create the directory if it doesn't exist. Catches errors from users deleting folders
            os.makedirs(self.data.get('directory_path'), exist_ok=True)

            file_path = os.path.join(self.data.get('directory_path'), self.get_filename())
            
            # Save the data to the file (creates file if doesnt exist)
            with open(file_path, "w", encoding='utf-8') as f:   
                json.dump(self.data, f, indent=4)
        
        # Handle errors
        except Exception as e:
            self.page.show_dialog(shad.Toast(f"Error saving story data: {e}", variant=shad.ToastVariant.DESTRUCTIVE))

    # Get widget object by its unique ID.
    def get_widget_by_id(self, id: str) -> ft.Control:
        return self.widgets.get(id, None)

    # Sets the active widget ID for the story
    def set_active_widget_id(self, widget_id: str):
        self.active_widget_id = widget_id

    def get_active_widget(self) -> ft.Control:
        return self.get_widget_by_id(self.active_widget_id)

    # Creates our template content based on the selected template
    async def create_template_content(self):
        match self.template:
            case "blank":   # None. Stories that are loaded (not just created) run this, so their content remains empty/unchanged
                summary = await self.create_widget("Summary", "manuscript", update=False)
                self.data.get('visible_widgets', []).append(summary.data.get('id', ''))
            case "default":
                content_directory = self.data.get('content_directory_path', '')
                folders = (
                    (None, "Plot"),
                    (None, "Items"), 
                    (None, "Maps"),
                    (None, "Research"),
                    (None, "Characters"),
                    (None, "Scenes"),
                    (None, "Worlds"),
                    (None, "Planning"),
                    (os.path.join(content_directory, "Plot"), "Book 1"),
                    (os.path.join(content_directory, "Plot", "Book 1"), "Chapter 1"),
                    (os.path.join(content_directory, "Plot", "Book 1"), "Chapter 2"),
                    (os.path.join(content_directory, "Plot", "Book 1"), "Chapter 3"),
                    (os.path.join(content_directory, "Characters"), "Main"),
                    (os.path.join(content_directory, "Characters"), "Supporting"),
                    (os.path.join(content_directory, "Characters"), "Background"),
                )
                content_directory = self.data.get('content_directory_path', '')
                for dir_path, name in folders:
                    await self.create_folder(name, dir_path, update=False)
                    
                    #os.makedirs(path, exist_ok=True)
                summary = await self.create_widget("Summary", "manuscript", update=False)
                self.data.get('visible_widgets', []).append(summary.data.get('id', ''))
            case _:
                return
                    

    # Called when a new folder is created.
    async def create_folder(self, name: str, directory_path: str=None, update: bool=True):
        ''' Creates a new folderinside of our story structure for content organization '''
        from models.app import app

        if directory_path is None:
            directory_path = self.data.get('content_directory_path', '')

        try:
            if update:
                self.block_page()
                await asyncio.sleep(0.05)

            # Clean up names for folders created through the UI.
            name = name.rstrip()
            name = return_safe_name(name)
            folder_path = os.path.join(directory_path, name)

            if folder_path in self.data.get('folders', {}):
                self.unblock_page()
                return

            # Make the folder in our storage if it doesn't already exist
            os.makedirs(folder_path, exist_ok=True) 
            

            # Preserve existing folder settings when the folder is encountered again.
            folders: dict = self.data.setdefault('folders', {})
            folders.setdefault(folder_path, {
                'name': name,
                'is_expanded': True,
                'color': app.settings.get('story', {}).get('default_folder_color', "primary"),
                'created_at': time.time(), 
                'notes': ""
            })
            self.update_data(**{'folders': folders})
            if update:
                self.tree_view_rail.reload_rail()

        # Handle errors
        except Exception as e:
            print(f"Error creating folder: {e}")

        self.unblock_page()
        
    # Called when deleting a folder/folder from our story
    def delete_folder(self, full_path: str):
        ''' Deletes a folder from our story structure '''

        try:
            # Normalize once for path-boundary prefix matching
            full_norm = os.path.normcase(os.path.normpath(full_path))

            # Delete the folder from storage
            shutil.rmtree(full_path)


            # Delete any widgets that were in this folder or its sub-folders.
            # Iterate a copy so removing items mid-loop doesn't skip entries.
            for widget_id, widget in list(self.widgets.items()):
                widget_dir = widget.data.get('directory_path')
                if not widget_dir:
                    continue

                widget_dir_norm = os.path.normcase(os.path.normpath(widget_dir))
                if widget_dir_norm == full_norm or widget_dir_norm.startswith(full_norm + os.sep):
                    self.page.run_task(self.workspace.remove_widget_from_workspace, self.widgets.pop(widget_id, None)  )  # Remove the widget from the workspace if it was visible

            # Remove this folder and every sub-folder from story data
            for folder_path in list(self.data['folders'].keys()):
                folder_norm = os.path.normcase(os.path.normpath(folder_path))
                if folder_norm == full_norm or folder_norm.startswith(full_norm + os.sep):
                    self.data['folders'].pop(folder_path, None)

            # Save AFTER all data has been cleaned up so nothing orphaned persists
            self.update_data(**{'folders': self.data['folders']})   

            if self.data.get('selected_rail', "content") != "canvas":
                self.tree_view_rail.reload_rail()
           

        # Handle errors
        except Exception as e:
            print(f"Error deleting folder: {e}")

    # Called when changing folder metadata, like color or is expanded or not
    async def update_folder_data(self, full_path: str, key: str, value):
        ''' Changes our folder metadata inside of our story data '''
        #print("Changing folder data:", full_path, key, value)

        try:
            folders = self.data.get('folders', {})
            requested_path = os.path.normcase(os.path.normpath(full_path))
            stored_path = next(
                (
                    path for path in folders
                    if os.path.normcase(os.path.normpath(path)) == requested_path
                ),
                None,
            )

            if stored_path is not None:
                folders[stored_path][key] = value
                self.update_data(**{'folders': self.data['folders']})
                await self.save_file()
                #print("Changed folder data:", full_path, key, value)
            else:
                print(f"Folder {full_path} not found in story data.")

        # Handle errors
        except Exception as e:
            print(f"Error changing folder data: {e}")

    # Called when moving a folder to a new location
    async def move_folder(self, old_path: str, new_path: str) -> bool:
        '''Moves a folder and updates its folder and widget paths.'''
        old_norm = os.path.normcase(os.path.abspath(old_path))
        new_norm = os.path.normcase(os.path.abspath(new_path))
        if old_norm == new_norm:
            return False
        if new_norm.startswith(old_norm + os.sep):
            raise ValueError("Cannot move a folder into itself or its subfolders")
        if os.path.lexists(new_path):
            raise FileExistsError(f"Destination already exists: {new_path}")

        def relocated_path(path: str):
            path_norm = os.path.normcase(os.path.abspath(path))
            if path_norm == old_norm:
                return new_path
            if path_norm.startswith(old_norm + os.sep):
                return os.path.join(new_path, os.path.relpath(path, old_path))
            return None

        try:
            shutil.move(old_path, new_path)
        except shutil.Error as exc:
            raise OSError(f"Could not move folder: {exc}") from exc

        folders = self.data.get('folders', {})
        folders_to_update = {}
        for folder_path in list(folders):
            updated_path = relocated_path(folder_path)
            if updated_path is not None:
                folders_to_update[updated_path] = folders.pop(folder_path)
        folders.update(folders_to_update)
        self.update_data(**{'folders': folders})

        moved_widgets = []
        for widget in self.widgets.values():
            widget_path = widget.data.get('directory_path')
            updated_path = relocated_path(widget_path) if widget_path else None
            if updated_path is not None:
                widget.update_data(**{'directory_path': updated_path})
                moved_widgets.append(widget)

        for widget in moved_widgets:
            await widget.save_file()
        await self.save_file()
        return True

    async def rename(self, new_title: str) -> bool:
        ''' Renames the story, moves its folder to the new safe name, and repoints every path that lived inside it. Returns False (changing nothing) on failure '''
        from utils.check_unique import check_story_unique

        new_title = (new_title or "").strip()
        if not new_title:
            self.page.show_dialog(shad.Toast("Story title cannot be empty", variant=shad.ToastVariant.DESTRUCTIVE))
            return False
        if not check_story_unique(new_title, self.data.get('id')):
            self.page.show_dialog(shad.Toast(f"A story named '{new_title}' already exists", variant=shad.ToastVariant.DESTRUCTIVE))
            return False

        old_dir = self.data.get('directory_path')
        new_dir = self.get_directory_path(new_title)

        if os.path.normpath(old_dir) != os.path.normpath(new_dir):
            old_content = self.data.get('content_directory_path')
            try:
                # Moves the folder first, so a failure here leaves everything untouched
                self.rename_folder(old_dir, new_dir)
            except OSError as ex:
                self.page.show_dialog(shad.Toast(f"Could not rename story folder: {ex}", variant=shad.ToastVariant.DESTRUCTIVE))
                return False

            rel_content = os.path.relpath(old_content, old_dir) if old_content else "content"
            self.update_data(**{
                'directory_path': new_dir,
                'content_directory_path': os.path.join(new_dir, rel_content),
            })

        self.update_data(**{'title': new_title})
        for widget in self.widgets.values():
            await widget.save_file()
        await self.save_file()

        self.page.title = f"StoryBoard (alpha) - {new_title}"
        self.page.pop_dialog()
        self.page.update()
        return True

    def rename_folder(self, old_path: str, new_path: str):
        ''' Renames the folder in our story structure '''

        # Does the actual renaming
        os.rename(old_path, new_path)

        # Normalize once for path-boundary prefix matching (avoids matching 'chapters_extra' when looking for 'chapters')
        old_norm = os.path.normcase(os.path.normpath(old_path))

        # Go through each widget and update its directory path if it was in the renamed folder
        for widget in self.widgets.values():
            widget_dir_norm = os.path.normcase(os.path.normpath(widget.data.get('directory_path')))
            if widget_dir_norm == old_norm or widget_dir_norm.startswith(old_norm + os.sep):
                # Compute the new directory using relpath so casing differences don't break the slice
                relative = os.path.relpath(widget.data.get('directory_path'), old_path)
                widget.update_data(**{'directory_path': new_path if relative == '.' else os.path.join(new_path, relative)})

        # Update sub-folder keys BEFORE renaming the top-level key so we never match the already-renamed entry
        for folder in self.data['folders'].copy():
            folder_norm = os.path.normcase(os.path.normpath(folder))
            # Only touch genuine sub-folders, not the top-level folder itself
            if folder_norm != old_norm and folder_norm.startswith(old_norm + os.sep):
                relative = os.path.relpath(folder, old_path)
                new_folder_path = os.path.join(new_path, relative)
                folder_data = self.data['folders'].pop(folder)
                self.data['folders'][new_folder_path] = folder_data

        # Now rename the top-level folder entry
        if old_path in self.data['folders']:
            self.data['folders'][old_path]['name'] = os.path.basename(new_path)
            self.data['folders'][new_path] = self.data['folders'].pop(old_path)

        self.update_data(**{'folders': self.data['folders']})  # Save the updated folders data


    # Wrapper function to call save widgets to file every 5 minutes
    async def _periodic_save_widget(self):
        '''Runs our periodic task every 5 minutes until this view unmounts.'''
        from models.app import app
        while self._periodic_worker_running:
            
            # Save dirty widgets every 5 minutes 
            for _ in range(300):
                if not self._periodic_worker_running:
                    break
                await asyncio.sleep(1)

            await app.save_current_story()

    def did_mount(self):        

        self._periodic_worker_running = True
        self.page.run_task(self._periodic_save_widget)  # Start the periodic task in the background

    def will_unmount(self):
        # Stop the periodic worker when this view leaves the page.
        self._periodic_worker_running = False

    # Called on story startup to load all our content objects
    def load_widgets(self):
        ''' Loads our content from our content folder inside of our story folder '''

        # If we are being re-loaded after settings or another story, clear our content so we can load it fresh
        self.widgets.clear()
        
        # Check if the characters folder exists. Creates it if it doesn't. Exists in case people delete this folder
        if not os.path.exists(self.data['content_directory_path']):
            try:
                os.makedirs(self.data['content_directory_path'])    
            except Exception:
                pass
            return  # Since this didn't exist, there is no content

        # Loads all files inside the content directory and its sub folders
        for dirpath, dirnames, filenames in os.walk(self.data['content_directory_path']):
            for filename in filenames:

                # All our objects are stored as JSON, so if not we skip
                if filename.endswith(".json"):
                    file_path = os.path.join(dirpath, filename)   
                    
                    try:

                        # Read the JSON file and set our data
                        with open(file_path, "r", encoding='utf-8') as f:
                            widget_data = json.load(f)
                        
                        # Extract the title, directory, and unique widget id
                        title = widget_data.get('title', 'Untitled Widget')
                        tag = widget_data.get("tag", "")
                        directory_path = widget_data.get("directory_path", "")
                        id = widget_data.get("id", "")

                        widget = self.widget_builder(tag)(
                            title=title, 
                            directory_path=directory_path, 
                            story=self, 
                            data=widget_data, 
                            is_new=False
                        )

                        if widget is not None and id != "":
                            self.widgets[id] = widget
                            
                    # Handle errors if the path is wrong
                    except (json.JSONDecodeError, FileNotFoundError, KeyError) as e:
                        print(f"Error loading content from {filename}: {e}") 

        

    # Opens the dialog to export
    async def handle_export(self, e=ft.Event[ft.Button]):
        from models.app import app

        async def export_confirmed(e=None):
            folder_path = await ft.FilePicker().get_directory_path()
            if not folder_path:
                return

            widget_ids = []
            for ctrl in widgets_column.controls:
                if isinstance(ctrl, shad.Checkbox):
                    if ctrl.value:
                        widget_ids.append(ctrl.data)

            for widget_id in widget_ids:
                widget = self.get_widget_by_id(widget_id)
                if not widget:
                    continue

                tag = widget.data.get("tag", "")
                title = widget.data.get("title", "")

                export_file_type = app.settings.get('widget_defaults', {}).get(tag, {}).get('export_file_type', '')
                destination_path = os.path.join(folder_path, f"{title}_{widget_id}{export_file_type}")

                # Canvas/png files
                if export_file_type == ".png":

                    # Canvas gets it own image from its layers
                    if tag == "canvas":
                        if hasattr(widget, "get_snapshot_bytes"):
                            snapshot_bytes = widget.get_snapshot_bytes()
                            if snapshot_bytes:
                                try:
                                    with open(destination_path, "wb") as destination_file:
                                        destination_file.write(snapshot_bytes)
                                except Exception as e:
                                    print(f"Error exporting {widget.data.get('title')}: {e}")

                # Manuscripts
                elif export_file_type == ".docx" or export_file_type == ".pdf" or export_file_type == ".txt":
                    
                    if hasattr(widget, "export"):
                        data = await widget.export(export_file_type.lstrip("."))
                        if data is None:
                            continue
                        mode, encoding = ("w", "utf-8") if isinstance(data, str) else ("wb", None)
                        try:
                            with open(destination_path, mode, encoding=encoding) as destination_file:
                                destination_file.write(data)
                        except Exception as e:
                            print(f"Error exporting {widget.data.get('title')}: {e}")
                

            self.page.pop_dialog()

        def set_widget_default_type(e: ft.Event[shad.Select]):
            widget_type = e.control.data
            new_export_file_type = e.data
            
            if not widget_type or not new_export_file_type:
                return
            # Update the default
            wd_data.setdefault(widget_type, {})['export_file_type'] = new_export_file_type
            app.update_settings_data(**{'widget_defaults': wd_data})        
            

        active_widget = self.workspace.get_active_widget()
        if active_widget and hasattr(active_widget, "save_file"):
            await active_widget.save_file() # Make sure widget is saved
        
        #source_path_root = ""
        

        wd_data = app.settings.get('widget_defaults', {})

        widget_export_options = ft.Row([
            
            shad.Select(
                value=wd_data.get('manuscript', {}).get('export_file_type'),
                label="Manuscript", data="manuscript",
                width=100, on_change=set_widget_default_type,
                options=[
                    shad.SelectOption(".docx"),
                    shad.SelectOption(".pdf"),
                    shad.SelectOption(".txt"),
                ]
            ),
            shad.Select(
                value=wd_data.get('canvas', {}).get('export_file_type'),
                label="Canvas", data="canvas",
                width=100, on_change=set_widget_default_type,
                options=[
                    shad.SelectOption(".png"),
                ],
                visible=False
            )
            
        ], vertical_alignment=ft.CrossAxisAlignment.START, spacing=30)

        

        widgets_column = ft.Column([
            shad.Checkbox(
                label=widget.data.get('title'),
                data=widget.data.get('id'),
            ) for widget in self.widgets.values() if widget.data.get('tag') == "canvas" or widget.data.get('tag') == "manuscript"
        ])
         
        dlg = shad.Dialog(
            title="Export Manager",
            description="Select the widgets to export, and which formats to use for each.",
            content=ft.Column([
                widget_export_options,
                widgets_column
            ], tight=True, scroll=ft.ScrollMode.AUTO),
            actions=[
                shad.Button("Cancel", on_click=lambda: self.page.pop_dialog(), color=ft.Colors.ERROR, variant=shad.ButtonVariant.OUTLINE, size=shad.ButtonSize.SM),
                shad.Button("Export", on_click=export_confirmed, color=ft.Colors.PRIMARY, variant=shad.ButtonVariant.OUTLINE, size=shad.ButtonSize.SM)
            ]
        )

        self.page.show_dialog(dlg)

    def widget_builder(self, tag: str) -> callable:
        from models.widgets.manuscript import Manuscript
        from models.widgets.note import Note
        from models.widgets.canvas import Canvas
        from models.widgets.canvas_board import CanvasBoard
        from models.widgets.template import Template
        from models.widgets.plotline import Plotline
        from models.widgets.map import Map
        from models.widgets.connection_map import ConnectionMap
        from models.widgets.bar_chart import BarChart
        from models.widgets.radar_chart import RadarChart
        from models.widgets.comic_preview import ComicPreview
        from models.widgets.plot_chart import PlotChart
        from models.widgets.kanban import Kanban
        from models.widgets.web_view import WebView
        from models.widgets.google_doc import GoogleDoc

        match tag:
            case "manuscript":
                return Manuscript
            case "note":
                return Note
            case "canvas":
                return Canvas
            case "canvas_board":
                return CanvasBoard
            case "template" | "world" | "character" | "item" | "weapon" | "armor" | "macguffin":
                return Template
            case "plotline":
                return Plotline
            case "map":
                return Map
            case "connection_map":
                return ConnectionMap
            case "bar_chart":
                return BarChart
            case "radar_chart":
                return RadarChart
            case "comic_preview":
                return ComicPreview
            case "plot_chart":
                return PlotChart
            case "kanban":
                return Kanban
            case "web_view":
                return WebView
            case "google_doc":
                return GoogleDoc
            case _:
                print("Invalid widget tag: " + tag)
                return None
        
    # Called to create a new widget based on tag (document, note, character, etc)
    async def create_widget(self, title: str, tag: str, directory_path: str=None, data: dict={}, update: bool=True) -> ft.Control:
        ''' Creates our new widget based on the tag passed in and directory_path passed in'''

        if directory_path is None:
            directory_path = self.data.get('content_directory_path',  '')

        # Widgets in the same folder share a filename pattern, so titles must be unique per tag within a folder
        from utils.check_unique import check_widget_unique
        if not check_widget_unique(self, title, None, tag, directory_path):
            ft.context.page.show_dialog(shad.Toast(f"A {tag.replace('_', ' ')} named '{title}' already exists in that folder", variant=shad.ToastVariant.DESTRUCTIVE))
            return

        if update:
            self.block_page()
        # Special widgets that need specific handling before creation
        match tag:

            # Drawing widgets need sizing set
            case "canvas" | "map":
                data = {'canvas_data': data} if data is not None else None

            # Template widgets require excplicit tag be set
            case _:
                data['tag'] = tag
            

        widget = self.widget_builder(tag)(
            title=title, 
            directory_path=directory_path, 
            story=self, 
            data=data, 
            is_new=True
        )

        if not widget:
            return

        # For google doc, make sure creates in cloud before proceeding. 
        if widget and widget.data.get('tag', '') == 'google_doc':
            self.page.show_dialog(shad.Toast(f"Creating Google Doc {title} in the cloud..."))
            success, error = await widget.run_cloud_action('create')
            if not success:
                self.page.show_dialog(shad.Toast(f"Error creating Google Doc {title} in the cloud: {error}", variant=shad.ToastVariant.DESTRUCTIVE))
                self.unblock_page()
                return widget

        # Force a file write for newly created widgets
        if widget:
            widget.needs_file_write = True
            await widget.save_file()
        
        # Save our widget to our widgets list
        self.widgets[widget.data['id']] = widget        

        if update:
            if widget.data.get('tag', '') == 'google_doc':  # Google docs are special, and get opened in a new tab rather than the workspace
                await widget.show_widget()
            else:   # All other widgets are added to the workspace
                await self.workspace.add_widget_to_workspace(widget)  

            # Reload the rail to reflect the newly added widget
            self.tree_view_rail.reload_rail()
            self.unblock_page()

        return widget


    def rebuild_widget(self, widget) -> ft.Control:
        ''' Delcares the widget as a new object to refresh its page reference. '''
        
        title = widget.data.get('title', 'Untitled Widget')
        directory_path = widget.data.get('directory_path', self.data.get('content_directory_path'))
        tag = widget.data.get('tag', None)
        data = widget.data
        is_new = widget.is_new

        new_widget = self.widget_builder(tag)(
            title=title, 
            directory_path=directory_path, 
            story=self, 
            data=data, 
            is_new=is_new
        )

        if not new_widget:
            print("Error rebuilding widget: " + title)
            return

        self.widgets[new_widget.data.get('id')] = new_widget

        return new_widget

    # Blocks the page from interacting while intense loading is being done
    def block_page(self, e=None):
        #return
        self.blocker.visible = True
        self.blocker.update()

    # Unblocks page interactions
    def unblock_page(self, e=None):
        #return
        self.blocker.visible = False
        self.blocker.update()

    # Opens the context menu at the specified position
    def open_context_menu(self, menu_items: list=[]):

        # Show the context menu and its closer, and adjust the position based on the context_menu_position
        self.context_menu.visible = True
        self.context_menu_closer.visible = True
        self.context_menu.left = self.context_menu_position.x
        self.context_menu.top = self.context_menu_position.y

        # Clamp the position to ensure the context menu stays within the viewport
        self.context_menu.left = min(self.context_menu.left, self.page.width - MAX_CONTEXT_MENU_WIDTH)
        self.context_menu.top = min(self.context_menu.top, self.page.height - MAX_CONTEXT_MENU_HEIGHT)
        
        # Build the content based on the passed in items
        self.context_menu.content = ft.Column(
            controls=menu_items,
            spacing=0,
            #scroll=ft.ScrollMode.AUTO, 
            tight=True,
            
        )

        # Apply the changes
        self.context_menu.update()
        self.context_menu_closer.update()
        
       

    # Close the menu
    def close_context_menu(self, e=None):
        self.context_menu.visible = False
        self.context_menu_closer.visible = False
        self.context_menu.update()
        self.context_menu_closer.update()

    # Builds our view
    def build(self) -> list[ft.Control]:
        ''' Builds our 'view' (page) that consists of our menubar, rails, and workspace '''
        from view_components.menu_bar import MenuBar
        from view_components.tree_view_rail import TreeViewRail
        from view_components.workspace import Workspace
        from models.app import app
        from models.isolated_controls.row import IsolatedRow

        # Called when resizing the active rail by dragging the resizer
        def resize_tree_view_rail(e: ft.DragUpdateEvent):
            ''' Responsible for altering the width of the active rail '''
            
            self.tree_view_rail.width += int(e.local_delta.x)    # Apply the change to our rail

            # Clamp rail
            if self.tree_view_rail.width <= 120:
                self.tree_view_rail.width = 120
            elif self.tree_view_rail.width > self.page.width / 2:
                self.tree_view_rail.width = self.page.width / 2

            self.tree_view_rail.update()     

        # Handles keyboard events for the story
        async def handle_keyboard_event(e: ft.KeyboardEvent):
            ''' Handles keyboard events for the story '''
            # Calls undo on our active widget
            async def undo():
                widget = self.workspace.tab_view.controls[self.workspace.tabs.selected_index]
                await widget.undo_task()
                
            # Calls redo on our active widget
            async def redo():
                widget = self.workspace.tab_view.controls[self.workspace.tabs.selected_index]
                await widget.redo_task()
                
            # Find out what keyboard shortcut was pressed and call the appropriate function
            match e.key:
                case 'Z':
                    if e.ctrl == True:
                        if e.shift == True:
                            await redo()
                        else:
                            await undo()
                case 'Y':
                    if e.ctrl == True:
                        await redo()
           

        # Set our specific event to detect keyboard events for the story
        self.page.on_keyboard_event = handle_keyboard_event 
        self.page.title = f"StoryBoard (alpha) - {self.data.get('title', 'Untitled')}"   # Set our page title

        # Load our widgets
        self.load_widgets() 

        # Create our menubar, workspaces rail, active rail, and workspace objects
        self.menubar = MenuBar(self)
        self.tree_view_rail = TreeViewRail(self) 
        self.workspace = Workspace(self)  

        def show_drag_handle(e):
            resize_icon.visible = True
            resize_icon.update()

        def hide_drag_handle(e):
            resize_icon.visible = False
            resize_icon.update()


        # The actual resizer for the active rail (gesture detector)
        self.tree_view_rail_resizer = ft.GestureDetector(
            content=ft.Container(
                width=RAIL_RESIZER_WIDTH, 
                content=ft.Column([
                    resize_icon := ft.Icon(ft.Icons.MORE_VERT, ft.Colors.OUTLINE, RAIL_RESIZER_WIDTH, scale=ft.Scale(scale_x=1, scale_y=24 / RAIL_RESIZER_WIDTH), visible=False)
                ], alignment=ft.MainAxisAlignment.CENTER, width=RAIL_RESIZER_WIDTH),
                bgcolor=ft.Colors.SURFACE, clip_behavior=ft.ClipBehavior.NONE,
            ),
            mouse_cursor=ft.MouseCursor.RESIZE_LEFT_RIGHT,  # Show horizontal resize cursor when hovering over the resizer
            on_pan_update=resize_tree_view_rail, # Resize the active rail as app is dragging
            on_pan_end=lambda: app.update_settings_data(**{'story': {'tree_view_rail_width': self.tree_view_rail.width}}),  # Save the resize when app is done dragging
            drag_interval=40,
            on_enter=show_drag_handle,
            on_exit=hide_drag_handle,
            visible=not ft.context.page.platform.is_mobile()
        )

        # Views render like columns, so we add elements top-down
        self.controls = [
            self.menubar,
            ft.Container(
                bgcolor=ft.Colors.SURFACE,
                expand=True,
                content=IsolatedRow([
                    self.tree_view_rail,
                    self.tree_view_rail_resizer,
                    self.workspace,
                ], spacing=0, expand=True)
            ),
        ]

        def set_context_menu_coords(e: ft.HoverEvent):
            self.context_menu_position = e.global_position

        # Build our context menu
        self.context_menu = ft.Container(
            #ft.Containerft.MenuItemButton("Context Menu", on_click=self.close_context_menu), 
            visible=False,
            padding=ft.Padding.all(CONTEXT_MENU_PADDING),
            border_radius=4,
            shadow=ft.BoxShadow(1, 1, ft.Colors.SURFACE),
            border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
            bgcolor="#020817",
            min_width=0,
            min_height=0,
            #max_width=MAX_CONTEXT_MENU_WIDTH,
            max_height=MAX_CONTEXT_MENU_HEIGHT,
        )

        # Handler for closing the menu when its open
        self.context_menu_closer = ft.GestureDetector(
            left=0, top=0, right=0, bottom=0,
            on_tap=self.close_context_menu,
            on_secondary_tap=self.close_context_menu,
            visible=False
        )

        # Tracker for context menu position
        self.context_menu_position_tracker = ft.GestureDetector(
            expand=True,
            hover_interval=20,
            on_hover=set_context_menu_coords,
        )

        self.page.overlay.extend([
            ft.TransparentPointer(self.context_menu_position_tracker, left=0, top=0, right=0, bottom=0,),
            self.context_menu_closer,
            self.context_menu,
            self.blocker
        ])

        self.page.update()  # Apply page styling
    