''' 
Class for the Google Doc widget, which for now only stores a link to the document, which opens that document in a browser 
It has no component or view, since it just appears in the browser
'''

import flet as ft
import asyncio

from models.views.story import Story
from models.widget import Widget
from utils import google_drive

import flet_shadcn_ui as shad
from utils.sanitize import sanitize
from dataclasses import dataclass

@ft.observable
@dataclass
class GoogleDoc(Widget):

    tag: str = "google_doc"
    drive_file_id: str = ""
    link: str = ""
    web_link: str = ""

    # Overwrite rename so we can only do it when authed
    async def submit_rename(self, e: ft.Event[ft.TextField]):
        return

        # Make sure we're authenticated
        if not app.is_cloud_authed():
            ft.context.page.show_dialog(shad.Toast(f"Connect to Google Drive to rename {self.data.get('title', '')}", variant=shad.ToastVariant.DESTRUCTIVE))
            return

        # Make sure the new title is unique in this folder before touching the cloud copy
        if not self.is_name_free(sanitize(e.control.value), self.data.get('directory_path')):
            return

        # Run the cloud rename first. If we have errors, cancel the rename
        ft.context.page.show_dialog(shad.Toast(f"Renaming {self.data.get('title', '')} in Google Drive..."))
        title = e.control.value.strip()
        safe_title = sanitize(e.control.value)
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
