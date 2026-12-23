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
from utils.context_loader import load_settings, load_stories
from models.views.home import HomeView
from models.views.loading import LoadingView
from utils.configure_page import configure_page
from models.views.story import StoryView
from models.views.welcome import WelcomeView
from models.views.tutorial import TutorialView
from utils.sanitize import sanitize
from contexts.contexts import AppContext, SettingsContext, StoryContext
from contexts.settings import Settings
from utils.check_unique import check_story_unique




@ft.observable
@dataclass
class App:

    stories: dict[str, Story] = field(default_factory=dict)
    current_story: Story = field(default=None)  # Current story view we're using
    ignore_settings_change: bool = field(default=True)

    # State tracking for certain references inside functions that dont have access to context
    cloud_authed: bool = field(default=False)
    cloud_syncing: bool = field(default=False)
    is_mobile: bool = field(default=False)
    is_mac: bool = field(default=False)
    is_windows: bool = field(default=False)
    is_linux: bool = field(default=False)


    def is_cloud_authed(self) -> bool:
        ''' Returns True if the app is authenticated with the cloud (Google Drive) '''
        self.cloud_authed = google_drive.is_authenticated() # Set the state variable based on authentication status
        return self.cloud_authed

    def get_story(self, story_id: str) -> Story:
        ''' Returns the story with the given ID if it exists '''
        return self.stories.get(story_id)

    def get_active_story(self) -> Story | None:
        ''' Returns the currently active story if there is one'''
        
        page = ft.context.page
        route = page.route.lstrip("/")
        if not route.startswith("stories/"):
            return None
        for story in self.stories.values():
            if story.route.lstrip("/") == route:
                return story
        return None

    async def save_current_story(self, e=None):
        ''' Saves our story on page '''
        story = self.get_active_story()
        if story:
            print(f"Saving story: {story.title}")
            await story.save_widgets()
            await story.save_file() # Save the story's file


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
        if not check_story_unique(self, new_title, story_id):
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
                ft.context.page.show_dialog(shad.Toast(f"Story with new title already exists!", variant=shad.ToastVariant.DESTRUCTIVE))
                story.title = old_title  # Revert the title on failure
                return False

        # Update our page title to the new story title
        ft.context.page.title = f"StoryBoard (alpha) - {new_title}"
        return True
    
    
    # Called when app creates a new story. Accepts our title, page reference, a template, and a type
    def create_story(self, title: str, template: str="default", change_route: bool=True) -> Story:
        ''' Creates the new story object and has it run its 'startup' method. Changes route so our view displays the new story '''

        ft.context.page.run_task(self.save_current_story)

        story = Story(
            title=title,
            app=self,
            template=template,
            initialize_template=True,
        )
        ft.context.page.run_task(story.save_file)  # Save it to data
        
        # Create a new story object and add it to our stories dict
        self.stories[story.id] = story
        if change_route:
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
    story_id = current_route.split("/")[-1]  if current_route.startswith("stories/") else ""

    # Grab our app and create the story
    app: App = ft.use_context(AppContext)
    story = app.stories.get(story_id)

    # See where the story exists in the apps dictionary, and return its view
    if story_id in app.stories:
        # Returns our story view with needed contexts
        return StoryContext(
            story,
            lambda: StoryView(story)
        )
    
    # Return errors
    ft.context.page.navigate("/")
    return HomeView()

# Build the router that will handle which view to display based on the current route
@ft.component
def build_router():

    return ft.Router(
        [
            ft.Route(index=True, component=HomeView),
            ft.Route("welcome", component=WelcomeView),
            ft.Route("loading", component=LoadingView),
            ft.Route("tutorial", component=TutorialView),     # Will create its own story to run the tutorial with
            ft.Route("stories/:story_id", component=StoryRoute)
        ],
        not_found=ErrorView(),
        manage_views=True
    )

@ft.component
def AppView() -> list[ft.Control]:

    # Give us an app and settings state objects that we will attach to our context.
    app, _ = ft.use_state(App)
    settings, _ = ft.use_state(Settings(**load_settings()))
    
    # Load our stories into the app dict, and configure the page
    def _initialize():
        load_stories(app)  # Load all stories based on the current settings
        configure_page(app, settings, ft.context.page)  # Will load last route based on settings
        app.is_cloud_authed()   # Check if we're authed or not
        app.is_mobile = ft.context.page.platform.is_mobile()
        app.is_windows = ft.context.page.platform.is_desktop() and not ft.context.page.platform.is_apple()
        app.is_linux = ft.context.page.platform.is_desktop() and not ft.context.page.platform.is_apple()
        app.is_mac = ft.context.page.platform.is_apple() and ft.context.page.platform.is_desktop()
        app.ignore_settings_change = False  # Now we can ignore settings changes
        
    # Load our stories and configure the page on initialization
    ft.use_effect(_initialize, dependencies=[])

    # Set the context available fore each component
    return AppContext(
        app,
        lambda: SettingsContext(
            settings, 
            build_router
        )
    )
    

