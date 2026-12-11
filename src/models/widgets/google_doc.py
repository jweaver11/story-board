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