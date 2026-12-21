''' 
Class for the Google Doc widget, which for now only stores a link to the document, which opens that document in a browser 
It has no component or view, since it just appears in the browser
'''

import flet as ft
from models.widget import Widget
from dataclasses import dataclass

@ft.observable
@dataclass
class GoogleDoc(Widget):

    tag: str = "google_doc"
    icon: str = "google_doc"

    # Drive data
    drive_file_id: str = ""
    link: str = ""
    web_link: str = ""
   