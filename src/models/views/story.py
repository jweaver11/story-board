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
from dataclasses import dataclass, field, fields, asdict, InitVar, is_dataclass
from contexts.contexts import AppContext, SettingsContext
from utils.delete_file import delete_file
from utils.check_unique import get_filename
from utils.google_drive import run_google_doc_action

# Folders that sit inside the story
@ft.observable
@dataclass
class Folder:
    name: str
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    expanded: bool = True
    color: str = "primary"
    created_at: float = field(default_factory=lambda: time.time())
    notes: str = ""
    children: list = field(default_factory=list)    # The sub folders and widgets contained in this folder

# Story class that contains all data and methods for a story
@ft.observable
@dataclass
class Story:   
 
    title: str
    app: any = None    # Reference to the app, since we need that context but its broken in some areas
    tag: str = "story"
    id: str = field(default_factory=lambda: str(uuid.uuid4()))  
    drive_file_id: str = None   # The google drive file ID for the folder containing this story (sanitized title). Gets set upon first cloud push action
    route: str = None
    is_tutorial_story: bool = False     # Whether the tutorial route was called for this story. We will handle things differently

    # The template used for this story, and if we have created its content yet
    template: str = "blank"
    initialize_template: InitVar[bool] = False

    # This list of widgets in the workspace for our tabs system, and which widget is active
    visible_widgets: list = field(default_factory=list)
    workspace_selected_index: int = 0
    visible_mobile_widget: str = None   # Mobile only shows one widget at a time. This is ignored on desktop

    # Our list of widgets and folders contained in the story
    widgets: dict[str, dataclass] = field(default_factory=dict)
    folders: dict[str, Folder] = field(default_factory=dict)    # Folder structure is stored in story metadata

    # Ties between widgets to widgets or widgets to folders within a story
    ties: list[str, str] = field(default_factory=list)

    # Additional views (widgets) that are popped out in new windows (not in use rn)
    additional_views: list = field(default_factory=list)

    # Give us our paths based on the id after object creation
    def __post_init__(self, initialize_template: bool):

        # Set our route and create template content
        self.route = f"stories/{self.id}"

        # Give us our initial content folder if none exists
        if not self.folders:
            self.folders['base'] = Folder(name='base', id='base')

        # Create our template content if requested
        if initialize_template:
            ft.context.page.run_task(self.create_template_content)

        # Load our folders into dataclass objects
        self.folders = {
            folder_path: Folder(**folder_data) if isinstance(folder_data, dict) else folder_data
            for folder_path, folder_data in self.folders.items()
        }

        # Load our widgets
        self.load_widgets()
        
    # Path to story's main directory folder
    def get_directory_path(self, title: str="") -> str:
        return os.path.join(constants.STORIES_DIRECTORY_PATH, sanitize(f"{self.title if not title else title}"))

    # Path to widgets directory within the story's main directory
    def get_widgets_directory_path(self) -> str:
        return os.path.join(self.get_directory_path(), "widgets")

    # Returns our filename for comparison or file saving purposes (title+tag+id)
    def get_filename(self) -> str:
        return "metadata.json"

    # Get widget object by its unique ID.
    def get_widget_by_id(self, id: str) -> dataclass:
        return self.widgets.get(id, None)

    def get_folder_by_id(self, id: str) -> dataclass:
        return self.folders.get(id, None)

    # Sets the active widget ID for the story
    def set_active_widget_id(self, widget_id: str):
        self.active_widget_id = widget_id

    # Called whenever there are changes in our data that need to be saved
    async def save(self):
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

            story_data.pop('app')
            
            # Save the data to the file (creates file if doesnt exist)
            with open(file_path, "w", encoding='utf-8') as f:   
                def _to_json(o):    # Converts sub dataclasses to dict
                    if is_dataclass(o):
                        return {f_.name: getattr(o, f_.name) for f_ in fields(o)}
                    return str(o)
                json.dump(story_data, f, indent=4, default=_to_json)
        
        # Handle errors
        except Exception as e:
            print(f"Error saving story data: {e}")

    def add_tie(self, source_id: str, target_id: str):
        ''' Adds a tie between two widgets or a widget and a folder within the story '''
        # Check if the tie already exists (in either direction) to avoid duplicates 
        for tie in self.ties:
            if tie == (source_id, target_id) or tie == (target_id, source_id):
                return
        self.ties.append((source_id, target_id))
        self.notify()

    def remove_tie(self, source_id: str, target_id: str):
        ''' Removes a tie between two widgets or a widget and a folder within the story '''
        for tie in self.ties:
            if tie[0] == source_id and tie[1] == target_id or tie[0] == target_id and tie[1] == source_id:
                self.ties.remove(tie)
        self.notify()

    # Creates our template content based on the selected template
    async def create_template_content(self):

        # Grab our base folder, and make sure it exists
        base_folder = self.folders.get('base', None)
        if not base_folder:
            self.folders['base'] = Folder(name='base')
            base_folder = 'base'

        match self.template:
            case "blank":   
                await self.create_widget("Summary", "manuscript")
            case "default":
                self.create_folder(name="Items")
                self.create_folder(name="Maps")
                self.create_folder(name="Research")
                self.create_folder(name="Scenes")
                self.create_folder(name="Worlds")
                self.create_folder(name="Planning")
                characters_folder: Folder = self.create_folder(name="Characters")
                self.create_folder(name="Main", parent_folder_id=characters_folder.id)
                self.create_folder(name="Supporting", parent_folder_id=characters_folder.id)
                self.create_folder(name="Background", parent_folder_id=characters_folder.id)
                plot_folder: Folder = self.create_folder(name="Plot")
                book_1_folder: Folder = self.create_folder(name="Book 1", parent_folder_id=plot_folder.id)
                self.create_folder(name="Chapter 1", parent_folder_id=book_1_folder.id)
                self.create_folder(name="Chapter 2", parent_folder_id=book_1_folder.id)
                self.create_folder(name="Chapter 3", parent_folder_id=book_1_folder.id)
                await self.create_widget("Summary", "manuscript")
            case _:
                await self.create_widget("Summary", "manuscript")
                    

    # Called when a new folder is created.
    def create_folder(self, name: str, parent_folder_id: str='base', color: str="primary"):
        ''' Creates a new folderinside of our story structure for content organization '''

        parent_folder = self.folders.get(parent_folder_id)
        if parent_folder is None:
            raise ValueError(f"Parent folder '{parent_folder_id}' does not exist.")

        # Create the new folder with its given name, and add it to our folders dict
        new_folder = Folder(name=name, color=color)
        self.folders[new_folder.id] = new_folder

        # Add the new folder as a child of the parent folder
        parent_folder.children.append(new_folder.id)
        ft.context.page.run_task(self.save)
        return new_folder


    async def delete_widget(self, widget_id: str):
        ''' Deletes a widget from our story '''

        widget = self.widgets.get(widget_id)
        if not widget:
            print("Error finding widget")
            return

        # Delete google docs in cloud first. If we fail, stop the delete
        if widget.tag == "google_doc":
            ft.context.page.show_dialog(
                shad.Dialog("Deleting Google Doc in your Google Drive...", content=ft.ProgressRing(), variant=shad.DialogVariant.ALERT, modal=True)
            )

            success, error = await self.run_google_doc_cloud_action(widget, "delete", widget.title)
            ft.context.page.pop_dialog()  # Close the progress dialog
            if not success:
                ft.context.page.show_dialog(shad.Toast(f"Error deleting {widget.title} in the cloud: {error}", variant=shad.ToastVariant.DESTRUCTIVE))
                return

        # If we delete the file successfully, remove it from the story and visible widgets
        if await delete_file(widget.get_file_path()):
            # Remove from widgets dict and folders children
            self.widgets.pop(widget_id, None)
            self.ties = [tie for tie in self.ties if widget_id not in tie]
            for folder in self.folders.values():
                if widget_id in folder.children:
                    folder.children.remove(widget_id)
                    break

            # Reset mobile workspace if this was the visible widget
            if self.visible_mobile_widget == widget_id:     
                self.visible_mobile_widget = None
            # Remove it from our workspace tabs on desktop
            if widget_id in self.visible_widgets:
                removed_index = self.visible_widgets.index(widget_id)
                remaining_widgets = [w for w in self.visible_widgets if w != widget_id]
                if removed_index < self.workspace_selected_index:
                    self.workspace_selected_index -= 1
                self.workspace_selected_index = min(
                    max(0, self.workspace_selected_index),
                    max(0, len(remaining_widgets) - 1),
                )
                self.visible_widgets = remaining_widgets

            ft.context.page.show_dialog(shad.Toast(f"Deleted {widget.title}"))

        # Catch errors where google doc deleted by user in cloud, and no longer exists
        else:
            message = f"Could not delete the local widget {widget.title}."
            if widget.tag == "google_doc":
                message += " The Google Doc was already moved to the trash."
            ft.context.page.show_dialog(shad.Toast(message, variant=shad.ToastVariant.DESTRUCTIVE))
        await self.save()

    # Called to show the widget in the workspace
    async def show_widget(self, e: ft.Event[ft.Control]=None, widget_id: str=None):
        ''' Shows this widget in the workspace if it is hidden '''

        widget_id = e.control.data if e else widget_id
        if not widget_id:
            print("Error: No widget ID found in event control data")
            return

        # Check widget is valid
        widget = self.get_widget_by_id(widget_id)
        if not widget:
            return

        # Mobile only shows one widget at a time.
        if self.app.is_mobile:
            self.visible_mobile_widget = widget_id
            return

        if widget_id in self.visible_widgets:
            self.workspace_selected_index = self.visible_widgets.index(widget_id)
            return

        # Add the new widget id to the list and focus it
        # Reassign (not mutate) so the observable Story notifies and re-renders
        self.visible_widgets = [*self.visible_widgets, widget_id]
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

    async def move_widget(self, widget_id: str, new_parent_folder_id: str):
        '''Moves a widget to a new directory.'''

        # Grab the widget
        widget = self.get_widget_by_id(widget_id)
        new_parent_folder = self.get_folder_by_id(new_parent_folder_id)
        if not widget or not new_parent_folder:
            return False

        old_parent_folder = next(
            (folder for folder in self.folders.values() if widget_id in folder.children),
            None,
        )
        if old_parent_folder is new_parent_folder:
            return False

        # Remove from old parent folder
        if old_parent_folder is not None:
            old_parent_folder.children.remove(widget_id)

        # Add to new parent folder
        new_parent_folder.children.append(widget_id)
        await self.save()
        return True
        
    # Called when deleting a folder from our story
    async def delete_folder(self, folder_id: str):
        ''' Deletes a folder from our story structure '''

        # Recursion delete sub folders
        async def delete_sub_folders(folder_id: str):
            folder = self.get_folder_by_id(folder_id)
            if not folder:
                return

            # Go through the children. if its a folder, recall this delete function recursively. Otherwise its a widget, so delete it
            for child_id in list(folder.children):
                child = self.get_folder_by_id(child_id)
                if child:
                    await delete_sub_folders(child.id)
                else:
                    child = self.get_widget_by_id(child_id)
                    if child:
                        await self.delete_widget(child.id)

            # Finally remove the folder from the story's folder dictionary
            self.ties = [tie for tie in self.ties if folder.id not in tie]
            for parent_folder in self.folders.values():
                if folder.id in parent_folder.children:
                    parent_folder.children.remove(folder.id)
            self.folders.pop(folder.id, None)

        await delete_sub_folders(folder_id)
        await self.save()
                

    # Moves a folder to a new parent folder within the story
    def move_folder(self, folder_id: str, new_parent_folder_id: str):
        if folder_id == new_parent_folder_id:
            return False

        folder = self.get_folder_by_id(folder_id)
        if folder is None:
            return False

        new_parent_folder = self.get_folder_by_id(new_parent_folder_id)
        if new_parent_folder is None:
            raise ValueError(f"Parent folder '{new_parent_folder_id}' does not exist.")

        descendant_ids = [folder.id]
        while descendant_ids:
            descendant_id = descendant_ids.pop()
            if descendant_id == new_parent_folder_id:
                raise ValueError("A folder cannot be moved into itself or one of its descendants.")
            descendant = self.get_folder_by_id(descendant_id)
            if descendant is not None:
                descendant_ids.extend(
                    child_id for child_id in descendant.children
                    if child_id in self.folders
                )

        # Remove from old parent folder's children list
        old_parent_folder = next(
            (candidate for candidate in self.folders.values() if folder.id in candidate.children),
            None,
        )
        if old_parent_folder is new_parent_folder:
            return False
        if old_parent_folder is not None:
            old_parent_folder.children.remove(folder.id)
            old_parent_folder.notify()

        # Add to new parent folder's children list
        new_parent_folder.children.append(folder.id)
        new_parent_folder.notify()
        ft.context.page.run_task(self.save)
        return True
        
    def start_periodic_worker(self, page: ft.Page):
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
            for _ in range(300):
                if not self._periodic_worker_running:
                    break
                await asyncio.sleep(1)
            await self.save_widgets()   # Saves all widgets in the 

    # Saves the widgets
    async def save_widgets(self):
        for widget in self.widgets.values():
            await widget.save()      

    # Called on story startup to load all our content objects
    def load_widgets(self):
        ''' Loads our content from our content folder inside of our story folder '''

        # If we are being re-loaded after settings or another story, clear our content so we can load it fresh
        widgets = {}
        
        # Check if the characters folder exists. Creates it if it doesn't. Exists in case people delete this folder
        if not os.path.exists(self.get_widgets_directory_path()):
            try:
                os.makedirs(self.get_widgets_directory_path())    
            except Exception:
                pass
            return  # Since this didn't exist, there is no content

        # Loads all files inside the content directory and its sub folders
        for dirpath, dirnames, filenames in os.walk(self.get_widgets_directory_path()):
            for filename in filenames:

                # All our objects are stored as JSON, so if not we skip
                if filename.endswith(".json"):
                    file_path = os.path.join(dirpath, filename)   
                    
                    try:

                        # Read the JSON file and set our data
                        with open(file_path, "r", encoding='utf-8') as f:
                            widget_data: dict = json.load(f) or {}
                        
                        # Extract the title, directory, and unique widget id
                        tag = widget_data.get("tag", "")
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

        match tag:
            case "manuscript":
                return Manuscript
            case "note":
                return Note
            case "canvas":
                return Canvas
            case "canvas_board":
                return CanvasBoard
            case "template" | "world" | "character" | "item" | "weapon" | "armor" | "macguffin":    # Built in templates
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
            case "web_view" | "google_doc":
                return WebView
            case _:     # All custom made template widgets could be named anything, so we treat them as templates
                return Template
        
    # Called to create a new widget based on tag (document, note, character, etc)
    async def create_widget(self, title: str, tag: str, parent_folder_id: str='base', **kwargs) -> ft.Control:
        ''' Creates our new widget based on the tag passed in and directory_path passed in'''
        
        # Set default parent folder if not provided or invalid
        if not self.folders.get(parent_folder_id):
            self.folders['base'] = Folder(name='base')
            parent_folder_id = 'base'
            
        # Build the widget object
        widget = self.widget_builder(tag)(
            title=title, 
            directory_path=self.get_widgets_directory_path(), 
            tag=tag,
            **kwargs
        )

        # Check widget good
        if not widget:
            return None

        # Special handling for Google Docs
        if widget.tag == 'google_doc':
            ft.context.page.show_dialog(
                shad.Dialog("Creating Google Doc in your Google Drive...", content=ft.ProgressRing(), variant=shad.DialogVariant.ALERT, modal=True)
            )

            # Run create in cloud
            success, error = await self.run_google_doc_cloud_action(widget, 'create', widget.title)
            ft.context.page.pop_dialog()

            # If it couldnt create in cloud, return and dont proceed with local save and return early
            if not success:
                ft.context.page.show_dialog(shad.Toast(f"Error creating Google Doc {title} in the cloud: {error}", variant=shad.ToastVariant.DESTRUCTIVE))
                return None

        # All other widgets (and after google doc successfully created in cloud)
        if await widget.save():
            # Add it to the widgets dict, and to its parent folder's children list
            self.widgets[widget.id] = widget       
            self.folders[parent_folder_id].children.append(widget.id)
            await self.save()

            # Mobile
            if self.app.is_mobile:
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
            return False

        # Skip if the new title is the same as the current title
        if new_title == widget.title:
            return True

        # Rename google docs in cloud first
        if widget.tag == "google_doc":
            ft.context.page.show_dialog(
                shad.Dialog(
                    "Renaming Google Doc in your Google Drive...",
                    content=ft.ProgressRing(),
                    variant=shad.DialogVariant.ALERT,
                    modal=True
                )
            )
            result, error = await self.run_google_doc_cloud_action(widget, 'rename', title=new_title)
            ft.context.page.pop_dialog()
            if not result:
                ft.context.page.show_dialog(shad.Toast(f"Error renaming Google Doc: {error}", variant=shad.ToastVariant.DESTRUCTIVE))
                return False

        # All other widgets (and after google doc renamed in drive). Set new title and save it
        widget.title = new_title
        return True

    async def run_google_doc_cloud_action(self, widget, action: str, title: str="") -> tuple[bool, str]:
        ''' Runs a cloud action for this Google Doc widget, returning a bool of the cloud actions success '''

        return await run_google_doc_action(
            widget=widget,
            action=action,
            story=self,
            title=title,
        )
        

@ft.component
def StoryView(story: Story) -> ft.View:
    ''' Builds our 'view' (page) that consists of our menubar, rails, and workspace '''
    from view_components.desktop.menu_bar import MenuBar
    from view_components.desktop.tree_view_rail import TreeViewRail
    from view_components.desktop.workspace import Workspace
    from view_components.mobile.mobile_app_bar import MobileMenuBar
    from view_components.mobile.mobile_workspace import MobileWorkspace
    from view_components.mobile.mobile_file_browser import tree_view_drawer
    from view_components.mobile.mobile_sidebar import sidebar_end_drawer

    app = ft.use_context(AppContext)

    # Set ourp age title
    ft.context.page.title = f"StoryBoard (alpha) - {story.title}"   

    # Set auto saving and unset it when we unmount
    ft.on_mounted(lambda: story.start_periodic_worker(ft.context.page))
    ft.on_unmounted(story.on_view_unmount)

    print("Width: ", ft.context.page.width)

    return ft.View(
        route=ft.use_view_path(),
        disabled=app.cloud_syncing,
        padding=0,
        spacing=0,
        drawer=tree_view_drawer(story) if story.app.is_mobile else None,   # Drawer on mobile 
        end_drawer=sidebar_end_drawer(story) if story.app.is_mobile and ft.context.page.width < constants.MIN_MOBILE_WIDTH else None,
        floating_action_button_location=ft.FloatingActionButtonLocation.MINI_END_FLOAT,
        floating_action_button=ft.FloatingActionButton(
            icon=ft.Icons.KEYBOARD_DOUBLE_ARROW_LEFT_ROUNDED,
            mini=True,
            on_click=ft.context.page.show_end_drawer,
        ) if story.app.is_mobile and (ft.context.page.width < constants.MIN_MOBILE_WIDTH) else None,
        controls=[      # Desktop controls
            MenuBar(),
            ft.Container(
                bgcolor=ft.Colors.SURFACE,
                expand=True,
                content=ft.Row([
                    TreeViewRail(base_folder=story.get_folder_by_id('base')),
                    Workspace(story),
                ], spacing=0, expand=True)
            ),
        ] if not story.app.is_mobile else [     # Mobile controls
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

