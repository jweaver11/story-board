import flet as ft
from models.views.story import Story
from contexts.contexts import AppContext, SettingsContext
import flet_shadcn_ui as shad
from contexts.settings import settings_dlg
from styles.buttons import PopupMenuButton, PopupMenuItem
from styles.icons import all_icons
from styles.text_styles import popup_menu_text
from utils.dialogs import new_story_dlg, open_story_dlg, rename_story_dlg, delete_story_dlg
from view_components.mobile.mobile_new_items import mobile_new_items

@ft.component
def NewItemButton(story: Story=None):

   
    settings = ft.use_context(SettingsContext)

    showing_sheet, set_showing_sheet = ft.use_state(False)
    ft.use_dialog(bottom_action_sheet(story, set_showing_sheet) if showing_sheet else None)

    return PopupMenuButton(
        content=ft.Container(content=ft.Icon(ft.Icons.ADD, ft.Colors.ON_SURFACE), bgcolor=ft.Colors.PRIMARY_CONTAINER, shape=ft.BoxShape.CIRCLE, padding=8),
        disabled=story is None,
        items=mobile_new_items(story, settings)
    )

# Will activate cupertino bottom sheet
def bottom_action_sheet(story: Story, set_showing_sheet: callable):
    return ft.BottomSheet(
        on_dismiss=lambda: set_showing_sheet(False),
        #fullscreen=True,
        scrollable=True,
        shape=ft.RoundedRectangleBorder(radius=10),
        draggable=True,
        show_drag_handle=True,
        content=ft.Column(
            expand=True,
            controls=[
                ft.Text("New Item"),
                # Add your new item controls here
            ]
        )
    )
     

@ft.component
def MobileMenuBar(story: Story=None):

    app = ft.use_context(AppContext)
    settings = ft.use_context(SettingsContext)

     # State for the open dialog
    show_open_dlg, set_show_open_dlg = ft.use_state(False)
    can_open, set_can_open = ft.use_state(False)    # Whether we have selected a story or not
    selected_story = ft.use_ref(None)   # The story we have selected
    ft.use_dialog(open_story_dlg(ft.context.page, app, set_show_open_dlg, can_open, set_can_open, selected_story) if show_open_dlg else None)

    # Build the settings dialog
    show_settings_dlg, set_show_settings_dlg = ft.use_state(False)
    ft.use_dialog(settings_dlg(app, settings, set_show_settings_dlg, story) if show_settings_dlg else None)

    async def handle_settings_clicked(e=None):
        ''' Goes to the settings page '''
        if ft.context.page.route == "/tutorial":
            return ft.context.page.show_dialog(shad.Toast("Action not possible during tutorial", variant=shad.ToastVariant.DESTRUCTIVE))
        set_show_settings_dlg(True)

    # Sheet to open when the file button is clicked
    file_actions_sheet = ft.CupertinoBottomSheet(
        ft.CupertinoActionSheet(
            cancel=ft.CupertinoActionSheetAction("Cancel", on_click=lambda: ft.context.page.pop_dialog()),
            actions=[
                ft.CupertinoActionSheetAction("Create Story", on_click=lambda: ft.context.page.show_dialog(new_story_dlg(ft.context.page, app))),
                ft.CupertinoActionSheetAction("Open Story", on_click=lambda: set_show_open_dlg(True)),
                ft.CupertinoActionSheetAction("Rename Story", on_click=lambda: ft.context.page.show_dialog(rename_story_dlg(ft.context.page, app, story)), visible=story is not None),
                ft.CupertinoActionSheetAction("Settings", on_click=handle_settings_clicked),
                ft.CupertinoActionSheetAction("Delete Story", destructive=True, on_click=lambda: ft.context.page.show_dialog(delete_story_dlg(ft.context.page, app, story)), visible=story is not None),
            ]
        )
    )

    # Button that opens the file options
    file_options = ft.IconButton(ft.Icons.MENU_OUTLINED, ft.Colors.ON_SURFACE, on_click=lambda: ft.context.page.show_dialog(file_actions_sheet))

    # Button to file browse our items
    items_button = ft.IconButton(
        ft.Icons.NOW_WIDGETS_OUTLINED, 
        ft.Colors.ON_SURFACE, 
        on_click=ft.context.page.show_drawer if story else lambda: None
    )

    # Button to open settings dialog
    settings_button = ft.IconButton(ft.Icons.SETTINGS_OUTLINED, ft.Colors.ON_SURFACE, on_click=handle_settings_clicked)

    return ft.Row(
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
        alignment=ft.MainAxisAlignment.SPACE_EVENLY,
        controls=[
            items_button,
            NewItemButton(story),
            file_options,
        ]
    )
    
    