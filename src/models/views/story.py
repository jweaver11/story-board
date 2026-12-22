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
from utils.sanitize import sanitize
import asyncio
import uuid
from concurrent.futures import ThreadPoolExecutor
import time
import flet_shadcn_ui as shad
from dataclasses import dataclass, field, fields, asdict
from contexts.contexts import AppContext, SettingsContext
from utils.delete_file import delete_file
from utils.check_unique import get_filename
from utils.sanitize import sanitize
import webbrowser
from utils import google_drive
from google.auth.exceptions import RefreshError, TransportError
from googleapiclient.errors import HttpError
import webbrowser
import httplib2

# Folders that sit inside the story
@ft.observable
@dataclass
class Folder:
    name: str
    expanded: bool = True
    color: str = "primary"
    created_at: float = field(default_factory=lambda: time.time())
    notes: str = ""

# Story class that contains all data and methods for a story
@ft.observable
@dataclass
class Story:   
 
    title: str
    app: any    # Reference to the app, since we need that context but its broken in some areas
    tag: str = "story"
    id: str = field(default_factory=lambda: str(uuid.uuid4()))  
    route: str = None
    is_tutorial_story: bool = False     # Whether the tutorial route was called for this story. We will handle things differently

    # The template used for this story, and if we have created its content yet
    template: str = "blank"
    template_created: bool = False

    # This list of widgets in the workspace for our tabs system, and which widget is active
    visible_widgets: list = field(default_factory=list)
    workspace_selected_index: int = 0
    visible_mobile_widget: str = None   # Mobile only shows one widget at a time. This is ignored on desktop

    # Our list of widgets and folders contained in the story
    widgets: dict = field(default_factory=dict)
    folders: dict = field(default_factory=dict)

    # Additional views (widgets) that are popped out in new windows (not in use rn)
    additional_views: list = field(default_factory=list)

    # Give us our paths based on the id after object creation
    def __post_init__(self):

        # Set our route and create template content
        self.route = f"stories/{self.id}"
        if self.template_created == False:
            self.template_created = True
            ft.context.page.run_task(self.create_template_content)
            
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
            story_data['app'] = None
            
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
            path = self.get_content_directory_path()

        try:
            
            # Clean up names for folders created through the UI.
            name = name.rstrip()
            name = sanitize(name)
            if not name:
                ft.context.page.show_dialog(shad.Toast("Folder name cannot be empty", variant=shad.ToastVariant.DESTRUCTIVE))
                return
            folder_path = os.path.join(path, name)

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

        # Delete google docs in cloud first
        if widget.tag == "google_doc":

            success, error = await self.run_google_doc_cloud_action(widget, "delete")
            if not success:
                ft.context.page.show_dialog(shad.Toast(f"Error deleting {widget.title} in the cloud: {error}", variant=shad.ToastVariant.DESTRUCTIVE))
                return

        # If we delete the file successfully, remove it from the story and visible widgets
        if await delete_file(widget.get_file_path()):
            self.widgets.pop(widget_id, None)
            if widget_id in self.visible_widgets:
                self.visible_widgets = [w for w in self.visible_widgets if w != widget_id]
                if self.workspace_selected_index >= len(self.visible_widgets):
                    self.workspace_selected_index = max(0, len(self.visible_widgets) - 1)

            ft.context.page.show_dialog(shad.Toast(f"Deleted {widget.title}"))

    # Called to show the widget in the workspace
    async def show_widget(self, e: ft.Event[ft.Control]=None, widget_id: str=None):
        ''' Shows this widget in the workspace if it is hidden '''

        widget_id = e.control.data if e else widget_id
        if not widget_id:
            print("Error: No widget ID found in event control data")
            return

        # Mobile, just set the visible mobile widget and return early, so we don't effect desktop settings
        if not self.app.is_mobile:
            self.visible_mobile_widget = widget_id
            print(f"Visible mobile widget set to {self.visible_mobile_widget}")
            #TODO: Google doc??
            return

        print("Mobile check wrong")

        # Already showing, focus the tab and return early
        if widget_id in self.visible_widgets:
            for i, w_id in enumerate(self.visible_widgets):
                if w_id == widget_id:
                    self.workspace_selected_index = i
                    return
            return

        # Check widget is valid
        widget = self.get_widget_by_id(widget_id)
        if not widget:
            return

        # Opens the doc in the cloud, they never touch the workspace
        if widget.__getattribute__('tag') == 'google_doc':

            result, error = await self.run_google_doc_cloud_action(widget, "show")
            if not result:
                ft.context.page.show_dialog(shad.Toast(f"Error opening {widget.title} in the cloud: {error}"))
            return  # Docs never touch workspace no matter what

        # Add the new widget id to the list and focus it
        # Reassign (not mutate) so the observable Story notifies and re-renders
        self.visible_widgets = [*self.visible_widgets, widget_id]
        #yield   # Wait for the update
        await asyncio.sleep(0.1)
        self.workspace_selected_index = len(self.visible_widgets) - 1

    # Called to hide the widget from the workspace
    async def hide_widget(self, e: ft.Event[ft.Control]):
        ''' Hides this widget from the workspace but keeps it in the story and rail '''

        # Mobile should never be able to be called, but if it is just return early, since it needs no logic
        if self.app.is_mobile:
            return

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

            # Touch the observable by reassigning the list
            self.visible_widgets = remaining

    async def move_widget(self, widget_id: str, new_directory: str) -> bool:
        '''Moves a widget to a new directory.'''

        # Grab the widget
        widget = self.get_widget_by_id(widget_id)
        if not widget:
            return False

        # Set the new directory and sanitize it
        new_directory = str(new_directory).strip()
        if not new_directory:
            return False

        # Google docs special
        if widget.tag == "google_doc":
            
            result, error = await self.run_google_doc_cloud_action(widget, 'move', new_directory=new_directory)
            if not result:
                ft.context.page.show_dialog(shad.Toast(f"Error moving {widget.title} in the cloud: {error}", variant=shad.ToastVariant.DESTRUCTIVE))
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
        

        
    # Called when deleting a folder from our story
    async def delete_folder(self, full_path: str):
        ''' Deletes a folder from our story structure '''

        full_norm = os.path.normcase(os.path.abspath(full_path))

        def is_inside(path: str) -> bool:
            path_norm = os.path.normcase(os.path.abspath(path))
            return path_norm == full_norm or path_norm.startswith(full_norm + os.sep)

        shutil.rmtree(full_path)

        removed_ids = {
            widget_id for widget_id, widget in self.widgets.items()
            if widget.directory_path and is_inside(widget.directory_path)
        }
        remaining_visible = [widget_id for widget_id in self.visible_widgets if widget_id not in removed_ids]
        removed_before_selected = sum(
            widget_id in removed_ids
            for widget_id in self.visible_widgets[:self.workspace_selected_index]
        )
        self.workspace_selected_index = max(
            0, min(self.workspace_selected_index - removed_before_selected, len(remaining_visible) - 1)
        )
        self.visible_widgets = remaining_visible
        if self.workspace_selected_index >= len(self.visible_widgets):
            self.workspace_selected_index = max(0, len(self.visible_widgets) - 1)
        self.widgets = {
            widget_id: widget for widget_id, widget in self.widgets.items()
            if widget_id not in removed_ids
        }
        self.folders = {
            folder_path: folder for folder_path, folder in self.folders.items()
            if not is_inside(folder_path)
        }
        await self.save_file()

    # Called when moving a folder to a new location
    async def move_folder(self, old_path: str, new_parent_path: str) -> bool:
        '''Moves a folder into an existing parent and updates descendant paths.'''
        old_norm = os.path.normcase(os.path.abspath(old_path))
        folder_path = next(
            (path for path in self.folders if os.path.normcase(os.path.abspath(path)) == old_norm),
            None,
        )
        if folder_path is None:
            raise FileNotFoundError(f"Folder not found in story: {old_path}")

        old_path = os.path.normpath(folder_path)
        new_parent_path = os.path.normpath(new_parent_path)
        parent_norm = os.path.normcase(os.path.abspath(new_parent_path))
        if parent_norm == old_norm or parent_norm.startswith(old_norm + os.sep):
            raise ValueError("Cannot move a folder into itself or its subfolders")

        new_path = os.path.join(new_parent_path, os.path.basename(old_path))
        new_norm = os.path.normcase(os.path.abspath(new_path))
        if new_norm == old_norm:
            return False
        if not os.path.isdir(new_parent_path):
            raise NotADirectoryError(f"Destination folder does not exist: {new_parent_path}")
        if os.path.lexists(new_path) or any(
            os.path.normcase(os.path.abspath(path)) == new_norm
            or os.path.normcase(os.path.abspath(path)).startswith(new_norm + os.sep)
            for path in self.folders
        ):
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

        self.folders = {
            relocated_path(path) or path: folder
            for path, folder in self.folders.items()
        }

        moved_widgets = []
        for widget in self.widgets.values():
            widget_path = widget.directory_path
            updated_path = relocated_path(widget_path) if widget_path else None
            if updated_path is not None:
                widget.directory_path = updated_path
                moved_widgets.append(widget)

        failed_widgets = []
        for widget in moved_widgets:
            if await widget.save_file() is False:
                failed_widgets.append(widget.title)
        await self.save_file()
        self.notify()
        if failed_widgets:
            raise OSError(f"Folder moved, but could not save widgets: {', '.join(failed_widgets)}")
        return True

    async def rename_folder(self, old_path: str, new_path: str):
        ''' Renames the folder in our story structure '''

        old_path = os.path.normpath(old_path)
        new_path = os.path.normpath(new_path)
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

        folders = {}
        for folder_path, folder in self.folders.items():
            folder_norm = os.path.normcase(os.path.normpath(folder_path))
            if folder_norm == old_norm:
                folder.name = os.path.basename(new_path)
                folders[new_path] = folder
            elif folder_norm.startswith(old_norm + os.sep):
                relative = os.path.relpath(folder_path, old_path)
                folders[os.path.join(new_path, relative)] = folder
            else:
                folders[folder_path] = folder
        self.folders = folders

        for widget in self.widgets.values():
            await widget.save_file()
        await self.save_file()
        self.notify()
        
    def start_periodic_worker(self, page: ft.Page):
        #if page.route == "/tutorial":
            #page.overlay.append(run_tutorial(self))
            #return
        self._periodic_worker_running = True
        self._periodic_worker = ft.context.page.run_task(self._periodic_save_widget)

    def stop_periodic_worker(self):
        self._periodic_worker_running = False
        worker = getattr(self, "_periodic_worker", None)
        if worker is not None:
            worker.cancel()

    async def on_view_unmount(self):
        self.stop_periodic_worker()
        if not getattr(self, "_cloud_pull_in_progress", False):
            await self.save_widgets()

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

    def widget_builder(self, tag: str) -> callable:
        from models.widgets.manuscript import Manuscript
        from models.widgets.note import Note
        from models.widgets.canvas import Canvas
        from models.widgets.canvas_board import CanvasBoard
        from models.widgets.template import Template
        from models.widgets.plotline import Plotline
        from models.widgets.map import Map
        from models.widgets.relationship_map import RelationshipMap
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
            case "relationship_map":
                return RelationshipMap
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
    async def create_widget(self, title: str, tag: str, directory_path: str=None, update: bool=True, **kwargs) -> ft.Control:
        ''' Creates our new widget based on the tag passed in and directory_path passed in'''
        from utils.check_unique import check_widget_unique

        if directory_path is None:
            directory_path = self.get_content_directory_path()

        # Widgets in the same folder share a filename pattern, so titles must be unique per tag within a folder
        if not check_widget_unique(self, title, None, tag, directory_path):
            ft.context.page.show_dialog(shad.Toast(f"A {tag.replace('_', ' ')} named '{title}' already exists in that folder", variant=shad.ToastVariant.DESTRUCTIVE))
            return

        title = sanitize(title)
        if not title:
            ft.context.page.show_dialog(shad.Toast(f"Invalid title", variant=shad.ToastVariant.DESTRUCTIVE))
            return
            
        # Build the widget object
        widget = self.widget_builder(tag)(
            title=title, 
            directory_path=directory_path, 
            tag=tag,
            **kwargs
        )

        if not widget:
            return None

        # For google doc, make sure creates in cloud before proceeding. 
        if widget.tag == 'google_doc':
            
            success, error = await self.run_google_doc_cloud_action(widget, 'create')

            # Handle errors
            if not success:
                ft.context.page.show_dialog(shad.Toast(f"Error creating Google Doc {title} in the cloud: {error}", variant=shad.ToastVariant.DESTRUCTIVE))
                return None

            # Save and add to widgets like normal
            await widget.save_file()
            self.widgets[widget.id] = widget

            # Notify the user that the Google Doc was created successfully in the cloud and open it
            
            await self.run_google_doc_cloud_action(widget, 'show')    # Show the widget in the cloud
            return widget

        # Save our widget to our widgets list
        if await widget.save_file():
            self.widgets[widget.id] = widget       
            if update:

                # Mobile
                if not self.app.is_mobile:
                    await self.show_widget(widget_id=widget.id)
                    return widget

                # Desktop
                self.visible_widgets = [*self.visible_widgets, widget.id]
                self.workspace_selected_index = len(self.visible_widgets) - 1
            return widget
        return None 

    async def rename_widget(self, widget_id: str, new_title: str) -> bool:
        widget = self.widgets.get(widget_id)
        if not widget:
            print("Error: Widget not found")
            return

        # Sanitize the new title to ensure it is safe for use as a filename
        new_title = sanitize(new_title)
        if not new_title:
            ft.context.page.show_dialog(shad.Toast(f"Title cannot be empty", variant=shad.ToastVariant.DESTRUCTIVE))
            return False

        if widget.tag == "google_doc":
            result, error = await self.run_google_doc_cloud_action(widget, 'rename', title=new_title)
            if not result:
                ft.context.page.show_dialog(shad.Toast(f"Error renaming Google Doc: {error}", variant=shad.ToastVariant.DESTRUCTIVE))
                return False

        # Check if any widgets exist in that directory with matching tab and title
        for w in self.widgets.values():
            # Check no widget exists with same title in the new directory
            if w.get_file_path() == os.path.join(widget.directory_path, get_filename(new_title, widget.tag)):
                ft.context.page.show_dialog(shad.Toast(f"A widget with the name '{new_title}' already exists in the current folder.", variant=shad.ToastVariant.DESTRUCTIVE))
                return False

        # Delete old file, update the title and it will save to its new filename
        await delete_file(widget.get_file_path())
        widget.title = new_title
        await widget.save_file()
        return True

    async def run_google_doc_cloud_action(self, widget, action: str, title: str="Invalid Name", new_directory: str="") -> (bool | str):
        ''' Runs a cloud action for this Google Doc widget, returning a bool of the cloud actions success '''

        match action:
            case 'create':
                if not self.app.is_cloud_authed():
                    ft.context.page.show_dialog(shad.Toast(f"Connect to Google Drive to create {widget.title}", variant=shad.ToastVariant.DESTRUCTIVE))
                    return (False, "Not authenticated")
                # Run the cloud action for creating
                ft.context.page.show_dialog(shad.Dialog(f"Creating Google Doc {widget.title} in the cloud...", modal=True, variant=shad.DialogVariant.ALERT))
                # Docs share the widget's safe name, so the Drive name matches "<title>" next to "Google doc <title>.json"
                safe_title = sanitize(widget.title)
                try:
                    document = await asyncio.to_thread(
                        google_drive.create_doc,
                        self.get_directory_path(),
                        safe_title,
                        widget.directory_path,
                    )
                except (OSError, ValueError, google_drive.SecureStorageError,
                        RefreshError, TransportError, HttpError, httplib2.HttpLib2Error) as error:
                    ft.context.page.pop_dialog()  # Close the creating dialog if there was an error
                    return (False, google_drive.describe_error(error))
                link = document.get('webViewLink') or f"https://drive.google.com/file/d/{document['id']}/view"
                widget.__setattr__('title', safe_title)
                widget.__setattr__('drive_file_id', document['id'])
                widget.__setattr__('link', link)
                widget.__setattr__('web_link', link)
                await widget.save_file()    # Makes sure we save with updated web link
                ft.context.page.pop_dialog()  # Close the creating dialog if successful
                ft.context.page.show_dialog(shad.Toast(f"Google Doc {title} created successfully in the cloud."))
                return (True, "")
            case 'rename':
                if not self.app.is_cloud_authed():
                    ft.context.page.show_dialog(shad.Toast(f"Connect to Google Drive to rename {widget.title}", variant=shad.ToastVariant.DESTRUCTIVE))
                    return (False, "Not authenticated")
                ft.context.page.show_dialog(shad.Dialog(f"Renaming {widget.title} in Google Drive...", modal=True, variant=shad.DialogVariant.ALERT))
                try:
                    await asyncio.to_thread(
                        google_drive.rename_doc,
                        widget.drive_file_id,
                        title,
                    )
                except (OSError, ValueError, google_drive.SecureStorageError,
                        RefreshError, TransportError, HttpError, httplib2.HttpLib2Error) as error:
                    ft.context.page.pop_dialog()  # Close the renaming dialog if there was an error
                    return (False, google_drive.describe_error(error))
                ft.context.page.pop_dialog()  # Close the renaming dialog if successful
                return (True, "")
            case 'delete':
                # make sure we're connected to google
                if not self.app.is_cloud_authed():
                    ft.context.page.show_dialog(shad.Toast(f"Connect to Google Drive to delete {widget.title}", variant=shad.ToastVariant.DESTRUCTIVE))
                    return (False, "Not authenticated to Google Drive")
                ft.context.page.show_dialog(shad.Dialog(f"Deleting {widget.title} from Google Drive...", modal=True, variant=shad.DialogVariant.ALERT))
                try:
                    await asyncio.to_thread(
                        google_drive.delete_doc,
                        widget.drive_file_id,
                    )
                except (OSError, ValueError, google_drive.SecureStorageError,
                        RefreshError, TransportError, HttpError, httplib2.HttpLib2Error) as error:
                    ft.context.page.pop_dialog()  # Close the deleting dialog if successful
                    return (False, google_drive.describe_error(error))
                ft.context.page.pop_dialog()  # Close the deleting dialog if successful
                return (True, "")
            case 'show':
                ft.context.page.show_dialog(shad.Toast(f"Opening {widget.title} in your browser..."))
                return (webbrowser.open(widget.web_link), "")
            case 'move':
                # Check we are connected and can move cloud first, then do it locally
                if not self.app.is_cloud_authed():
                    ft.context.page.show_dialog(shad.Toast(f"Connect to Google Drive to move {widget.title}", variant=shad.ToastVariant.DESTRUCTIVE))
                    return (False, "Not authenticated to Google Drive")
                ft.context.page.show_dialog(shad.Dialog(f"Moving {widget.title} in cloud...", modal=True, variant=shad.DialogVariant.ALERT))
                try:
                    await asyncio.to_thread(
                        google_drive.move_doc,
                        self.get_directory_path(),
                        widget.drive_file_id,
                        new_directory,
                    )
                except (OSError, ValueError, google_drive.SecureStorageError,
                        RefreshError, TransportError, HttpError, httplib2.HttpLib2Error) as error:
                    ft.context.page.pop_dialog()  # Close the moving dialog if there was an error
                    return (False, google_drive.describe_error(error))
                ft.context.page.pop_dialog()  # Close the moving dialog if successful
                return (True, "")
            case _:
                return (False, "Invalid action")
        

@ft.component
def StoryView(story: Story) -> ft.View:
    ''' Builds our 'view' (page) that consists of our menubar, rails, and workspace '''
    from view_components.desktop.menu_bar import MenuBar
    from view_components.desktop.tree_view_rail import TreeViewRail
    from view_components.desktop.workspace import Workspace
    from view_components.mobile.menu_bar import MobileMenuBar
    from view_components.mobile.workspace import MobileWorkspace
    from view_components.mobile.file_browser import TreeViewDrawer

    app = ft.use_context(AppContext)

    # Set ourp age title
    ft.context.page.title = f"StoryBoard (alpha) - {story.title}"   

    # Set auto saving and unset it when we unmount
    ft.on_mounted(lambda: story.start_periodic_worker(ft.context.page))
    ft.on_unmounted(story.on_view_unmount)


    return ft.View(
        route=ft.use_view_path(),
        disabled=app.cloud_syncing,
        padding=0,
        spacing=0,
        drawer=TreeViewDrawer(story) if not story.app.is_mobile else None,   # Drawer on mobile (flipped for testing)
        controls=[
            MenuBar(),
            ft.Container(
                bgcolor=ft.Colors.SURFACE,
                expand=True,
                content=ft.Row([
                    TreeViewRail(),
                    Workspace(story),
                ], spacing=0, expand=True)
            ),
        ] if story.app.is_mobile else [ # Flipped for testing
            ft.SafeArea(
                expand=True,
                content=ft.Column(
                    expand=True,
                    spacing=0,
                    controls=[
                        MobileWorkspace(story),
                        MobileMenuBar(story)
                    ]
                ),
            )
        ],
    )

