'''
Our model for our self. Contains settings and stories, as well as methods to load them from files on startup (called in main)
'''

from models.views.story import Story
import flet as ft
import os
import json
import shutil
import asyncio
from utils.route_change import route_change
from constants import SETTINGS_FILE_PATH, STORIES_DIRECTORY_PATH
from utils import google_drive
from styles.tooltip import Tooltip
import flet_shadcn_ui as shad
from constants import APP_DATA_PATH

class App:

    # Constructor
    def __init__(self):

        # Dictionary to store all stories by their ID
        self.stories = {}
        self.ignore_settings_change = True  # Ignore settings changes when page is loading itself and saving incorrect changes

        # Controls that the app uses for reference or other parts of the program use
        #self.settings: ft.View = None       # Settings View
        self.settings: dict = {}

        # Cloud controls
        self.cloud_loading = ft.ProgressBar(width=24, bar_height=2, visible=False)  # Progress bar to indicate cloud operations (e.g., push/pull)

        # Cloud menu button for Google Drive actions on the menu bar
        self.cloud_button: ft.PopupMenuButton = ft.PopupMenuButton( 
            icon=ft.Icons.CLOUD_DONE_OUTLINED if self.is_cloud_authed() == True else ft.Icons.CLOUD_OUTLINED,
            icon_color="primary",
            tooltip=Tooltip("Google Drive options"),
            style=ft.ButtonStyle(mouse_cursor=ft.MouseCursor.CLICK, shape=ft.RoundedRectangleBorder(radius=6)),
            menu_padding=0,
            popup_animation_style=ft.AnimationStyle(
                ft.Duration(milliseconds=200),
                ft.Duration(milliseconds=200),
                ft.AnimationCurve.DECELERATE, 
                ft.AnimationCurve.DECELERATE
            )
        )    

        # The control that holds the cloud buttons functionality and the loading bar underneath
        self.cloud_setter = ft.Column([
            self.cloud_button,
            self.cloud_loading,
        ], spacing=0, horizontal_alignment=ft.CrossAxisAlignment.CENTER)

        # Set the initial state of the cloud button based on authentication status
        self.reload_cloud_button(False)

    def is_cloud_authed(self) -> bool:
        ''' Returns True if the app is authenticated with the cloud (Google Drive) '''
        #results = ft.context.page.run_task(ft.Connectivity().get_connectivity)
        #online = any(r != ft.ConnectivityType.NONE for r in results)
        #if not online:
            #print("Offline")
            #return False
        return google_drive.is_authenticated()

    def get_active_story(self) -> Story:
        ''' Returns the currently active story if there is one'''
        page = ft.context.page
        if page.views and isinstance(page.views[0], Story):
            story = page.views[0]
            return story
        return None

    def update_settings_data(self, **kwargs):
        # Allow updating of nested dicts without overriding the entire dict
        def _merge_data(target: dict, updates: dict):
            for key, value in updates.items():
                current_value = target.get(key)
                if isinstance(current_value, dict) and isinstance(value, dict):
                    _merge_data(current_value, value)
                else:
                    target[key] = value

        _merge_data(self.settings, kwargs)  # Merge the new data into the existing data

    # Called whenever there are changes in our data
    async def save_settings(self):
        ''' Saves our current data to the json file '''

        try:
            os.makedirs(APP_DATA_PATH, exist_ok=True)
            # Save the data to the file (creates file if doesnt exist)
            with open(SETTINGS_FILE_PATH, "w", encoding='utf-8') as f:   
                json.dump(self.settings, f, indent=4)
        
        except Exception as e:
            print(f"Error saving settings to {SETTINGS_FILE_PATH}: {e}")

    def delete_story(self, story_id: str) -> str:
        ''' Deletes the story with this id locally (registry entry and its folder). Returns its title '''
        story = self.stories.pop(story_id)
        title = story.data.get('title', 'Story')
        story_dir_path = story.data.get('directory_path')

        if self.settings.story is story:
            self.settings.story = None

        shutil.rmtree(os.path.normcase(os.path.normpath(story_dir_path)))
        return title

    def reload_cloud_button(self, update: bool=True):

        async def handle_connect_cloud(e=None):
            ''' Opens the browser so the user can connect their Google account '''
            
            if ft.context.page.route == "/tutorial":    # Catch tutorial errors
                return ft.context.page.show_dialog(shad.Toast("Action not possible during tutorial", variant=shad.ToastVariant.DESTRUCTIVE))
            
            if self.is_cloud_authed() == True:  # Already authenticated, no need to connect again (should be impossible)
                return

            # Attempt to connect to Google Drive
            try:
                ft.context.page.show_dialog(shad.Toast("Opening browser to connect your Google account..."))
                await asyncio.to_thread(google_drive.authenticate)   
                
                ft.context.page.show_dialog(shad.Toast("Google account connected."))
                self.reload_cloud_button()  # Refresh the cloud button state
            except Exception as ex:
                ft.context.page.show_dialog(shad.Toast(google_drive.describe_error(ex), variant=shad.ToastVariant.DESTRUCTIVE)) # Show error if authentication fails
            

        def handle_push_story(e=None):
            ''' Handles the push story action to Google Drive '''

            story = self.get_active_story()
            if not story:
                ft.context.page.show_dialog(shad.Toast("No story is open to push."))
                return
            
            async def push_story():
                page = ft.context.page
                await page.push_route("/pushing_to_cloud")
                try:
                    return await google_drive.push_story_cloud(self, story)
                finally:
                    await page.push_route(story.route)

            story_title = story.data.get('title', '')

            ft.context.page.show_dialog(
                shad.Dialog(
                    title=F"Push {story_title} to Google Drive?",
                    description=f"This saves {story_title} to your Google Drive from your current device. Make sure this device has the most up-to-date version of your story.",
                    actions=[
                        shad.Button("Cancel", on_click=lambda: ft.context.page.pop_dialog(), color=ft.Colors.ERROR, size=shad.ButtonSize.SM, variant=shad.ButtonVariant.OUTLINE),
                        shad.Button("Confirm", on_click=push_story, color=ft.Colors.PRIMARY, size=shad.ButtonSize.SM, variant=shad.ButtonVariant.OUTLINE),
                    ],
                )
            )

       

        def handle_pull_story(e=None):
            story = self.get_active_story()
            if not story:
                ft.context.page.show_dialog(shad.Toast("No story is open to pull."))
                return
            story_id = story.data.get('id')
            story_title = story.data.get('title', '')

            async def pull_story():

                # Leave the story view first so its components unmount (and flush any saves) BEFORE the files are replaced
                await ft.context.page.push_route("/pulling_from_cloud")
                await asyncio.sleep(0.3)
                old_story = self.stories.get(story_id)
                try:
                    story = await google_drive.pull_story_cloud(app, story_id)
                except Exception:
                    if old_story is not None:
                        await ft.context.page.push_route(old_story.route)
                    else:
                        await ft.context.page.push_route("/")
                    raise
                self.settings.story = story
                await ft.context.page.push_route(story.route)
                return len([f for _, _, files in os.walk(story.data.get('directory_path')) for f in files])

            ft.context.page.show_dialog(
                shad.Dialog(
                    title=f"Pull {story_title} from cloud?",
                    description=ft.Text(f"This pulls {story_title} from your Google Drive to this device. This will overwrite any local data, so make sure the cloud has the most up-to-date version of your story."),
                    actions=[
                        shad.Button("Cancel", on_click=lambda: ft.context.page.pop_dialog(), color=ft.Colors.ERROR, size=shad.ButtonSize.SM, variant=shad.ButtonVariant.OUTLINE),
                        shad.Button("Confirm", on_click=pull_story, color=ft.Colors.PRIMARY, size=shad.ButtonSize.SM, variant=shad.ButtonVariant.OUTLINE)
                    ]
                )
            )
            
        if self.is_cloud_authed() == True:
            self.cloud_button.icon = ft.Icon(ft.Icons.CLOUD_DONE_OUTLINED, ft.Colors.PRIMARY)
            self.cloud_button.items = [
                ft.PopupMenuItem(
                    ft.Text(
                        spans=[
                            ft.TextSpan("Push to Google Drive\n"),
                            ft.TextSpan(
                                "Saves current story to your Google Drive, overwriting any existing cloud data. Use this as a backup, or to pick up where you left off on another device.",
                                style=ft.TextStyle(color=ft.Colors.OUTLINE, size=12), expand=True, 
                            ),
                        ],
                        width=220   # Bind the width, since popupmenuitems styling are jacked up otherwise.
                    ),
                    icon=ft.Icon(ft.Icons.CLOUD_UPLOAD_OUTLINED, ft.Colors.PRIMARY), 
                    on_click=handle_push_story,
                    padding=10,
                    #disabled=not self.get_active_story(),
                    mouse_cursor=ft.MouseCursor.CLICK
                ),
                ft.PopupMenuItem(ft.Divider(), height=10, disabled=True),
                ft.PopupMenuItem(
                    ft.Text(
                        spans=[
                            ft.TextSpan("Pull from Google Drive\n"),
                            ft.TextSpan(
                                "Pull the current story from your Google Drive to this device. This will overwrite any local data, so make sure the cloud has the latest version.", 
                                style=ft.TextStyle(color=ft.Colors.OUTLINE, size=12)
                            )
                        ],
                        width=220   # Bind the width, since popupmenuitems styling are jacked up otherwise.
                    ), 
                    ft.Icon(ft.Icons.CLOUD_DOWNLOAD_OUTLINED, ft.Colors.PRIMARY), 
                    on_click=handle_pull_story, 
                    expand=True, padding=10,
                    #disabled=not self.get_active_story(),
                    mouse_cursor=ft.MouseCursor.CLICK
                )
            ]
        else:
            self.cloud_button.icon = ft.Icon(ft.Icons.CLOUD_OUTLINED, ft.Colors.PRIMARY)
            self.cloud_button.items = [
                ft.PopupMenuItem(
                    ft.Text(
                        spans=[
                            ft.TextSpan("Connect to Google Drive\n"),
                            ft.TextSpan(
                                "Connect your device to Google Drive to enable cloud sync.", 
                                style=ft.TextStyle(color=ft.Colors.OUTLINE, size=12)
                            )
                        ],
                        width=220   # Bind the width, since popupmenuitems styling are jacked up otherwise.
                    ), 
                    ft.Icon(ft.Icons.CLOUD_DOWNLOAD_OUTLINED, ft.Colors.PRIMARY), 
                    on_click=handle_connect_cloud, expand=True, padding=10,
                    mouse_cursor=ft.MouseCursor.CLICK
                )
            ]

        if update:
            self.cloud_setter.update()

    # Called on app startup in main
    def load_settings(self):
        ''' Loads our settings from a JSON file into our rendered settings control. If none exist, creates default settings '''
        from models.dataclasses.settings import create_default_settings

        # Create settings.json file with default data if it doesnt exist
        if not os.path.exists(SETTINGS_FILE_PATH):
            os.makedirs(os.path.dirname(SETTINGS_FILE_PATH), exist_ok=True)  # Ensure directory exists
            with open(SETTINGS_FILE_PATH, "w", encoding='utf-8') as f:
                json.dump(create_default_settings(), f)
        
        try:
            # Read the JSON file
            with open(SETTINGS_FILE_PATH, "r", encoding='utf-8') as f:
                settings_data = json.load(f)

        # If no file exists, create one with default settings
        except(FileNotFoundError):
            print("Settings file not found, creating default settings.")
            settings_data = None  # If there's an error, we will create default settings
                
        # Other errors
        except Exception as e:
            print(f"Error loading settings: {e}")
            settings_data = None  # If there's an error, we will create default settings

        # Sets our app settings to our loaded settings. If none were loaded (I.E. first launch), Settings with create its own defaults
        self.settings = settings_data

    def configure_page(self, page: ft.Page):

        def page_resized(e: ft.WindowEvent):
            # Catch page resizing when app is initializing and ignore them
            if self.ignore_settings_change == True:     
                return
            
            # If we're minmized, save nothing and just return
            if e.page.window.minimized:
                return
    
            # If we maximized the page, just save that, not the size
            if e.page.window.maximized:
                self.update_settings_data(**{'page': {'is_maximized': True}})
                return
            
            # If page not maximized or minimized, save the size
            else:
                self.update_settings_data(**{
                    'page': {
                        'is_maximized': False,
                        'width': e.page.width,
                        'height': e.page.height,
                        'left': e.page.window.left,
                        'top': e.page.window.top,
                    }
                })

        async def save_story(e=None):
            ''' Called when the page is closed. Saves any dirty changes '''
            story = self.get_active_story()
            if story:
                for widget in story.widgets.values():
                    await widget.save_file()
                await story.save_file() # Save the story's file
            else:
                print("No active story to save.")

        # Intercept the close event BEFORE the window tears down so canvas.capture() still works.
        async def on_window_event(e: ft.WindowEvent):
            if e.type == ft.WindowEventType.CLOSE:

                # Save the story thats open (its widgets) and our settings
                await save_story()
                await self.save_settings()  
                
                page.window.prevent_close = False
                await page.window.destroy()

        # Sets our app title
        page.title = "StoryBoard (alpha)"

        # Sets our themes based on settings
        page.theme = ft.Theme(color_scheme_seed=self.settings.get('page', {}).get('theme_color', "blue"))  
        page.dark_theme = ft.Theme(color_scheme_seed=self.settings.get('page', {}).get('theme_color', "blue")) 
        page.theme_mode = self.settings.get('page', {}).get('theme_mode', "dark")  
    
        # Sets the title of our app, padding, and maximizes the window
        page.padding = ft.Padding.only(top=0, left=0, right=0, bottom=0)    

        page.window.prevent_close = True


        # Set the window size as maximized or not
        if self.settings.get('page', {}).get('is_maximized', False):
            page.window.maximized = True
        else:
            width = self.settings.get('page', {}).get('width', 1920)
            height = self.settings.get('page', {}).get('height', 1080)
            left = self.settings.get('page', {}).get('left', 0)
            top = self.settings.get('page', {}).get('top', 0)
            if width is not None:
                page.window.width = width
            if height is not None:
                page.window.height = height
            if left is not None:
                page.window.left = left
            if top is not None:
                page.window.top = top

        # Handle page events
        page.on_resize = page_resized
        page.window.on_event = on_window_event
        page.on_route_change = route_change 
        

        #print("Settings loaded with data: ", self.settings.data)
        page.fonts = {
            "Arial": None,
            "Open Sans": "/fonts/OpenSans-VariableFont_wdth,wght.ttf",
            "Pacifico": "/fonts/Pacifico-Regular.ttf",
            "Ibarra Real Nova": "/fonts/IbarraRealNova-VariableFont_wght.ttf",
            "Nunito": "/fonts/Nunito-VariableFont_wght.ttf",
            "Roboto": "/fonts/Roboto-VariableFont_wght.ttf",
        }       

        # Load our custom fonts
        for saved_font in self.settings.get('text_options', {}).get('fonts', []):
            font_name = saved_font.get('font_name')
            file_name = saved_font.get('file_name')
            if font_name and file_name:
                page.fonts[font_name] = f"/fonts/{file_name}"

        page.update()   # Apply page configs


      # Called on app startup in main
    async def load_previous_story(self, page: ft.Page):
        ''' Loads our saved stories from the json files in story folders within the stories directory. If none exist, do nothing '''
                
        # Create the stories directory if it doesnt exist already
        os.makedirs(STORIES_DIRECTORY_PATH, exist_ok=True)
            
        # Iterate through all items in the stories directory
        for story_folder in os.listdir(STORIES_DIRECTORY_PATH):

            story_directory = os.path.join(STORIES_DIRECTORY_PATH, story_folder)
                
            # Look for JSON files within this story folder (ignore subdirectories)
            try:
                
                # Check every item (folder and file) in this story folder
                for item in sorted(os.listdir(story_directory), key=lambda n: n != "metadata.json"):

                    # Check for the story json data file. If it is, we'll load our story around this file data
                    if item.endswith(".json"):

                        # Set the file path to this json file so we can open it
                        file_path = os.path.join(story_directory, item)

                        # Read the JSON file
                        with open(file_path, "r", encoding='utf-8') as f:
                            # Set our data to be passed into our objects
                            story_data = json.load(f)

                        # Our story title is the same as the folder
                        story_title = story_data.get("title", file_path.replace(".json", ""))
                        story_id = story_data.get("id", file_path.replace(".json", ""))
                            
                        self.stories[story_id] = Story(story_title, story_data)

                        break
                    # Else, continue through the next story folder
                    else:
                        continue
                        
            except Exception as e:
                print(f"Error loading story {story_title}: {e}. May not be a directory")
            

        # Initialize and load all our stories data and UI elements
        for story in self.stories.values():
            # Sets our active story to the page route. The route change function will load the stories data and UI
            if story.route == self.settings.get('page', {}).get('route', None):
                #self.settings.story = story  # Gives our settings widget the story reference it needs
                await page.push_route(story.route)
                self.ignore_settings_change = False
                return
                
            
        # Give us home view if no stories were active
        await page.push_route("/")

        self.ignore_settings_change = False
    
    
    # Called when app creates a new story. Accepts our title, page reference, a template, and a type
    def create_new_story(self, title: str, page: ft.Page, template: str = "default") -> Story:
        ''' Creates the new story object and has it run its 'startup' method. Changes route so our view displays the new story '''
        from utils.check_unique import check_story_unique
        if not title or not check_story_unique(title, None):
            page.show_dialog(shad.Toast(
                "Story title cannot be empty" if not title else f"A story named '{title}' already exists",
                variant=shad.ToastVariant.DESTRUCTIVE,
            ))
            return None

        story = Story(title, template=template)
        page.run_task(story.save_file)  # Save it to data
        
        # Create a new story object and add it to our stories dict
        self.stories[story.data.get('id')] = story

        # Opens this new story as the active one on screen
        asyncio.create_task(page.push_route(story.route))
        self.settings.update_data(**{'page': {'route': story.route}})
        self.settings.story = story
        return story
    
# Sets our global app object that main uses and some functions call
app: App = App()

