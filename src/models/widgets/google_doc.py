''' 
Class for the Google Doc widget, which for now only stores a link to the document, which opens that document in a browser 
It has no component or view, since it just appears in the browser
'''

import flet as ft
import asyncio
import webbrowser
from models.widget import Widget
from dataclasses import dataclass
from utils.sanitize import sanitize
from utils import google_drive
from google.auth.exceptions import RefreshError, TransportError
from googleapiclient.errors import HttpError
import httplib2

@ft.observable
@dataclass
class GoogleDoc(Widget):

    tag: str = "google_doc"
    icon: str = "google_doc"

    # Drive data
    drive_file_id: str = ""
    link: str = ""
    web_link: str = ""

    async def run_cloud_action(
        self,
        action: str,
        title: str = "",
        new_directory: str = "",
        story=None,
    ) -> tuple[bool, str]:
        '''Run a Google Drive action for this observable widget model.'''
        data = getattr(self, "data", None)

        def get_value(name: str, default=""):
            if data is not None and name in data:
                return data[name]
            return getattr(self, name, default)

        def set_value(name: str, value) -> None:
            if data is not None:
                data[name] = value
            if hasattr(self, name):
                setattr(self, name, value)

        async def save() -> None:
            save_file = getattr(self, "save_file", None)
            if save_file is not None:
                await save_file()

        story = story or getattr(self, "story", None)
        app = getattr(story, "app", None)
        if action != "show" and app is not None and not app.is_cloud_authed():
            return (False, "Not connected to Google Drive.")

        story_dir = (
            story.get_directory_path()
            if story is not None and hasattr(story, "get_directory_path")
            else getattr(story, "data", {}).get("directory_path", "")
        )

        try:
            match action:
                case "create":
                    if not story_dir:
                        raise ValueError("The story has no directory path.")
                    safe_title = sanitize(get_value("title", "Untitled"))
                    document = await asyncio.to_thread(
                        google_drive.create_doc,
                        story_dir,
                        safe_title,
                        get_value("directory_path"),
                    )
                    link = document.get("webViewLink") or (
                        f"https://drive.google.com/file/d/{document['id']}/view"
                    )
                    set_value("title", safe_title)
                    set_value("drive_file_id", document["id"])
                    set_value("link", link)
                    set_value("web_link", link)
                    await save()
                case "rename":
                    await asyncio.to_thread(
                        google_drive.rename_doc,
                        get_value("drive_file_id"),
                        title,
                    )
                case "delete":
                    await asyncio.to_thread(
                        google_drive.delete_doc,
                        get_value("drive_file_id"),
                    )
                case "show":
                    return (webbrowser.open(get_value("web_link") or get_value("link")), "")
                case "move":
                    if not story_dir:
                        raise ValueError("The story has no directory path.")
                    await asyncio.to_thread(
                        google_drive.move_doc,
                        story_dir,
                        get_value("drive_file_id"),
                        new_directory,
                    )
                case _:
                    return (False, "Invalid action")
        except (
            OSError,
            ValueError,
            google_drive.SecureStorageError,
            RefreshError,
            TransportError,
            HttpError,
            httplib2.HttpLib2Error,
        ) as error:
            return (False, google_drive.describe_error(error))
        return (True, "")