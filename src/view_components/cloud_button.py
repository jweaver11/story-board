import flet as ft
import flet_shadcn_ui as shad
from utils import google_drive
import asyncio
from styles.tooltip import Tooltip


# Our cloud button for showing google drive connection status
@ft.component
def CloudButton(app):
    async def handle_connect_cloud(e=None):
        ''' Opens the browser so the user can connect their Google account '''

        # Disable during tutorial
        if ft.context.page.route == "/tutorial":    
            return ft.context.page.show_dialog(shad.Toast("Action not possible during tutorial", variant=shad.ToastVariant.DESTRUCTIVE))

        # Already authenticated, no need to connect again (should be impossible)
        if is_authed:  
            return

        # Attempt to connect to Google Drive
        try:
            set_is_authing(True)    # Update loading state
            ft.context.page.show_dialog(shad.Toast("Opening browser to connect your Google account..."))
            await asyncio.to_thread(google_drive.authenticate)   
            
            ft.context.page.show_dialog(shad.Toast("Google account connected."))
            set_is_authed(True)
        except Exception as ex:
            ft.context.page.show_dialog(shad.Toast(google_drive.describe_error(ex), variant=shad.ToastVariant.DESTRUCTIVE)) # Show error if authentication fails

        finally:
            set_is_authing(False)
        

    def handle_push_story(e=None):
        ''' Handles the push story action to Google Drive '''
        return

        story = app.get_active_story()
        if not story:
            ft.context.page.show_dialog(shad.Toast("No story is open to push."))
            return
        
        async def push_story():
            page = ft.context.page
            await page.push_route("/pushing_to_cloud")
            try:
                return await google_drive.push_story_cloud(app, story)
            finally:
                await page.push_route(story.route)

        story_title = story.data.get('title', '')

        ft.context.page.show_dialog(
            shad.Dialog(
                title=F"Push {story_title} to Google Drive?",
                description=f"This saves {story_title} to your Google Drive from your current device. Make sure this device has the most up-to-date version of your story.",
                actions=[
                    shad.Button("Cancel", on_click=lambda: ft.context.page.pop_dialog(), color=ft.Colors.ERROR, size=shad.ButtonSize.SM, variant=shad.ButtonVariant.OUTLINE),
                    shad.Button("Confirm", on_click=push_story, color=ft.Colors.PRIMARY, size=shad.ButtonSize.SM, variant=shad.ButtonVariant.OUTLINE),
                ],
            )
        )

    

    def handle_pull_story(e=None):
        return
        story = app.get_active_story()
        if not story:
            ft.context.page.show_dialog(shad.Toast("No story is open to pull."))
            return
        story_id = story.data.get('id')
        story_title = story.data.get('title', '')

        async def pull_story():

            # Leave the story view first so its components unmount (and flush any saves) BEFORE the files are replaced
            await ft.context.page.push_route("/pulling_from_cloud")
            await asyncio.sleep(0.3)
            old_story = app.stories.get(story_id)
            try:
                pass
                #story = await google_drive.pull_story_cloud(app, story_id)
            except Exception:
                if old_story is not None:
                    await ft.context.page.push_route(old_story.route)
                else:
                    await ft.context.page.push_route("/")
                raise
            app.settings.story = story
            await ft.context.page.push_route(story.route)
            return len([f for _, _, files in os.walk(story.data.get('directory_path')) for f in files])

        ft.context.page.show_dialog(
            shad.Dialog(
                title=f"Pull {story_title} from cloud?",
                description=ft.Text(f"This pulls {story_title} from your Google Drive to this device. This will overwrite any local data, so make sure the cloud has the most up-to-date version of your story."),
                actions=[
                    shad.Button("Cancel", on_click=lambda: ft.context.page.pop_dialog(), color=ft.Colors.ERROR, size=shad.ButtonSize.SM, variant=shad.ButtonVariant.OUTLINE),
                    shad.Button("Confirm", on_click=pull_story, color=ft.Colors.PRIMARY, size=shad.ButtonSize.SM, variant=shad.ButtonVariant.OUTLINE)
                ]
            )
        )

    is_authed, set_is_authed = ft.use_state(app.is_cloud_authed())
    is_authing, set_is_authing = ft.use_state(False)

    # Cloud controls
    cloud_loading = ft.ProgressBar(width=24, bar_height=2, visible=is_authing)  # Progress bar to indicate cloud operations (e.g., push/pull)

    # Cloud menu button for Google Drive actions on the menu bar
    cloud_button: ft.PopupMenuButton = ft.PopupMenuButton( 
        icon=ft.Icons.CLOUD_DONE_OUTLINED if is_authed == True else ft.Icons.CLOUD_OUTLINED,
        icon_color=ft.Colors.PRIMARY,
        tooltip=Tooltip("Google Drive options"),
        style=ft.ButtonStyle(
            mouse_cursor=ft.MouseCursor.CLICK, 
            shape=ft.RoundedRectangleBorder(radius=6),
            overlay_color={ft.ControlState.HOVERED: ft.Colors.with_opacity(0.1, ft.Colors.ON_SURFACE)}
        ),
        menu_padding=0,
        popup_animation_style=ft.AnimationStyle(
            ft.Duration(milliseconds=200),
            ft.Duration(milliseconds=200),
            ft.AnimationCurve.DECELERATE, 
            ft.AnimationCurve.DECELERATE
        ),
        items=[
            ft.PopupMenuItem(
                ft.Text(
                    spans=[
                        ft.TextSpan("Push to Google Drive\n"),
                        ft.TextSpan(
                            "Saves current story to your Google Drive, overwriting any existing cloud data. Use this as a backup, or to pick up where you left off on another device.",
                            style=ft.TextStyle(color=ft.Colors.OUTLINE, size=12), expand=True, 
                        ),
                    ],
                    width=220   # Bind the width, since popupmenuitems styling are jacked up otherwise.
                ),
                icon=ft.Icon(ft.Icons.CLOUD_UPLOAD_OUTLINED, ft.Colors.PRIMARY), 
                on_click=handle_push_story,
                padding=10,
                #disabled=not app.get_active_story(),
                mouse_cursor=ft.MouseCursor.CLICK
            ),
            ft.PopupMenuItem(ft.Divider(), height=10, disabled=True),
            ft.PopupMenuItem(
                ft.Text(
                    spans=[
                        ft.TextSpan("Pull from Google Drive\n"),
                        ft.TextSpan(
                            "Pull the current story from your Google Drive to this device. This will overwrite any local data, so make sure the cloud has the latest version.", 
                            style=ft.TextStyle(color=ft.Colors.OUTLINE, size=12)
                        )
                    ],
                    width=220   # Bind the width, since popupmenuitems styling are jacked up otherwise.
                ), 
                ft.Icon(ft.Icons.CLOUD_DOWNLOAD_OUTLINED, ft.Colors.PRIMARY), 
                on_click=handle_pull_story, 
                expand=True, padding=10,
                #disabled=not app.get_active_story(),
                mouse_cursor=ft.MouseCursor.CLICK
            )
        ] if is_authed else [
            ft.PopupMenuItem(
                ft.Text(
                    spans=[
                        ft.TextSpan("Connect to Google Drive\n"),
                        ft.TextSpan(
                            "Connect your device to Google Drive to enable cloud sync.", 
                            style=ft.TextStyle(color=ft.Colors.OUTLINE, size=12)
                        )
                    ],
                    width=220   # Bind the width, since popupmenuitems styling are jacked up otherwise.
                ), 
                ft.Icon(ft.Icons.CLOUD_DOWNLOAD_OUTLINED, ft.Colors.PRIMARY), 
                on_click=handle_connect_cloud, expand=True, padding=10,
                mouse_cursor=ft.MouseCursor.CLICK
            )
        ]
    )    

    # The control that holds the cloud buttons functionality and the loading bar underneath
    return ft.Column([
        cloud_button,
        #cloud_loading,
    ], spacing=0, horizontal_alignment=ft.CrossAxisAlignment.CENTER)