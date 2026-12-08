''' Class for the Google Doc widget, which for now only stores a link to the document, which opens that document in a browser '''

import flet as ft
import asyncio
import httplib2
from google.auth.exceptions import RefreshError, TransportError
from googleapiclient.errors import HttpError
from models.views.story import Story
from models.widget import Widget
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
                #'color': app.settings.get('widget_defaults', {}).get('google_doc', {}).get('color', 'primary'),
                'visible': False,
            })

    # Overwrite rename so we can only do it when authed
    async def submit_rename(self, e: ft.Event[ft.TextField]):
        return

        # Make sure we're authenticated
        if not app.is_cloud_authed():
            ft.context.page.show_dialog(shad.Toast(f"Connect to Google Drive to rename {self.data.get('title', '')}", variant=shad.ToastVariant.DESTRUCTIVE))
            return

        # Make sure the new title is unique in this folder before touching the cloud copy
        if not self.is_name_free(return_safe_name(e.control.value), self.data.get('directory_path')):
            return

        # Run the cloud rename first. If we have errors, cancel the rename
        ft.context.page.show_dialog(shad.Toast(f"Renaming {self.data.get('title', '')} in Google Drive..."))
        title = e.control.value.strip()
        safe_title = return_safe_name(e.control.value)
        result, error = await self.run_cloud_action('rename', title=safe_title)
        if not result:
            ft.context.page.show_dialog(shad.Toast(f"Error renaming {self.data.get('title', '')} in the cloud: {error}"))
            return

        # If we passed the uniqueness check, proceed with the rename
        await super().submit_rename(e)

    # Overwrite delete so we can only do it when authed
    async def delete_clicked(self, e=None):
        return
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
        

    # Called when moving widget files
    async def move_file(self, new_directory: str) -> bool:
        ''' Deletes our old file and updates our directory, then saves the new file there '''

        # If didn't move, don't run logic
        if new_directory == self.data.get('directory_path', ''):
            return False

        # The destination may already hold a doc with our name, so check before touching the cloud
        if not self.is_name_free(self.data.get('title', ''), new_directory):
            return False

        return
        if not app.is_cloud_authed():
            ft.context.page.show_dialog(shad.Toast(f"Connect to Google Drive to move {self.data.get('title', '')}", variant=shad.ToastVariant.DESTRUCTIVE))
            return False

        result, error = await self.run_cloud_action('move', new_directory=new_directory)
        if not result:
            ft.context.page.show_dialog(shad.Toast(f"Error moving {self.data.get('title', '')} in the cloud: {error}", variant=shad.ToastVariant.DESTRUCTIVE))
            return False

        return await super().move_file(new_directory)

    # Overwrite show_widget to open the link in the browser
    async def show_widget(self, e=None):

        ft.context.page.show_dialog(shad.Toast(f"Opening {self.data.get('title', '')} in your browser..."))

        # Open our google doc in the browser. If there is an error, show that
        result, error = await self.run_cloud_action('show')
        if not result: 
            ft.context.page.show_dialog(shad.Toast(f"Error opening {self.data.get('title', '')} in the cloud: {error}"))

    async def run_cloud_action(self, action: str, title: str="Invalid Name", new_directory: str="") -> (bool | str):
        ''' Runs a cloud action for this Google Doc widget, returning a bool of the cloud actions success '''

        match action:
            case 'create':
                # Docs share the widget's safe name, so the Drive name matches "<title>" next to "Google doc <title>.json"
                safe_title = return_safe_name(self.data.get('title'))
                try:
                    document = await asyncio.to_thread(
                        google_drive.create_doc,
                        self.story.data.get('directory_path'),
                        safe_title,
                        self.data.get('directory_path'),
                    )
                except (OSError, ValueError, google_drive.SecureStorageError,
                        RefreshError, TransportError, HttpError, httplib2.HttpLib2Error) as error:
                    return (False, google_drive.describe_error(error))
                link = document.get('webViewLink') or f"https://drive.google.com/file/d/{document['id']}/view"
                self.data.update({'title': safe_title, 'drive_file_id': document['id'], 'link': link, 'web_link': link})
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
                
                return (webbrowser.open(self.data.get('web_link')), "")
            case 'move':
                try:
                    await asyncio.to_thread(
                        google_drive.move_doc,
                        self.story.data.get('directory_path'),
                        self.data.get('drive_file_id'),
                        new_directory,
                    )
                except (OSError, ValueError, google_drive.SecureStorageError,
                        RefreshError, TransportError, HttpError, httplib2.HttpLib2Error) as error:
                    return (False, google_drive.describe_error(error))
                return (True, "")
            case _:
                return (False, "Invalid action")

    # Called after any changes happen to the data that need to be reflected in the UI, usually just ones that require a rebuild
    def build(self):
        ''' Reloads/Rebuilds our widget based on current data '''

        super().build()