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
from utils.safe_string_checker import sanitize
import asyncio
import uuid
from concurrent.futures import ThreadPoolExecutor
import time
import flet_shadcn_ui as shad
from contexts.constants import MAX_CONTEXT_MENU_WIDTH, MAX_CONTEXT_MENU_HEIGHT, CONTEXT_MENU_PADDING
from dataclasses import dataclass, field, fields, asdict
from contexts.contexts import AppContext, SettingsContext
from utils.delete_file import delete_file
from utils.check_unique import get_filename

@ft.observable
@dataclass
class Folder:
    name: str
    expanded: bool = True
    color: str = "primary"
    created_at: float = field(default_factory=lambda: time.time())
    notes: str = ""

@ft.observable
@dataclass
class Story:   
 
    title: str
    tag: str = "story"
    id: str = field(default_factory=lambda: str(uuid.uuid4()))  
    route: str = None

    # The template used for this story, and if we have created its content yet
    template: str = "blank"
    template_created: bool = False

    # This list of widgets in the workspace for our tabs system, and which widget is active
    visible_widgets: list = field(default_factory=lambda: [])
    workspace_selected_index: int = 0

    # Our list of widgets and folders contained in the story
    widgets: dict = field(default_factory=lambda: {})
    folders: dict = field(default_factory=lambda: {})

    # Give us our paths based on the id after object creation
    def __post_init__(self):

        # Set our route and create template content
        self.route = f"stories/{self.id}"
        if self.template_created == False:
            ft.context.page.run_task(self.create_template_content)
            self.template_created = True

        # Load our folders into dataclass objects
        self.folders = {
            folder_path: Folder(**folder_data)
            for folder_path, folder_data in self.folders.items()
        }

        # Load our widgets
        self.load_widgets()
        

    def get_directory_path(self, title: str="") -> str:
        return os.path.join(constants.STORIES_DIRECTORY_PATH, sanitize(f"{self.title if not title else title}"))

    def get_content_directory_path(self) -> str:
        return os.path.join(self.get_directory_path(self.title), "content")

    # Returns our filename for comparison or file saving purposes (title+tag+id)
    def get_filename(self) -> str:
        return "metadata.json"

    # Called whenever there are changes in our data that need to be saved
    async def save_file(self):
        ''' Saves the data of our story to its JSON File, and all its folders as well '''

        try: 

            # Make sure our directory exists, and get our file name
            dir_path = self.get_directory_path()
            os.makedirs(dir_path, exist_ok=True)
            file_path = os.path.join(dir_path, self.get_filename())

            # Create our data excluding widgets, since they save themselves, and will break json structure
            story_data = {
                story_field.name: getattr(self, story_field.name)
                for story_field in fields(self)
                if story_field.name != "widgets"
            }

            # Convert folder dataclasses back to dictionaries for saving
            story_data['folders'] = {
                folder_path: asdict(folder_data)
                for folder_path, folder_data in self.folders.items()
            }
            
            # Save the data to the file (creates file if doesnt exist)
            with open(file_path, "w", encoding='utf-8') as f:   
                json.dump(story_data, f, indent=4)
        
        # Handle errors
        except Exception as e:
            print(f"Error saving story data: {e}")

    # Get widget object by its unique ID.
    def get_widget_by_id(self, id: str) -> ft.Control:
        return self.widgets.get(id, None)

    # Sets the active widget ID for the story
    def set_active_widget_id(self, widget_id: str):
        self.active_widget_id = widget_id

    # Creates our template content based on the selected template
    async def create_template_content(self):
        match self.template:
            case "blank":   # None. Stories that are loaded (not just created) run this, so their content remains empty/unchanged
                summary = await self.create_widget("Summary", "manuscript", update=False)
                if summary:
                    self.visible_widgets.append(summary.id)
            case "default":
                content_directory = self.get_content_directory_path()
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
                content_directory = self.get_content_directory_path()
                for dir_path, name in folders:
                    await self.create_folder(name, dir_path)
                    
                    #os.makedirs(path, exist_ok=True)
                summary = await self.create_widget("Summary", "manuscript", update=False)
                if summary:
                    self.visible_widgets.append(summary.id)
                #self.visible_widgets = [w_id for w_id in self.visible_widgets]  # Retouch the list
            case _:
                return
                    

    # Called when a new folder is created.
    async def create_folder(self, name: str, path: str=None, color: str="primary"):
        ''' Creates a new folderinside of our story structure for content organization '''
        

        if path is None:
            directory_path = self.get_content_directory_path()

        try:
            
            # Clean up names for folders created through the UI.
            name = name.rstrip()
            name = sanitize(name)
            folder_path = os.path.join(directory_path, name)

            if folder_path in self.folders:
                ft.context.page.show_dialog(shad.Toast("Folder already exists", variant=shad.ToastVariant.DESTRUCTIVE))
                return

            # Create the folder in the filesystem
            os.makedirs(folder_path, exist_ok=True) 
            self.folders[folder_path] = Folder(name=name, color=color)

        # Handle errors
        except Exception as e:
            print(f"Error creating folder: {e}")


    async def delete_widget(self, widget_id: str):
        ''' Deletes a widget from our story '''

        if widget_id not in self.widgets:
            print("Couldnt find widget in the story")
            return

        widget = self.widgets.get(widget_id)
        if not widget:
            print("Error finding widget")
            return

        # If we delete the file successfully, remove it from the story and visible widgets
        if await delete_file(widget.get_file_path()):
            self.widgets.pop(widget_id, None)
            if widget_id in self.visible_widgets:
                self.visible_widgets = [w for w in self.visible_widgets if w != widget_id]
                if self.workspace_selected_index >= len(self.visible_widgets):
                    self.workspace_selected_index = max(0, len(self.visible_widgets) - 1)

    # Called to show the widget in the workspace
    async def show_widget(self, e: ft.Event[ft.Control]):
        ''' Shows this widget in the workspace if it is hidden '''

        widget_id = e.control.data
        if not widget_id:
            print("Error: No widget ID found in event control data")
            return

        # Already showing, focus the tab and return early
        if widget_id in self.visible_widgets:
            for i, w_id in enumerate(self.visible_widgets):
                if w_id == widget_id:
                    self.workspace_selected_index = i
                    return
            return

        # Add the new widget id to the list and focus it
        # Reassign (not mutate) so the observable Story notifies and re-renders
        self.visible_widgets = [*self.visible_widgets, widget_id]
        # Wait for the update
        yield
        #await asyncio.sleep(0.1)
        self.workspace_selected_index = len(self.visible_widgets) - 1

    # Called to hide the widget from the workspace
    async def hide_widget(self, e: ft.Event[ft.Control]):
        ''' Hides this widget from the workspace but keeps it in the story and rail '''

        widget_id = e.control.data
        if not widget_id:
            print("Error: No widget ID found in event control data")
            return  

        if widget_id in self.visible_widgets:
            # Reassign (not mutate) so the observable Story notifies and re-renders
            removed_index = self.visible_widgets.index(widget_id)
            remaining = [w for w in self.visible_widgets if w != widget_id]

            # Adjust so we maintain tab position if removed widget was lower idx than current one
            if removed_index < self.workspace_selected_index:
                self.workspace_selected_index = max(0, self.workspace_selected_index - 1)

            # Clamp the workspace_selected_index to the remaining widgets
            if self.workspace_selected_index > len(remaining) - 1:
                self.workspace_selected_index = len(remaining) - 1
                yield 

            # Touch the observable by reassigning the list
            self.visible_widgets = remaining

    async def move_widget(self, widget_id: str, new_directory: str="") -> bool:
        '''Moves a widget to a new directory.'''

        # Grab the widget
        widget = self.get_widget_by_id(widget_id)
        if not widget:
            return False

        # Set the new directory and sanitize it
        if not new_directory:
            new_directory = self.get_content_directory_path()
        new_directory = str(new_directory).strip()
        if not new_directory:
            return False

        # Check no widget exists with same title in the new directory
        for w in self.widgets.values():
            if w.get_file_path() == os.path.join(new_directory, get_filename(widget.title, widget.tag)):
                ft.context.page.show_dialog(shad.Toast(f"A widget with the same title already exists in the target directory.", variant=shad.ToastVariant.DESTRUCTIVE))
                return False

        # Delete the old one
        if await delete_file(widget.get_file_path()):
            widget.directory_path = new_directory
            await widget.save_file()
            self.widgets[widget_id] = widget    # Re-touch our dict to trigger observers
            return True
        return False
        

        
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
                    ft.context.page.run_task(self.workspace.remove_widget_from_workspace, self.widgets.pop(widget_id, None)  )  # Remove the widget from the workspace if it was visible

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

    async def rename_folder(self, old_path: str, new_path: str):
        ''' Renames the folder in our story structure '''

        # Does the actual renaming
        os.rename(old_path, new_path)

        # Normalize once for path-boundary prefix matching (avoids matching 'chapters_extra' when looking for 'chapters')
        old_norm = os.path.normcase(os.path.normpath(old_path))

        # Go through each widget and update its directory path if it was in the renamed folder
        for widget in self.widgets.values():
            widget_dir_norm = os.path.normcase(os.path.normpath(widget.directory_path))
            if widget_dir_norm == old_norm or widget_dir_norm.startswith(old_norm + os.sep):
                # Compute the new directory using relpath so casing differences don't break the slice
                relative = os.path.relpath(widget.directory_path, old_path)
                widget.directory_path = new_path if relative == '.' else os.path.join(new_path, relative)

        # Update sub-folder keys BEFORE renaming the top-level key so we never match the already-renamed entry
        for folder in self.folders.copy():
            folder_norm = os.path.normcase(os.path.normpath(folder))
            # Only touch genuine sub-folders, not the top-level folder itself
            if folder_norm != old_norm and folder_norm.startswith(old_norm + os.sep):
                relative = os.path.relpath(folder, old_path)
                new_folder_path = os.path.join(new_path, relative)
                folder_data = self.folders.pop(folder)
                self.folders[new_folder_path] = folder_data

        # Now rename the top-level folder entry
        if old_path in self.folders:
            self.folders[old_path]['name'] = os.path.basename(new_path)
            self.folders[new_path] = self.folders.pop(old_path)

        for widget in self.widgets.values():
            await widget.save_file()
        await self.save_file()
        
    def start_periodic_worker(self):
        self._periodic_worker_running = True
        ft.context.page.run_task(self._periodic_save_widget)  # Start the periodic task in the background)

    # Wrapper function to call save widgets to file every 5 minutes
    async def _periodic_save_widget(self):
        '''Runs our periodic task every 5 minutes until this view unmounts.'''
        
        while self._periodic_worker_running:
            
            # Save dirty widgets every 5 minutes 
            for _ in range(300):
                if not self._periodic_worker_running:
                    break
                await asyncio.sleep(1)

            # Save the open widgets
            await self.save_widgets()

    # Saves the widgets
    async def save_widgets(self):
        for w_id in self.visible_widgets:
            widget = self.widgets.get(w_id)
            if widget:
                await widget.save_file()
    

    def will_unmount(self):
        # Stop the periodic worker when this view leaves the page.
        self._periodic_worker_running = False        
        

    # Called on story startup to load all our content objects
    def load_widgets(self):
        ''' Loads our content from our content folder inside of our story folder '''

        # If we are being re-loaded after settings or another story, clear our content so we can load it fresh
        widgets = {}
        
        # Check if the characters folder exists. Creates it if it doesn't. Exists in case people delete this folder
        if not os.path.exists(self.get_content_directory_path()):
            try:
                os.makedirs(self.get_content_directory_path())    
            except Exception:
                pass
            return  # Since this didn't exist, there is no content

        # Loads all files inside the content directory and its sub folders
        for dirpath, dirnames, filenames in os.walk(self.get_content_directory_path()):
            for filename in filenames:

                # All our objects are stored as JSON, so if not we skip
                if filename.endswith(".json"):
                    file_path = os.path.join(dirpath, filename)   
                    
                    try:

                        # Read the JSON file and set our data
                        with open(file_path, "r", encoding='utf-8') as f:
                            widget_data: dict = json.load(f) or {}
                        
                        # Extract the title, directory, and unique widget id
                        title = widget_data.get('title', 'Untitled Widget')
                        tag = widget_data.get("tag", "")
                        directory_path = widget_data.get("directory_path", "")
                        id = widget_data.get("id", "")

                        widget = self.widget_builder(tag)(**widget_data)

                        if widget is not None and id != "":
                            widgets[id] = widget
                            
                    # Handle errors if the path is wrong
                    except (json.JSONDecodeError, FileNotFoundError, KeyError) as e:
                        print(f"Error loading content from {filename}: {e}") 

        self.widgets = widgets  # Apply them all at once so we don't reload like crazy

    

    # Opens the dialog to export
    async def handle_export(self, e=ft.Event[ft.Button]):
        return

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
                

            ft.context.page.pop_dialog()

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
                shad.Button("Cancel", on_click=lambda: ft.context.page.pop_dialog(), color=ft.Colors.ERROR, variant=shad.ButtonVariant.OUTLINE, size=shad.ButtonSize.SM),
                shad.Button("Export", on_click=export_confirmed, color=ft.Colors.PRIMARY, variant=shad.ButtonVariant.OUTLINE, size=shad.ButtonSize.SM)
            ]
        )

        ft.context.page.show_dialog(dlg)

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
                return Template
        
    # Called to create a new widget based on tag (document, note, character, etc)
    async def create_widget(self, title: str, tag: str, directory_path: str=None, color: str="primary", update: bool=True) -> ft.Control:
        ''' Creates our new widget based on the tag passed in and directory_path passed in'''
        from utils.check_unique import check_widget_unique

        if directory_path is None:
            directory_path = self.get_content_directory_path()

        # Widgets in the same folder share a filename pattern, so titles must be unique per tag within a folder
        if not check_widget_unique(self, title, None, tag, directory_path):
            ft.context.page.show_dialog(shad.Toast(f"A {tag.replace('_', ' ')} named '{title}' already exists in that folder", variant=shad.ToastVariant.DESTRUCTIVE))
            return
        
        # Special widgets that need specific handling before creation
        #match tag:
            #case "canvas" | "map":
                #data = {'canvas_data': data} if data is not None else None

        title = sanitize(title)
        if not title:
            ft.context.page.show_dialog(shad.Toast(f"Invalid title", variant=shad.ToastVariant.DESTRUCTIVE))
            return
            
        # Build the widget object
        widget = self.widget_builder(tag)(
            title=title, 
            directory_path=directory_path, 
            tag=tag,
            color=color,
        )

        if not widget:
            print("Error creating widget")
            return None

        # For google doc, make sure creates in cloud before proceeding. 
        if widget and widget.tag == 'google_doc':
            ft.context.page.show_dialog(shad.Toast(f"Creating Google Doc {title} in the cloud..."))
            success, error = await widget.run_cloud_action('create')
            if not success:
                ft.context.page.show_dialog(shad.Toast(f"Error creating Google Doc {title} in the cloud: {error}", variant=shad.ToastVariant.DESTRUCTIVE))
                return widget

        
        # Save our widget to our widgets list
        if await widget.save_file():
            self.widgets[widget.id] = widget       
            if update:
                self.visible_widgets = [*self.visible_widgets, widget.id]
                self.workspace_selected_index = len(self.visible_widgets) - 1
            return widget
        return None

        if update:
            if widget.tag == 'google_doc':  # Google docs are special, and get opened in a new tab rather than the workspace
                await widget.show_widget()
            else:   # All other widgets are added to the workspace
                await self.workspace.add_widget_to_workspace(widget)  

        return widget

    async def rename_widget(self, widget_id: str, new_title: str):
        widget = self.widgets.get(widget_id)
        if not widget:
            print("Error: Widget not found")
            return

        # Sanitize the new title to ensure it is safe for use as a filename
        new_title = sanitize(new_title)
        if not new_title:
            ft.context.page.show_dialog(shad.Toast(f"Title cannot be empty", variant=shad.ToastVariant.DESTRUCTIVE))
            return

        # Check if any widgets exist in that directory with matching tab and title
        for w in self.widgets.values():
            # Check no widget exists with same title in the new directory
            if w.get_file_path() == os.path.join(widget.directory_path, get_filename(widget.title, widget.tag)):
                ft.context.page.show_dialog(shad.Toast(f"A widget with the name '{new_title}' already exists in the current folder.", variant=shad.ToastVariant.DESTRUCTIVE))
                return

        # Delete old file, update the title and it will save to its new filename
        await delete_file(widget.get_file_path())
        widget.title = new_title
        await widget.save_file()
        

@ft.component
def StoryView(story: Story) -> ft.View:
    ''' Builds our 'view' (page) that consists of our menubar, rails, and workspace '''
    from view_components.desktop.menu_bar import MenuBar
    from view_components.desktop.tree_view_rail import TreeViewRail
    from view_components.desktop.workspace import Workspace

    print("StoryView")

    # Set our specific event to detect keyboard events for the story
    ft.context.page.title = f"StoryBoard (alpha) - {story.title}"   # Set our page title

    ft.on_mounted(lambda: story.start_periodic_worker())
    ft.on_unmounted(lambda: story.save_widgets())


    return ft.View(
        route=ft.use_view_path(),
        padding=0,
        spacing=0,
        controls=[
            MenuBar(),
            ft.Container(
                bgcolor=ft.Colors.SURFACE,
                expand=True,
                content=ft.Row([
                    TreeViewRail(),
                    Workspace(story.visible_widgets, story.workspace_selected_index, story.hide_widget),
                ], spacing=0, expand=True)
            ),
        ]
    )

