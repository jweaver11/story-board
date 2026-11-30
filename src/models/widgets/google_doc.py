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
                'tag': "note", 
                'color': app.settings.data.get('widget_defaults', {}).get('note', {}).get('color'),
                'visible': False,

                'link': "https://drive.google.com",     # The link we will open when the user tries to open this widget
            })

    def is_opening_dialog(self):
        return shad.Toast(f"Opening {self.data.get('title', '')} in your browser...")


    async def show_widget(self, e=None):
        ''' Displays the widget, for now just opens the link '''
        ft.context.page.show_dialog(self.is_opening_dialog())
        webbrowser.open(self.data.get('link'))

    # Called after any changes happen to the data that need to be reflected in the UI, usually just ones that require a rebuild
    def build(self):
        ''' Reloads/Rebuilds our widget based on current data '''

        super().build()

        
        #self.content = ft.Column([card_row], expand=True, alignment=ft.MainAxisAlignment.START, scroll=ft.ScrollMode.AUTO)

# TODO: Lots of checks for have internet connection and is cloud authed
# - delete, rename, etc.