'''
Our model for our self. Contains settings and stories, as well as methods to load them from files on startup (called in main)
'''

from models.views.story import Story
import flet as ft
import os
import json
import shutil
import asyncio
from contexts.constants import SETTINGS_FILE_PATH, STORIES_DIRECTORY_PATH
from utils import google_drive
from styles.tooltip import Tooltip
import flet_shadcn_ui as shad
from contexts.constants import APP_DATA_PATH
from dataclasses import dataclass, field
from utils.context_loader import load_settings
from utils.stories_loader import load_stories
from models.views.home import HomeView
from models.views.loading import LoadingView
from models.views.pulling_from_cloud import PullingFromCloudView
from models.views.pushing_to_cloud import PushingToCloudView
from models.views.saving_to_cloud import SavingToCloudView
from utils.configure_page import configure_page
from models.views.story import StoryView
from models.views.welcome import WelcomeView
from utils.safe_string_checker import return_safe_name
from contexts.contexts import AppContext, SettingsContext, StoryContext
from contexts.settings import Settings



@ft.observable
@dataclass
class App:

    stories: dict[str, Story] = field(default_factory=dict)
    current_story: Story = field(default=None)  # Current story view we're using
    ignore_settings_change: bool = field(default=True)


    def is_cloud_authed(self) -> bool:
        ''' Returns True if the app is authenticated with the cloud (Google Drive) '''
        return google_drive.is_authenticated()

    def get_story(self, story_id: str) -> Story:
        ''' Returns the story with the given ID if it exists '''
        return self.stories.get(story_id)

    def get_active_story(self) -> Story:
        ''' Returns the currently active story if there is one'''
        return
        page = ft.context.page
        if page.views and isinstance(page.views[0], Story):
            story = page.views[0]
            return story
        return None

    async def save_current_story(self, e=None):
        ''' Saves our story on page '''
        return
        story = self.get_active_story()
        if story:
            for widget in story.widgets.values():
                await widget.save_file()
            await story.save_file() # Save the story's file

    def update_settings_data(self, **kwargs):
        return
        # Allow updating of nested dicts without overriding the entire dict
        def _merge_data(target: dict, updates: dict):
            for key, value in updates.items():
                current_value = target.get(key)
                if isinstance(current_value, dict) and isinstance(value, dict):
                    _merge_data(current_value, value)
                else:
                    target[key] = value

        _merge_data(self.settings, kwargs)  # Merge the new data into the existing data

    

    def delete_story(self, story_id: str) -> str:
        ''' Deletes the story with this id locally (registry entry and its folder). Returns its title '''
        # Grab the story object and its directory path before deleting it
        story = self.stories.pop(story_id)
        title = story.title
        story_dir_path = story.get_directory_path()

        shutil.rmtree(os.path.normcase(os.path.normpath(story_dir_path)))
        return title

    async def rename_story(self, story_id: str, new_title: str) -> bool:
        ''' Renames the story with the given ID to the new title. Returns True on success, False otherwise '''
        story = self.stories.get(story_id)
        if not story:
            return False
        new_title = (new_title or "").strip()
        old_title = story.title

        # Catch error where new title is empty
        if not new_title:
            ft.context.page.show_dialog(shad.Toast("Story title cannot be empty", variant=shad.ToastVariant.DESTRUCTIVE))
            return False

        # Catch existing story with that title
        if not self.check_story_unique(new_title, story_id):
            ft.context.page.show_dialog(shad.Toast(f"A story named '{new_title}' already exists", variant=shad.ToastVariant.DESTRUCTIVE))
            return False

        # Set old and dir
        old_dir = story.get_directory_path()
        new_dir = story.get_directory_path(new_title)

        # Rename the directory folder containing this story
        if os.path.normpath(old_dir) != os.path.normpath(new_dir):
            try:
                # Also renames any subfolders, which will update our widgets
                story.title = new_title
                await story.rename_folder(old_dir, new_dir)
                
            except OSError as ex:
                ft.context.page.show_dialog(shad.Toast(f"Could not rename story folder: {ex}", variant=shad.ToastVariant.DESTRUCTIVE))
                story.title = old_title  # Revert the title on failure
                return False

        # Update our page title to the new story title
        ft.context.page.title = f"StoryBoard (alpha) - {new_title}"
        return True

    def check_story_unique(self, title: str, id: str) -> bool:
        ''' True if no other story (loaded or already on disk) would use the same safe directory name '''
        
        def _key(text: str) -> str:
            ''' Folder and file names are case-insensitive on Windows/macOS, so compare the safe name lowercased '''
            return return_safe_name(text or "").lower()

        new_key = _key(title)
        if not new_key:
            return False

        for story in self.stories.values():
            if story.id != id and _key(story.title) == new_key:
                return False

        return True

        # A leftover folder from an unloaded story would be overwritten by the new one
        own = self.stories.get(id)
        own_dir = os.path.normcase(os.path.normpath(own.get_directory_path())) if own else None
        target = os.path.normcase(os.path.normpath(os.path.join(STORIES_DIRECTORY_PATH, return_safe_name(title))))
        return not os.path.exists(target) or target == own_dir

    @ft.component
    def CloudButton(self):
        async def handle_connect_cloud(e=None):
            ''' Opens the browser so the user can connect their Google account '''

            # Disable during tutorial
            if ft.context.page.route == "/tutorial":    
                return ft.context.page.show_dialog(shad.Toast("Action not possible during tutorial", variant=shad.ToastVariant.DESTRUCTIVE))

            # Already authenticated, no need to connect again (should be impossible)
            if is_authed:  
                return

            # Attempt to connect to Google Drive
            try:
                set_is_authing(True)    # Update loading state
                ft.context.page.show_dialog(shad.Toast("Opening browser to connect your Google account..."))
                await asyncio.to_thread(google_drive.authenticate)   
                
                ft.context.page.show_dialog(shad.Toast("Google account connected."))
                set_is_authed(True)
            except Exception as ex:
                ft.context.page.show_dialog(shad.Toast(google_drive.describe_error(ex), variant=shad.ToastVariant.DESTRUCTIVE)) # Show error if authentication fails

            finally:
                set_is_authing(False)
            

        def handle_push_story(e=None):
            ''' Handles the push story action to Google Drive '''
            return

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
            return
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
                    pass
                    #story = await google_drive.pull_story_cloud(app, story_id)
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

        is_authed, set_is_authed = ft.use_state(self.is_cloud_authed())
        is_authing, set_is_authing = ft.use_state(False)

        # Cloud controls
        cloud_loading = ft.ProgressBar(width=24, bar_height=2, visible=is_authing)  # Progress bar to indicate cloud operations (e.g., push/pull)

        # Cloud menu button for Google Drive actions on the menu bar
        cloud_button: ft.PopupMenuButton = ft.PopupMenuButton( 
            icon=ft.Icons.CLOUD_DONE_OUTLINED if is_authed == True else ft.Icons.CLOUD_OUTLINED,
            icon_color=ft.Colors.PRIMARY,
            tooltip=Tooltip("Google Drive options"),
            style=ft.ButtonStyle(mouse_cursor=ft.MouseCursor.CLICK, shape=ft.RoundedRectangleBorder(radius=6)),
            menu_padding=0,
            popup_animation_style=ft.AnimationStyle(
                ft.Duration(milliseconds=200),
                ft.Duration(milliseconds=200),
                ft.AnimationCurve.DECELERATE, 
                ft.AnimationCurve.DECELERATE
            ),
            items=[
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
            ] if is_authed else [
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
        )    

        # The control that holds the cloud buttons functionality and the loading bar underneath
        return ft.Column([
            cloud_button,
            #cloud_loading,
        ], spacing=0, horizontal_alignment=ft.CrossAxisAlignment.CENTER)

    

    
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
    def create_story(self, title: str, template: str = "default") -> Story:
        ''' Creates the new story object and has it run its 'startup' method. Changes route so our view displays the new story '''

        ft.context.page.run_task(self.save_current_story)

        story = Story(title, template=template)
        ft.context.page.run_task(story.save_file)  # Save it to data
        
        # Create a new story object and add it to our stories dict
        self.stories[story.id] = story
        ft.context.page.navigate(story.route)

        return story

# View for errors, should be impossible
@ft.component
def ErrorView() -> ft.View:
    return ft.View(
        [ft.Text("An error has occurred within the router")]
    )

# Handles a view for a story, and loads that story and returns its view
# Only called when route starts with 'stories/'
@ft.component
def StoryRoute() -> ft.View:

    # Grab current route and extract the story ID from it
    current_route = ft.context.page.route
    app = ft.use_context(AppContext)
    story_id = current_route.split("/")[-1]  
    story, _ = ft.use_state(app.get_story(story_id))
    story = ft.use_memo(lambda: app.stories.get(story_id), dependencies=[story_id])

    # See where the story exists in the apps dictionary, and return its view
    if story_id in app.stories:
        # Returns our story view with needed contexts
        return StoryContext(
            story,
            lambda: StoryView(story)
        )
    
    # Return errors
    return HomeView()

# Build the router that will handle which view to display based on the current route
@ft.component
def build_router():

    #print("Route is ", ft.context.page.route)

    return ft.Router(
        [
            ft.Route(index=True, component=HomeView),
            #ft.Route("welcome", component=WelcomeView),
            ft.Route("loading", component=LoadingView),
            #ft.Route("settings", component=SettingsView),
            ft.Route("pulling_from_cloud", component=PullingFromCloudView),
            ft.Route("pushing_to_cloud", component=PushingToCloudView),
            ft.Route("saving_to_cloud", component=SavingToCloudView),
            #ft.Route(path="tutorial", component=lambda: TutorialView()),
            ft.Route("stories/:story_id", component=StoryRoute)
        ],
        not_found=ErrorView(),
        manage_views=True
    )

@ft.component
def AppView() -> list[ft.Control]:

    # Give us an app and settings state objects that we will attach to our context.
    app, _ = ft.use_state(App())
    settings, _ = ft.use_state(Settings(**load_settings()))
    
    page = ft.context.page  # Grab the page so we can configure it easier

    # Load our stories into the app dict, and configure the page
    def _initialize():
        load_stories(app)  # Load all stories based on the current settings
        configure_page(app, settings, page)  # Will load last route based on settings
        

    ft.use_effect(_initialize, dependencies=[])

    # Set the context available fore each component
    return AppContext(
        app,
        lambda: SettingsContext(
            settings, 
            build_router
        )
    )
    

