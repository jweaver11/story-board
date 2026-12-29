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
        return shad.Toast("Action not possible during tutorial", variant=shad.ToastVariant.DESTRUCTIVE)
    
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
    ) if page.platform.is_desktop() else ft.CupertinoTextField(   # Mobile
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
    ] if page.platform.is_desktop() else [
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
    ) if page.platform.is_desktop() else ft.CupertinoAlertDialog(   # Mobile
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


def open_story_dlg(page: ft.Page, app, set_show_open_dlg: callable, can_open: bool, set_can_open: callable, selected_story: ft.Ref) -> ft.DialogControl:
    ''' Opens a dialog to open an existing story '''

    # Close the dialogs. If we're opening the story, we don't reset the selected story reference.
    def close_dialog(e=None):
        selected_story.current = None
        set_show_open_dlg(False)
        set_can_open(False)

    # Called when the 'open' button is clicked in the bottom right of the dialog
    async def open_story(e=None):
        ''' Changes the route to the selected story '''

        if selected_story.current is None:
            close_dialog()
            return

        source, story_id, drive_file_id = (
            selected_story.current.split(":", 2) + ["", ""]
        )[:3]

        # If cloud story
        if source == "cloud":
            if app.cloud_syncing:
                ft.context.page.show_dialog(shad.Toast("A cloud sync is already in progress.", variant=shad.ToastVariant.DESTRUCTIVE))
                return
            active = app.get_active_story()
            if active and getattr(active, "drive_file_id", None) == drive_file_id:
                await google_drive.pull_story_cloud(app, active.id)
                return
            app.cloud_syncing = True
            try:
                ft.context.page.show_dialog(shad.Toast("Pulling changes from your google drive..."))
                await app.save_current_story()
                story = await google_drive.import_story_cloud(
                    app,
                    story_id,
                    drive_file_id,
                )
            except Exception as ex:
                ft.context.page.show_dialog(shad.Toast(google_drive.describe_error(ex), variant=shad.ToastVariant.DESTRUCTIVE))
                return
            finally:
                app.cloud_syncing = False
            ft.context.page.show_dialog(shad.Toast("Pulled story from Google Drive"))

        # If a local story, just save it and grab the story object
        else:
            await app.save_current_story()
            story = app.stories[story_id]

        # Close the dialog and navigate to the story route
        close_dialog()
        ft.context.page.navigate(story.route)

    # Disable during tutorial
    if page.route == "/tutorial":
        return shad.Toast("Action not possible during tutorial", variant=shad.ToastVariant.DESTRUCTIVE)

    # The dialog for selecting a story to open
    dlg = shad.Dialog(      # Desktop
        title="Select Story to open",
        description="Opening a story from the cloud will overwrite the local version if it exists.",
        content=StoryList(app, set_can_open=set_can_open, selected_story=selected_story),
        on_dismiss=close_dialog,
        actions=[
            shad.Button("Cancel", on_click=close_dialog, color=ft.Colors.ERROR, variant=shad.ButtonVariant.OUTLINE, size=shad.ButtonSize.SM),
            OpenActionButton(can_open=can_open, open_story=open_story)
        ]
    ) if page.platform.is_desktop() else ft.CupertinoAlertDialog(    # Mobile
        title="Select Story to open",
        content=StoryList(app, set_can_open=set_can_open, selected_story=selected_story),
        on_dismiss=close_dialog,
        actions=[
            ft.CupertinoDialogAction(ft.Text("Cancel", color=ft.Colors.ERROR), on_click=close_dialog),
            OpenActionButton(can_open=can_open, open_story=open_story)
        ]
    )

    return dlg

# Story list component for opening stories
@ft.component
def StoryList(app, set_can_open: callable, selected_story: ft.Ref) -> ft.Control:
    # Update the reference and button to open the selected story
    def select_story(e: ft.Event[ft.RadioGroup]):
        selected_story.current = e.control.value
        set_can_open(True)

    cloud_authed = app.is_cloud_authed()
    cloud_stories, set_cloud_stories = ft.use_state([])
    loading_cloud, set_loading_cloud = ft.use_state(cloud_authed)
    cloud_error, set_cloud_error = ft.use_state("")

    async def load_cloud_stories():
        if not cloud_authed:
            return
        set_loading_cloud(True)
        set_cloud_error("")
        try:
            stories = await asyncio.to_thread(google_drive.list_cloud_stories)
        except Exception as ex:
            set_cloud_error(google_drive.describe_error(ex))
        else:
            set_cloud_stories(stories)
        finally:
            set_loading_cloud(False)

    ft.on_mounted(load_cloud_stories)

    controls = [
        shad.Radio(value=f"local:{story.id}", label=story.title)
        for story in app.stories.values()
    ]
    controls.extend([
        shad.Separator(ft.Margin.only(top=6, bottom=4), width=450),
        ft.Text("Cloud Stories", color=ft.Colors.ON_SURFACE, weight=ft.FontWeight.W_500),
    ])

    if not cloud_authed:
        controls.append(ft.Text("Connect to Google Drive to access your cloud stories."))
    elif loading_cloud:
        controls.append(ft.ProgressRing(width=24, height=24, stroke_width=3))
    elif cloud_error:
        controls.append(ft.Text(cloud_error, color=ft.Colors.ERROR, size=12))
    elif not cloud_stories:
        controls.append(ft.Text("No stories found in the cloud.", color=ft.Colors.OUTLINE, size=12))
    elif ft.context.page.platform.is_desktop():
        controls.extend(
            shad.Radio(
                value=f"cloud:{story['id']}:{story['drive_file_id']}",
                label=story['title'],
            )
            for story in cloud_stories
        )
    else:
        controls.extend(
            ft.Radio(
                value=f"cloud:{story['id']}:{story['drive_file_id']}",
                label=story['title'],
                adaptive=True,
            )
            for story in cloud_stories
        )

    # The list of stories to display in the dialog, both local and cloud
    stories_list = shad.RadioGroup(     # Desktop
        label="Stories on this device",
        items=controls,
        on_change=select_story,
        value=selected_story.current
    ) if ft.context.page.platform.is_desktop() else ft.RadioGroup(  # Mobile
        content=ft.Column(controls, spacing=0),
        on_change=select_story,
        value=selected_story.current
    )

    return stories_list

# Open Action button for opening a selected story
@ft.component
def OpenActionButton(can_open: bool, open_story: callable) -> ft.Control:
    return shad.Button(     # Desktop
        "Open", 
        on_click=open_story,  # Flag to use the selected story ref and not reset it
        disabled=not can_open, 
        color=ft.Colors.PRIMARY, 
        variant=shad.ButtonVariant.OUTLINE, 
        size=shad.ButtonSize.SM,
    ) if ft.context.page.platform.is_desktop() else ft.CupertinoButton(     # Mobile
        "Open",
        on_click=open_story, # Flag to use the selected story ref and not reset it
        disabled=not can_open,
    )


# Dialog for renaming stories
def rename_story_dlg(page: ft.Page, app, story) -> ft.DialogControl:
    if page.route == "/tutorial":
        return shad.Toast("Action not possible during tutorial", variant=shad.ToastVariant.DESTRUCTIVE)

    async def rename_story(e=None):
        page.pop_dialog()
        page.pop_dialog()


        # Renames story locally
        if not await app.rename_story(story.id, title_tf.value):
            return

        # Keep the cloud copy in step: rename its folder if authed. Otherwise the old cloud folder is left alone and the next push uploads this as a new story
        if app.is_cloud_authed() == True:
            try:
                if story.drive_file_id:
                    new_name = os.path.basename(os.path.normpath(story.get_directory_path()))
                    await asyncio.to_thread(
                        google_drive.rename_story_folder,
                        story.drive_file_id,
                        new_name,
                    )
                    await asyncio.to_thread(
                        google_drive.push_story,
                        story.get_directory_path(),
                        story.get_widgets_directory_path(),
                        None,
                        story.drive_file_id,
                    )
            except Exception as ex:
                page.show_dialog(shad.Dialog(f"Renamed locally, but failed to update cloud copy: {ex}", variant=shad.DialogVariant.ALERT))

    # Title control for editing the current title
    title_tf = shad.Input(      # Desktop
        value=story.title,
        autofocus=True,
        on_submit=rename_story,
    ) if page.platform.is_desktop() else ft.CupertinoTextField(      # Mobile
        value=story.title,
        autofocus=True,
        on_submit=rename_story,
        capitalization=ft.TextCapitalization.WORDS,
    )

    # Action buttons cancelling or confirming the rename
    actions = [     # Desktop
        shad.Button("Cancel", on_click=lambda: page.pop_dialog(), color=ft.Colors.ERROR, variant=shad.ButtonVariant.OUTLINE, size=shad.ButtonSize.SM),
        shad.Button("Rename", on_click=rename_story, color=ft.Colors.PRIMARY, variant=shad.ButtonVariant.OUTLINE, size=shad.ButtonSize.SM),
    ] if page.platform.is_desktop() else [   # Mobile
        ft.CupertinoDialogAction("Cancel", on_click=lambda: page.pop_dialog(), text_style=ft.TextStyle(color=ft.Colors.ERROR)),
        ft.CupertinoDialogAction("Rename", on_click=rename_story),
    ]

    # Rename controls
    rename_controls = [title_tf]
    if app.is_cloud_authed() == True:   # Add warning that renaming will rename it in the drive too
        rename_controls.append(ft.Text(
            "If this story is saved in your Google Drive, the cloud copy will be renamed too.",
            italic=True, size=12, color=ft.Colors.OUTLINE,
        ))

    # Dialog for renaming the story
    dlg = shad.Dialog(      # Desktop
        title=f"Rename {story.title}", 
        content=ft.Column(tight=True, width=320, controls=rename_controls),
        actions=actions,
    ) if page.platform.is_desktop() else ft.CupertinoAlertDialog(      # Mobile
        title=f"Rename {story.title}",
        content=ft.Column(tight=True, width=320, controls=rename_controls),
        actions=actions
    )
    return dlg

def delete_story_dlg(page: ft.Page, app, story) -> ft.DialogControl:
    if page.route == "/tutorial":
        return shad.Toast("Action not possible during tutorial", variant=shad.ToastVariant.DESTRUCTIVE)

    async def confirm_delete(e=ft.Event):
        try:
            page.pop_dialog()

            story_id = story.id
            drive_file_id = story.drive_file_id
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
                    await asyncio.to_thread(google_drive.delete_story, drive_file_id)
                    page.show_dialog(shad.Toast(f"{title} deleted successfully (also removed from Google Drive).", variant=shad.ToastVariant.DESTRUCTIVE))
                except Exception as ex:
                    page.show_dialog(shad.Toast(f"{title} deleted locally, but the cloud copy could not be deleted: {google_drive.describe_error(ex)}", variant=shad.ToastVariant.DESTRUCTIVE))
            page.run_task(delete_cloud_copy)

        except Exception as e:
            print(f"Error deleting story: {e}")
        await page.push_route("/")
        page.update()

    delete_from_cloud_switch = shad.Switch(
        label="Delete from cloud",
        value=app.is_cloud_authed() == True,
        visible=app.is_cloud_authed() == True,
    ) if page.platform.is_desktop() else ft.CupertinoSwitch(
        label="Delete from cloud",
        value=app.is_cloud_authed() == True,
        visible=app.is_cloud_authed() == True,
    )

    dlg = shad.Dialog(
        title=f"Delete {story.title}?",
        description="Are you sure you want to delete this story? This action cannot be undone!",
        content=delete_from_cloud_switch,
        actions=[
            shad.Button("Cancel", on_click=lambda: page.pop_dialog(), color=ft.Colors.ERROR, variant=shad.ButtonVariant.OUTLINE, size=shad.ButtonSize.SM),
            shad.Button("Delete", on_click=confirm_delete, variant=shad.ButtonVariant.DESTRUCTIVE, size=shad.ButtonSize.SM),
        ],
    ) if page.platform.is_desktop() else ft.CupertinoAlertDialog(
        title=f"Delete {story.title}?",
        content=delete_from_cloud_switch,
        actions=[
            ft.CupertinoDialogAction(
                ft.Text("Cancel", color=ft.Colors.ERROR),
                on_click=lambda _: page.pop_dialog(),
            ),
            ft.CupertinoDialogAction(
                "Delete",
                on_click=confirm_delete,
                destructive=True
            ),
        ],
    )

    return dlg
