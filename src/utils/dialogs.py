''' Any shared dialogs that multiple locations use '''

import flet as ft
import flet_shadcn_ui as shad
from utils.check_unique import check_story_unique
import asyncio
from utils import google_drive
import os

# Called when file -> new is clicked
def new_story_dlg(page: ft.Page, app) -> ft.DialogControl:
    ''' Opens a dialog to create a new story. Checks story is unique or not '''

    if page.route == "/tutorial":
        return page.show_dialog(shad.Toast("Action not possible during tutorial", variant=shad.ToastVariant.DESTRUCTIVE))
    
    async def submit_new_story(e=None):
        ''' Creates a new story with the given title '''

        title = story_title_field.value.strip()
        
        if not title or not check_story_unique(app, title, None):
            page.show_dialog(shad.Toast(
                "Story title cannot be empty" if not title else f"A story named '{title}' already exists",
                variant=shad.ToastVariant.DESTRUCTIVE,
            ))
            return None
        page.pop_dialog()

        if app.create_story(title, template=template.value) is None:
            return  # Title was invalid or already used. Keep the dialog open
        

    # Create a reference to the text field so we can access its value
    story_title_field = shad.Input( # Desktop
        label="Story Title",
        autofocus=True,
        on_submit=submit_new_story,
    ) if page.platform.is_mobile() else ft.CupertinoTextField(   # Mobile
        dense=True,
        autofocus=True,
        on_submit=submit_new_story,
        capitalization=ft.TextCapitalization.SENTENCES,
        margin=ft.Margin.only(top=6)
    )

    # Create our action buttons for the bottom of the dialog
    actions = [
        # Desktop actions
        shad.Button("Cancel", on_click=lambda: page.pop_dialog(), color=ft.Colors.ERROR, variant=shad.ButtonVariant.OUTLINE, size=shad.ButtonSize.SM),
        shad.Button("Create", on_click=submit_new_story, color=ft.Colors.PRIMARY, variant=shad.ButtonVariant.OUTLINE, size=shad.ButtonSize.SM)
    ] if page.platform.is_mobile() else [
        # Mobile actions
        ft.CupertinoDialogAction("Cancel", on_click=lambda: page.pop_dialog(), text_style=ft.TextStyle(color=ft.Colors.ERROR)),
        ft.CupertinoDialogAction("Create", on_click=submit_new_story),
    ]

    # The dialog that will pop up whenever the new story button is clicked
    dlg = shad.Dialog(      # Desktop
        title="Create New Story", 
        content=ft.Column([
            story_title_field,
            shad.Separator(),
            template := shad.RadioGroup(
                value="default",
                label="Templates",
                items=[
                    shad.Radio("blank", "Blank", "An empty story with no initial content."),
                    shad.Radio("default", "Default", "A story with basic structure and widgets.")
                ],
            )
        ]),
        actions=actions,
    ) if page.platform.is_mobile() else ft.CupertinoAlertDialog(   # Mobile
        title="Create New Story",
        content=ft.Column([
            story_title_field,
            
            template := ft.RadioGroup(
                value="default",
                content=ft.Column([
                    ft.Text("Templates", style=ft.TextStyle(weight=ft.FontWeight.W_500), size=14),
                    ft.Radio("Blank", value="blank", adaptive=True),
                    ft.Radio("Default", value="default", adaptive=True),
                ], spacing=0),
            ),
        ]),
        actions=actions,
    )

    return dlg


def open_story_dlg(page: ft.Page, app) -> ft.DialogControl:
    ''' Opens a dialog to open an existing story '''

    if page.route == "/tutorial":
        return page.show_dialog(shad.Toast("Action not possible during tutorial", variant=shad.ToastVariant.DESTRUCTIVE))

    # Called when a new story text button is clicked
    def change_selected_story(e):
        ''' Changes our selected story variable '''

        nonlocal selected_story
        selected_story = e.control.value
        open_button.disabled = False
        open_button.style=ft.ButtonStyle(color=ft.Colors.PRIMARY, mouse_cursor="click")
        open_button.update()
        

    cloud_stories = []
    selected_story = None

    # Returns a list of all story titles available to open
    def get_stories_list() -> ft.Control:
        ''' Returns a list of all story titles available to open '''
        
        ctrls = []

        # Use something better than radio in future, but for now this works
        for story in app.stories.values():
            ctrls.append(shad.Radio(value=f"local:{story.id}", label=story.title))

        ctrls.append(shad.Separator(ft.Margin.only(top=6, bottom=4), width=450))
        ctrls.append(ft.Text("Cloud Stories", color=ft.Colors.ON_SURFACE, weight=ft.FontWeight.W_500))

        ctrls.append(ft.Text("Connect to Google Drive to access your cloud stories.", visible=not app.is_cloud_authed()))
        ctrls.append(ft.ProgressRing(width=24, height=24, stroke_width=3, visible=app.is_cloud_authed()))
        
        return ctrls

    async def load_cloud_stories():
        ''' Fills in the cloud section once the metadata has been read, so the dialog itself opens immediately '''
        nonlocal cloud_stories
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
            page.pop_dialog()
            return

        source, _, story_id = selected_story.partition(":")
        page.pop_dialog()

        if source == "cloud":
            if app.cloud_syncing:
                page.show_dialog(shad.Toast("A cloud sync is already in progress.", variant=shad.ToastVariant.DESTRUCTIVE))
                return
            active = app.get_active_story()
            if active and os.path.basename(os.path.normpath(active.get_directory_path())) == story_id:
                await google_drive.pull_story_cloud(app, active.id)
                return
            app.cloud_syncing = True
            try:
                page.show_dialog(shad.Toast("Pulling changes from your google drive..."))
                await app.save_current_story()
                story = await google_drive.import_story_cloud(app, story_id)
            except Exception as ex:
                page.show_dialog(shad.Toast(google_drive.describe_error(ex), variant=shad.ToastVariant.DESTRUCTIVE))
                return
            finally:
                app.cloud_syncing = False
            page.show_dialog(shad.Toast("Pulled story from Google Drive"))
        else:
            await app.save_current_story()
            story = app.stories[story_id]

        page.navigate(story.route)

    open_button = shad.Button("Open", on_click=open_selected_story, disabled=True, color=ft.Colors.PRIMARY, variant=shad.ButtonVariant.OUTLINE, size=shad.ButtonSize.SM)

    stories_list = shad.RadioGroup(
        label="Stories on this device",
        items=get_stories_list(),
        on_change=change_selected_story
    )

    if app.is_cloud_authed() == True:
        page.run_task(load_cloud_stories)

    # Our alert dialog that pops up when file -> open is clicked
    dlg = shad.Dialog(
        title="Select Story to open",
        description="Opening a story from the cloud will overwrite the local version if it exists.",
        content=stories_list,
        actions=[
            shad.Button("Cancel", on_click=lambda e: page.pop_dialog(), color=ft.Colors.ERROR, variant=shad.ButtonVariant.OUTLINE, size=shad.ButtonSize.SM),
            open_button,
        ]
    )

    return dlg


def rename_story_dlg(page: ft.Page, app, story) -> ft.DialogControl:
    if page.route == "/tutorial":
        return shad.Toast("Action not possible during tutorial", variant=shad.ToastVariant.DESTRUCTIVE)

    async def rename_story(e=None):
        page.pop_dialog()
        old_name = os.path.basename(os.path.normpath(story.get_directory_path()))
        page.pop_dialog()


        # Renames story locally
        if not await app.rename_story(story.id, title_tf.value):
            return

        # Keep the cloud copy in step: rename its folder if authed. Otherwise the old cloud folder is left alone and the next push uploads this as a new story
        if app.is_cloud_authed() == True:
            try:
                new_name = os.path.basename(os.path.normpath(story.get_directory_path()))
                await asyncio.to_thread(google_drive.rename_story_folder, old_name, new_name)
                await asyncio.to_thread(google_drive.push_story_if_in_cloud, story.get_directory_path())
            except Exception as ex:
                page.show_dialog(shad.Dialog(f"Renamed locally, but failed to update cloud copy: {ex}", variant=shad.DialogVariant.ALERT))

    title_tf = ft.TextField(
        value=story.title,
        autofocus=True, capitalization=ft.TextCapitalization.WORDS,
        on_submit=rename_story,
    )
    title_tf = shad.Input(
        value=story.title,
        autofocus=True,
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
        title=f"Rename {story.title}", 
            
        # Main content is text box for user to input story title
        content=ft.Column(tight=True, width=320, controls=rename_controls),

        # Our two action buttons at the bottom of the dialog
        actions=[
            shad.Button("Cancel", on_click=lambda: page.pop_dialog(), color=ft.Colors.ERROR, variant=shad.ButtonVariant.OUTLINE, size=shad.ButtonSize.SM),
            shad.Button("Rename", on_click=rename_story, color=ft.Colors.PRIMARY, variant=shad.ButtonVariant.OUTLINE, size=shad.ButtonSize.SM),
        ],
    )
    return dlg

def delete_story_dlg(page: ft.Page, app, story) -> ft.DialogControl:
    if page.route == "/tutorial":
        return page.show_dialog(shad.Toast("Action not possible during tutorial", variant=shad.ToastVariant.DESTRUCTIVE))

    async def confirm_delete(e=ft.Event):
        try:
            page.pop_dialog()

            story_id = story.id
            delete_cloud = delete_from_cloud_switch.value and app.is_cloud_authed() == True

            # Local delete first, so the UI doesn't wait on the network
            title = app.delete_story(story_id)

            await page.push_route("/loading")
            page.title = "StoryBoard (alpha)"
            page.update()
            await asyncio.sleep(0.05)

            if not delete_cloud:
                await page.push_route("/")
                page.show_dialog(shad.Toast(f"{title} deleted successfully.", variant=shad.ToastVariant.DESTRUCTIVE))
                return

            

            async def delete_cloud_copy():
                try:
                    await asyncio.to_thread(google_drive.delete_story, story_id)
                    page.show_dialog(shad.Toast(f"{title} deleted successfully (also removed from Google Drive).", variant=shad.ToastVariant.DESTRUCTIVE))
                except Exception as ex:
                    page.show_dialog(shad.Toast(f"{title} deleted locally, but the cloud copy could not be deleted: {google_drive.describe_error(ex)}", variant=shad.ToastVariant.DESTRUCTIVE))
            page.run_task(delete_cloud_copy)

        except Exception as e:
            print(f"Error deleting story: {e}")
        await page.push_route("/")
        page.update()

    delete_from_cloud_switch = shad.Switch(
        label="Delete from cloud as well",
        value=app.is_cloud_authed() == True,
        visible=app.is_cloud_authed() == True,
    )

    dlg = shad.Dialog(
        title=f"Delete {story.title}?",
        description="Are you sure you want to delete this story? This action cannot be undone!",
        content=delete_from_cloud_switch,
        actions=[
            shad.Button("Cancel", on_click=lambda: page.pop_dialog(), color=ft.Colors.ERROR, variant=shad.ButtonVariant.OUTLINE, size=shad.ButtonSize.SM),
            shad.Button(f"Delete '{story.title}'", on_click=confirm_delete, variant=shad.ButtonVariant.DESTRUCTIVE, size=shad.ButtonSize.SM),
        ],
    )

    return dlg
