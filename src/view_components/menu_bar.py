''' 
Class for our menubar, which will hold our file options, drawing controls, and setting shortcut
'''

import flet as ft
from models.app import app
from models.views.story import Story
from styles.text_fields import TextField
from flet_color_pickers import ColorPicker
import math
import flet.canvas as cv
from utils.safe_string_checker import return_safe_name
import os
import json
import asyncio
import shutil
import stat
from constants import STORIES_DIRECTORY_PATH
from styles.snack_bar import SnackBar
from utils import google_drive
import flet_shadcn_ui as shad
from styles.tooltip import Tooltip
from utils.settings import show_settings



class MenuBar(ft.Container):
    def __init__(self, story: Story = None):

        self.story = story

        super().__init__(
            #border=ft.Border.only(bottom=ft.BorderSide(width=1, color=ft.Colors.OUTLINE_VARIANT)),
            bgcolor=ft.Colors.SURFACE,
        )

    def is_isolated(self):
        return True


    def build(self):

        # Called when file -> new is clicked
        def handle_create_story(e):
            ''' Opens a dialog to create a new story. Checks story is unique or not '''
    
            if self.page.route == "/tutorial":
                return self.page.show_dialog(shad.Toast("Action not possible during tutorial", variant=shad.ToastVariant.DESTRUCTIVE))
            
    
            async def submit_new_story(e=None):
                ''' Creates a new story with the given title '''
    
                title = story_title_field.value.strip()

                if app.create_new_story(title, ft.context.page, template=template.value) is None:
                    return  # Title was invalid or already used. Keep the dialog open
                ft.context.page.pop_dialog()
    
            # Create a reference to the text field so we can access its value
            story_title_field = shad.Input(
                label="Story Title",
                autofocus=True,
                on_submit=submit_new_story,
            )
        
            # The dialog that will pop up whenever the new story button is clicked
            dlg = shad.Dialog(
    
                # Title of our dialog
                title="Create New Story", 
    
                # Main content is text box for user to input story title
                content=ft.Column([
                    story_title_field,
                    shad.Separator(),
                    #ft.Text("Templates", color=ft.Colors.ON_SURFACE, weight=ft.FontWeight.W_500),
                    template :=shad.RadioGroup(
                        [
                            shad.Radio("blank", "Blank", "An empty story with no initial content."),
                            shad.Radio("default", "Default", "A story with basic structure and widgets.")
                        ],
                        value="default",
                        label="Templates"
                    )
                ]),
    
                # Our two action buttons at the bottom of the dialog
                actions=[
                    shad.Button("Cancel", on_click=lambda: ft.context.page.pop_dialog(), color=ft.Colors.ERROR, variant=shad.ButtonVariant.OUTLINE, size=shad.ButtonSize.SM),
                    shad.Button("Create Story", on_click=submit_new_story, color=ft.Colors.PRIMARY, variant=shad.ButtonVariant.OUTLINE, size=shad.ButtonSize.SM)
                ],
            )
    
            # Open our dialog in the overlay
            ft.context.page.show_dialog(dlg)

        # Called when file -> open is clicked
        async def handle_open_story(e=None):
            ''' Opens a dialog to open an existing story '''
    
            if self.page.route == "/tutorial":
                return self.page.show_dialog(shad.Toast("Action not possible during tutorial", variant=shad.ToastVariant.DESTRUCTIVE))
    
            selected_story = None
    
            # Called when a new story text button is clicked
            def change_selected_story(e):
                ''' Changes our selected story variable '''
    
                nonlocal selected_story
                selected_story = e.control.value
                open_button.disabled = False
                open_button.style=ft.ButtonStyle(color=ft.Colors.PRIMARY, mouse_cursor="click")
                open_button.update()
                

            cloud_stories = []
            
            #cloud_column = ft.Column(tight=True, controls=[], visible=app.is_cloud_authed())
    
            # Returns a list of all story titles available to open
            def get_stories_list() -> ft.Control:
                ''' Returns a list of all story titles available to open '''
                
    
                # Set style for our options
                
                ctrls = []
                
    
                # Use something better than radio in future, but for now this works
                for story in app.stories.values():
                    ctrls.append(shad.Radio(value=f"local:{story.data.get('id')}", label=story.data.get('title')))

                ctrls.append(shad.Separator(ft.Margin.only(top=6, bottom=4), width=450))
                ctrls.append(ft.Text("Cloud Stories", color=ft.Colors.ON_SURFACE, weight=ft.FontWeight.W_500))

                ctrls.append(ft.Text("Connect to Google Drive to access your cloud stories.", visible=not app.is_cloud_authed()))
                ctrls.append(ft.ProgressRing(width=24, height=24, stroke_width=3, visible=app.is_cloud_authed()))
                
    
                return ctrls

            async def load_cloud_stories():
                ''' Fills in the cloud section once the metadata has been read, so the dialog itself opens immediately '''
                nonlocal cloud_stories
                style = ft.TextStyle(size=14, color=ft.Colors.ON_SURFACE, weight=ft.FontWeight.BOLD)
                ctrls = []
                try:
                    # Only reads each cloud story's metadata file, not the whole cloud
                    cloud_stories = await asyncio.to_thread(google_drive.list_cloud_stories)
                except Exception as ex:
                    ctrls = [ft.Text(google_drive.describe_error(ex), color=ft.Colors.ERROR, size=12)]
                    try:
                        stories_list.items.extend(ctrls)
                        stories_list.update()
                    except Exception:
                        pass
                    return

                if not cloud_stories:
                    ctrls = [ft.Text("No stories found in the cloud.", color=ft.Colors.OUTLINE, size=12)]
                else:
                    ctrls = [
                        shad.Radio(
                            value=f"cloud:{s['id']}", 
                            label=s['title'],
                        ) for s in cloud_stories
                    ]
                try:
                    stories_list.items.extend(ctrls)
                    for ctrl in stories_list.items:
                        if isinstance(ctrl, ft.ProgressRing):
                            ctrl.visible = False
                    stories_list.update()
                except Exception:
                    pass    # Dialog was closed before the cloud finished loading
    
    
            # Called when the 'open' button is clicked in the bottom right of the dialog
            async def open_selected_story(e=None):
                ''' Changes the route to the selected story '''

                if selected_story is None:
                    ft.context.page.pop_dialog()
                    return

                source, _, story_id = selected_story.partition(":")
                ft.context.page.pop_dialog()

                if source == "cloud":
                    page = ft.context.page
                    previous_route = page.route
                    await page.push_route("/pulling_from_cloud")
                    try:
                        story = await google_drive.pull_story_cloud(app, story_id)
                    except Exception as ex:
                        await page.push_route(previous_route)
                        page.show_dialog(shad.Toast(google_drive.describe_error(ex), variant=shad.ToastVariant.DESTRUCTIVE))
                        return
                else:
                    story = app.stories[story_id]
                #app.settings.story = story  # Gives our settings widget the story reference it needs
                await ft.context.page.push_route(story.route)
                ft.context.page.update()

    
            open_button = shad.Button("Open", on_click=open_selected_story, disabled=True, color=ft.Colors.PRIMARY, variant=shad.ButtonVariant.OUTLINE, size=shad.ButtonSize.SM)

            stories_list = shad.RadioGroup(
                label="Stories on this device",
                items=get_stories_list(),
                on_change=change_selected_story
            )
    
            # Our alert dialog that pops up when file -> open is clicked
            dlg = shad.Dialog(
                title="Select Story to open",
                description="Opening a story from the cloud will overwrite the local version if it exists.",
                content=stories_list,
                actions=[
                    shad.Button("Cancel", on_click=lambda e: ft.context.page.pop_dialog(), color=ft.Colors.ERROR, variant=shad.ButtonVariant.OUTLINE, size=shad.ButtonSize.SM),
                    open_button,
                ]
            )
    
            # Opens our dialog
            ft.context.page.show_dialog(dlg)

            if app.is_cloud_authed() == True:
                await load_cloud_stories()

        def handle_rename_story(e: ft.Event=None):

            if self.page.route == "/tutorial":
                return self.page.show_dialog(shad.Toast("Action not possible during tutorial", variant=shad.ToastVariant.DESTRUCTIVE))

            async def rename_story(e=None):
                story = self.story
                old_name = os.path.basename(os.path.normpath(story.data.get('directory_path')))

                if not await story.rename(title_tf.value):
                    return

                # Keep the cloud copy in step: rename its folder if authed. Otherwise the old cloud folder is left alone and the next push uploads this as a new story
                if app.is_cloud_authed() == True:
                    try:
                        new_name = os.path.basename(os.path.normpath(story.data.get('directory_path')))
                        await asyncio.to_thread(google_drive.rename_story_folder, old_name, new_name)
                        await asyncio.to_thread(google_drive.push_story_if_in_cloud, story.data.get('directory_path'))
                    except Exception as ex:
                        print("Renamed locally, but failed to update cloud copy: ", ex)

            title_tf = ft.TextField(
                value=self.story.data.get('title', ''),
                autofocus=True, capitalization=ft.TextCapitalization.WORDS,
                on_submit=rename_story,
            )
            title_tf = shad.Input(
                value=self.story.data.get('title', ''),
                autofocus=True, #capitalization=ft.TextCapitalization.WORDS,
                on_submit=rename_story,
            )

            rename_controls = [title_tf]
            if app.is_cloud_authed() == True:
                rename_controls.append(ft.Text(
                    "If this story is saved in your Google Drive, the cloud copy will be renamed too.",
                    italic=True, size=12, color=ft.Colors.OUTLINE,
                ))

            dlg = shad.Dialog(
                
                # Title of our dialog
                title=f"Rename {self.story.data.get('title', '')}", 
                    
                # Main content is text box for user to input story title
                content=ft.Column(tight=True, width=320, controls=rename_controls),
    
                # Our two action buttons at the bottom of the dialog
                actions=[
                    shad.Button("Cancel", on_click=lambda: ft.context.page.pop_dialog(), color=ft.Colors.ERROR, variant=shad.ButtonVariant.OUTLINE, size=shad.ButtonSize.SM),
                    shad.Button("Rename", on_click=rename_story, color=ft.Colors.PRIMARY, variant=shad.ButtonVariant.OUTLINE, size=shad.ButtonSize.SM),
                ],
            )
    
            # Open our dialog in the overlay
            ft.context.page.show_dialog(dlg)

        async def handle_settings_clicked(e=None):
            ''' Goes to the settings page '''
            if self.page.route == "/tutorial":
                return self.page.show_dialog(shad.Toast("Action not possible during tutorial", variant=shad.ToastVariant.DESTRUCTIVE))

            self.page.show_dialog(show_settings(self.page, self.story))
            return
            if ft.context.page.route != "/settings":
                await ft.context.page.push_route("/settings")
            else:
                # Get the active story title and find its route
                if self.story is not None:
                    await ft.context.page.push_route(self.story.route)
                else:
                    await ft.context.page.push_route("/")

        async def handle_delete_story(e=None):
            if self.page.route == "/tutorial":
                return self.page.show_dialog(shad.Toast("Action not possible during tutorial", variant=shad.ToastVariant.DESTRUCTIVE))

            async def confirm_delete(e=None):
                try:
                    ft.context.page.pop_dialog()

                    story_id = self.story.data.get('id')
                    delete_cloud = delete_from_cloud_switch.value and app.is_cloud_authed() == True

                    # Local delete first, so the UI doesn't wait on the network
                    title = app.delete_story(story_id)

                    await ft.context.page.push_route("/loading")
                    ft.context.page.title = "StoryBoard (alpha)"
                    ft.context.page.update()
                    await asyncio.sleep(0.2)

                    if not delete_cloud:
                        ft.context.page.show_dialog(shad.Toast(f"{title} deleted successfully.", variant=shad.ToastVariant.DESTRUCTIVE))
                        await ft.context.page.push_route("/")
                        return

                    page = ft.context.page
                    async def delete_cloud_copy():
                        try:
                            await asyncio.to_thread(google_drive.delete_story, story_id)
                            page.show_dialog(shad.Toast(f"{title} deleted successfully (also removed from Google Drive).", variant=shad.ToastVariant.DESTRUCTIVE))
                        except Exception as ex:
                            page.show_dialog(shad.Toast(f"{title} deleted locally, but the cloud copy could not be deleted: {google_drive.describe_error(ex)}", variant=shad.ToastVariant.DESTRUCTIVE))
                    page.run_task(delete_cloud_copy)

                except Exception as e:
                    print(f"Error deleting story: {e}")
                await ft.context.page.push_route("/")
                page.update()

            delete_from_cloud_switch = shad.Switch(
                label="Delete from cloud as well",
                value=app.is_cloud_authed() == True,
                visible=app.is_cloud_authed() == True,
            )

            dlg = shad.Dialog(
                title=f"Delete {self.story.data.get('title', 'Story')}?",
                description="Are you sure you want to delete this story? This action cannot be undone!",
                content=delete_from_cloud_switch,
                actions=[
                    shad.Button("Cancel", on_click=lambda: ft.context.page.pop_dialog(), color=ft.Colors.ERROR, variant=shad.ButtonVariant.OUTLINE, size=shad.ButtonSize.SM),
                    shad.Button(f"Delete '{self.story.data.get('title', 'Story')}'", on_click=confirm_delete, variant=shad.ButtonVariant.DESTRUCTIVE, size=shad.ButtonSize.SM),
                ],
            )
            ft.context.page.show_dialog(dlg)

        async def handle_export(e=None):
            if self.page.route == "/tutorial":
                return self.page.show_dialog(shad.Toast("Action not possible during tutorial", variant=shad.ToastVariant.DESTRUCTIVE))
            if self.story:
                await self.story.handle_export() 
            

        def highlight(e: ft.Event[ft.GestureDetector]):
            e.control.content.bgcolor = ft.Colors.with_opacity(0.1, ft.Colors.ON_SURFACE)
            e.control.update()

        def unhighlight(e: ft.Event[ft.GestureDetector]):
            e.control.content.bgcolor = None
            e.control.update()
    
        # Create our menu bar with submenu items
        file_options = shad.ContextMenu(
            open_on_tap=True,
            content=ft.GestureDetector(
                ft.Container(ft.Icon(ft.Icons.MENU_OUTLINED, ft.Colors.PRIMARY), border_radius=6, padding=8),
                on_enter=highlight, on_exit=unhighlight, mouse_cursor=ft.MouseCursor.CLICK
            ), 
            items=[      # The options shown inside of our button
                shad.MenuItem(
                    "New Story",
                    ft.Icon(ft.Icons.ADD_CIRCLE_OUTLINE_ROUNDED, ft.Colors.PRIMARY, size=20),
                    on_click=handle_create_story,
                ),
                shad.MenuItem(
                    "Open Story",
                    leading=ft.Icon(ft.CupertinoIcons.BOOK, ft.Colors.PRIMARY, size=20),
                    on_click=handle_open_story,
                ),
                shad.MenuItem(
                    "Rename Story",
                    leading=ft.Icon(ft.Icons.EDIT_OUTLINED, ft.Colors.PRIMARY, size=20),
                    disabled=self.story is None,
                    on_click=handle_rename_story,
                ),
                shad.MenuItem(
                    "Export",
                    leading=ft.Icon(ft.Icons.FILE_DOWNLOAD_OUTLINED, ft.Colors.PRIMARY, size=20),
                    disabled=self.story is None,
                    tooltip="Export widgets from your story into other formats.",
                    on_click=handle_export,
                ),
                shad.MenuItem(
                    "Settings",
                    leading=ft.Icon(ft.Icons.SETTINGS_OUTLINED, ft.Colors.PRIMARY, size=20),
                    on_click=handle_settings_clicked,
                ),
                shad.MenuItem(
                    "Delete Story", 
                    leading=ft.Icon(ft.Icons.DELETE_OUTLINED, ft.Colors.ERROR, size=20),
                    disabled=self.story is None,
                    on_click=handle_delete_story,
                ),
            ],
        )



        

        settings_button = ft.IconButton(
            ft.Icons.SETTINGS_OUTLINED, ft.Colors.PRIMARY,
            on_click=handle_settings_clicked,
            style=ft.ButtonStyle(bgcolor=ft.Colors.SURFACE, shape=ft.RoundedRectangleBorder(radius=8), mouse_cursor=ft.MouseCursor.CLICK),
        )


        self.content = ft.Row(
            spacing=0, visible=not self.page.platform.is_mobile(),
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            margin=ft.Margin.only(left=10),
            controls=[
                file_options,    # File options button
                ft.Row([        # Row that has alpha text, info button, and settings button
                    ft.Text(
                        "Alpha", color=ft.Colors.PRIMARY, weight=ft.FontWeight.BOLD, 
                        tooltip=Tooltip("Storyboard is currently in alpha. Bugs are expected. More features coming soon! \nJoin the Discord (Settings -> Resources) to suggest your features and report bugs")
                    ),  # Feedback button
                    ft.Icon(
                        ft.Icons.INFO_OUTLINED, color=ft.Colors.PRIMARY, scale=.5, 
                        tooltip=Tooltip("Storyboard is currently in alpha. Bugs are expected. More features coming soon! \nJoin the Discord (Settings -> Resources) to suggest your features and report bugs")
                    ),
                    app.cloud_setter,
                    settings_button,   # Settings button
                ], tight=True, spacing=0, )
            ]
        )

        self.page.appbar = ft.AppBar(
            file_options,
            title=self.story.data.get('title') if self.story else "StoryBoard",
            actions=[
                ft.Text(
                    "Alpha", color=ft.Colors.PRIMARY, weight=ft.FontWeight.BOLD, 
                    tooltip="Storyboard is currently in alpha. Bugs are expected. More features coming soon! \nJoin the Discord (Settings -> Resources) to suggest your features and report bugs"
                ),  # Feedback button
                ft.Icon(
                    ft.Icons.INFO_OUTLINED, color=ft.Colors.PRIMARY, scale=.5, 
                    tooltip="Storyboard is currently in alpha. Bugs are expected. More features coming soon! \nJoin the Discord (Settings -> Resources) to suggest your features and report bugs"
                ),
                app.cloud_setter,
                settings_button,   # Settings button
            ]
        ) if self.page.platform.is_mobile() else None