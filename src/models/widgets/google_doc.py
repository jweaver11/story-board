''' Class for the Google Doc widget, which for now only stores a link to the document, which opens that document in a browser '''

import flet as ft
from models.views.story import Story
from models.widget import Widget
from models.app import app
import webbrowser
import flet_shadcn_ui as shad

class GoogleDoc(Widget):

    # Constructor
    def __init__(self, title: str, directory_path: str, story: Story, data: dict={}, is_new: bool=False):
 
        # Initialize from our parent class 'Widget'. 
        super().__init__(
            title = title,                      # Title of the note
            directory_path = directory_path,    # Path to our notes json file
            story = story,                      # Reference to our story object
            data = data,
            is_new = is_new
        )

        # If we're new, give default values for our data 
        if self.is_new == True:
            self.data.update({ 
                'tag': "google_doc", 
                'color': app.settings.data.get('widget_defaults', {}).get('google_doc', {}).get('color'),
                'visible': False,

                'web_link': f"https://drive.google.com...{title}",     # The link we will open when the user tries to open this widget (id only)
            })

    # Overwrite rename so we can only do it when authed
    async def submit_rename(self, e: ft.Event[ft.TextField]):

        # Make sure we're authenticated
        if not app.is_cloud_authed():
            ft.context.page.show_dialog(shad.Toast(f"Connect to Google Drive to rename {self.data.get('title', '')}"))
            return

        # Since we have normal (non-id containing names), make sure we are unique
        for widget in self.story.widgets.values():
            if widget.data.get('title', '') == e.control.value and widget.title.get('tag', '') == "google_doc" and widget.data.get('id', '') != self.data.get('id', ''):
                ft.context.page.show_dialog(shad.Toast(f"A Google Doc with the title {e.control.value} already exists"))
                return

        # Run the cloud rename first. If we have errors, cancel the rename
        result, error = await self.run_cloud_action('rename')
        if not result:
            ft.context.page.show_dialog(shad.Toast(f"Error renaming {self.data.get('title', '')} in the cloud: {error}"))
            return

        # If we passed the uniqueness check, proceed with the rename
        await super().submit_rename(e)

    # Overwrite delete so we can only do it when authed
    async def delete_clicked(self, e=None):
        if not app.is_cloud_authed():
            ft.context.page.show_dialog(shad.Toast(f"Connect to Google Drive to delete {self.data.get('title', '')}"))
            return

        result, error = await self.run_cloud_action('delete')
        if not result:
            ft.context.page.show_dialog(shad.Toast(f"Error deleting {self.data.get('title', '')} in the cloud: {error}"))
            return

        super().delete_clicked(e)

    # Overwrite show_widget to open the link in the browser
    async def show_widget(self, e=None):

        ft.context.page.show_dialog(shad.Toast(f"Opening {self.data.get('title', '')} in your browser..."))

        # Open our google doc in the browser. If there is an error, show that
        result, error = await self.run_cloud_action('show')
        if not result: 
            ft.context.page.show_dialog(shad.Toast(f"Error opening {self.data.get('title', '')} in the cloud: {error}"))

    async def run_cloud_action(self, action: str) -> (bool | str):
        ''' Runs a cloud action for this Google Doc widget, returning a bool of the cloud actions success '''

        match action:
            case 'create':
                # Implement create logic here
                return (False, "Invalid action")
            case 'rename':
                # Implement rename logic here
                return (False, "Invalid action")
            case 'delete':
                # Implement delete logic here
                return (False, "Invalid action")
            case 'show':
                # Implement show logic here
                return (webbrowser.open("www.google.com"), "")
                #webbrowser.open(self.data.get('web_link'))
            case _:
                return (False, "Invalid action")

    # Called after any changes happen to the data that need to be reflected in the UI, usually just ones that require a rebuild
    def build(self):
        ''' Reloads/Rebuilds our widget based on current data '''

        super().build()

        
        #self.content = ft.Column([card_row], expand=True, alignment=ft.MainAxisAlignment.START, scroll=ft.ScrollMode.AUTO)

# TODO: 
# Make sure creating this widget in story successfully replicates to cloud first. Use dialogs to inform creating/success/failure
# Same with rename and delete