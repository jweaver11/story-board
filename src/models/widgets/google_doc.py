''' Class for the Google Doc widget, which for now only stores a link to the document, which opens that document in a browser '''

import flet as ft
import asyncio
import httplib2
from google.auth.exceptions import RefreshError, TransportError
from googleapiclient.errors import HttpError
from models.views.story import Story
from models.widget import Widget
from models.app import app
from utils import google_drive
import webbrowser
import flet_shadcn_ui as shad
from utils.safe_string_checker import return_safe_name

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
                'color': app.settings.data.get('widget_defaults', {}).get('google_doc', {}).get('color', 'primary'),
                'visible': False,
            })

    # Overwrite rename so we can only do it when authed
    async def submit_rename(self, e: ft.Event[ft.TextField]):

        # Make sure we're authenticated
        if not app.is_cloud_authed():
            ft.context.page.show_dialog(shad.Toast(f"Connect to Google Drive to rename {self.data.get('title', '')}", variant=shad.ToastVariant.DESTRUCTIVE))
            return

        # Since we have normal (non-id containing names), make sure we are unique
        for widget in self.story.widgets.values():
            if widget.data.get('title', '') == e.control.value and widget.title.get('tag', '') == "google_doc" and widget.data.get('id', '') != self.data.get('id', ''):
                ft.context.page.show_dialog(shad.Toast(f"A Google Doc with the title {e.control.value} already exists"))
                return

        # Run the cloud rename first. If we have errors, cancel the rename
        ft.context.page.show_dialog(shad.Toast(f"Renaming {self.data.get('title', '')} in Google Drive..."))
        title = return_safe_name(e.control.value)
        result, error = await self.run_cloud_action('rename', title=title)
        if not result:
            ft.context.page.show_dialog(shad.Toast(f"Error renaming {self.data.get('title', '')} in the cloud: {error}"))
            return

        # If we passed the uniqueness check, proceed with the rename
        await super().submit_rename(e)

    # Overwrite delete so we can only do it when authed
    async def delete_clicked(self, e=None):
        if not app.is_cloud_authed():
            ft.context.page.show_dialog(shad.Toast(f"Connect to Google Drive to delete {self.data.get('title', '')}", variant=shad.ToastVariant.DESTRUCTIVE))
            return

        async def _delete_confirmed(_=None):
            ''' Deletes the widget after confirmation '''
            ft.context.page.pop_dialog()
            ft.context.page.show_dialog(shad.Toast(f"Deleting {self.data.get('title', '')} from Google Drive..."))

            # Delete from cloud first
            result, error = await self.run_cloud_action('delete')
            if not result:
                ft.context.page.show_dialog(shad.Toast(f"Error deleting {self.data.get('title', '')} in the cloud: {error}"))
                return
            
            if await self.delete_file():
                self.story.widgets.pop(self.data.get('id', ''), None)   # Remove ourselves from the story's widgets
                
            self.story.tree_view_rail.reload_rail()    # Reload the rail to reflect the deletion
            ft.context.page.show_dialog(shad.Toast(f"Deleted {self.data.get('title', '')} from Google Drive"))


        # Append an overlay to confirm the deletion
        dlg = shad.Dialog(
            title=f"Are you sure you want to delete {self.data.get('title', '')} forever? This cannot be undone!",
            actions=[
                shad.Button("Cancel", on_click=lambda: ft.context.page.pop_dialog(), color=ft.Colors.ERROR, variant=shad.ButtonVariant.OUTLINE, size=shad.ButtonSize.SM),
                shad.Button(f"Delete '{self.data.get('title', '')}'", on_click=_delete_confirmed, variant=shad.ButtonVariant.DESTRUCTIVE, size=shad.ButtonSize.SM),
            ]
        )

        ft.context.page.show_dialog(dlg)
        

        

    # Overwrite show_widget to open the link in the browser
    async def show_widget(self, e=None):

        ft.context.page.show_dialog(shad.Toast(f"Opening {self.data.get('title', '')} in your browser..."))

        # Open our google doc in the browser. If there is an error, show that
        result, error = await self.run_cloud_action('show')
        if not result: 
            ft.context.page.show_dialog(shad.Toast(f"Error opening {self.data.get('title', '')} in the cloud: {error}"))

    async def run_cloud_action(self, action: str, title: str="Invalid Name") -> (bool | str):
        ''' Runs a cloud action for this Google Doc widget, returning a bool of the cloud actions success '''

        match action:
            case 'create':
                try:
                    document = await asyncio.to_thread(
                        google_drive.create_doc,
                        self.story.data.get('directory_path'),
                        self.data.get('title'),
                    )
                except (OSError, ValueError, google_drive.SecureStorageError,
                        RefreshError, TransportError, HttpError, httplib2.HttpLib2Error) as error:
                    return (False, google_drive.describe_error(error))
                link = document.get('webViewLink') or f"https://drive.google.com/file/d/{document['id']}/view"
                self.data.update({'drive_file_id': document['id'], 'link': link, 'web_link': link})
                return (True, "")
            case 'rename':
                try:
                    await asyncio.to_thread(
                        google_drive.rename_doc,
                        self.data.get('drive_file_id'),
                        title,
                    )
                except (OSError, ValueError, google_drive.SecureStorageError,
                        RefreshError, TransportError, HttpError, httplib2.HttpLib2Error) as error:
                    return (False, google_drive.describe_error(error))
                return (True, "")
            case 'delete':
                try:
                    await asyncio.to_thread(
                        google_drive.delete_doc,
                        self.data.get('drive_file_id'),
                    )
                except (OSError, ValueError, google_drive.SecureStorageError,
                        RefreshError, TransportError, HttpError, httplib2.HttpLib2Error) as error:
                    return (False, google_drive.describe_error(error))
                return (True, "")
            case 'show':
                # Implement show logic here
                return (webbrowser.open(self.data.get('web_link')), "")
            case _:
                return (False, "Invalid action")

    # Called after any changes happen to the data that need to be reflected in the UI, usually just ones that require a rebuild
    def build(self):
        ''' Reloads/Rebuilds our widget based on current data '''

        super().build()