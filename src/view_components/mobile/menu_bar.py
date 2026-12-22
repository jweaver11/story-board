import flet as ft
from models.views.story import Story
from contexts.contexts import AppContext, SettingsContext
from view_components.mobile.mobile_cloud_button import MobileCloudButton
import flet_shadcn_ui as shad
from contexts.settings import settings_dlg
from styles.buttons import PopupMenuButton, PopupMenuItem
from styles.icons import all_icons
from styles.text_styles import popup_menu_text
from utils.dialogs import new_story_dlg, open_story_dlg, rename_story_dlg, delete_story_dlg

@ft.component
def NewItemButton(story: Story=None):

    def show_new_item_dlg(e: ft.Event[ft.Control]):

        async def submit_item(e=None):
            ft.context.page.pop_dialog()
            # Grab our title from the textfield
            title = new_item_tf.value or ""
    
            # Protect against empty titles. They break things
            if title is None or title.strip() == "":
                return

            if new_item_type == "folder":
                await story.create_folder(name=title, color=settings.default_folder_color)
            else:
                kwargs = settings.widgets.get(new_item_type, {})
                await story.create_widget(title, new_item_type, **kwargs)

        new_item_type: str = e.control.data
        new_item_tf = ft.CupertinoTextField(autofocus=True, on_submit=submit_item, autocorrect=False)
        print("New widget type:", new_item_type)

        ft.context.page.show_dialog(
            ft.CupertinoAlertDialog(
                title=ft.Text(f"Name your {new_item_type.replace('_', ' ').title()}"),
                content=new_item_tf,
                actions=[
                    ft.CupertinoDialogAction("Cancel", on_click=ft.context.page.pop_dialog, text_style=ft.TextStyle(color=ft.Colors.ERROR)),
                    ft.CupertinoDialogAction("Create", on_click=submit_item)
                ]
            )
        )

    settings = ft.use_context(SettingsContext)

    showing_sheet, set_showing_sheet = ft.use_state(False)
    ft.use_dialog(bottom_action_sheet(story, set_showing_sheet) if showing_sheet else None)

    return PopupMenuButton(
        content=ft.Container(content=ft.Icon(ft.Icons.ADD, ft.Colors.ON_SURFACE), bgcolor=ft.Colors.PRIMARY_CONTAINER, shape=ft.BoxShape.CIRCLE, padding=8),
        #disabled=story is None,
        items=[
            popup_menu_text("Widgets"),    # Widgets label
            PopupMenuItem(
                icon=ft.Icon(ft.Icons.FOLDER_OUTLINED, ft.Colors.PRIMARY, size=20),
                content="Folder",
                data="folder", 
                on_click=show_new_item_dlg,
            )
        ] + [   # All our non-template widgets
            PopupMenuItem(
                icon=ft.Icon(all_icons.get(widget_data.get('icon', 'error'), 'error'), ft.Colors.PRIMARY, size=20),
                content=str(widget_name).replace('_', ' ').title(),
                data=widget_name, 
                on_click=show_new_item_dlg,
            )
            for widget_name, widget_data in settings.widgets.items() if not widget_data.get('sections')
        ] + [
            ft.PopupMenuItem(),
            popup_menu_text("Templates")  # Templates label
        ] + [       # All template widgets
            PopupMenuItem(
                icon=ft.Icon(all_icons.get(widget_data.get('icon', 'error'), 'error'), ft.Colors.PRIMARY, size=20),
                content=str(widget_name).replace('_', ' ').title(),
                data=widget_name, 
                on_click=show_new_item_dlg,
            )
            for widget_name, widget_data in settings.widgets.items() if widget_data.get('sections')
        ] + [   # Coming Soon section
            ft.PopupMenuItem(),
            popup_menu_text("Coming Soon"),
            PopupMenuItem(
                content="Canvas",
                icon=ft.Icon(all_icons.get('canvas', 'error'), ft.Colors.PRIMARY, size=20),
                data="canvas", on_click=show_new_item_dlg,
                tooltip="Create a new Canvas for sketching, drawing, or visual note taking",
                disabled=True, 
            ),
            PopupMenuItem(
                content="Canvas Board",
                icon=ft.Icon(all_icons.get('canvas_board', 'error'), ft.Colors.PRIMARY, size=20), 
                data="canvas_board", on_click=show_new_item_dlg,
                tooltip="Create a new Canvas Board to organize your panels and plan your story visually",
                disabled=True,
            ),
            PopupMenuItem(
                icon=ft.Icon(all_icons.get('comic_preview', 'error'), ft.Colors.PRIMARY, size=20), content="Comic Preview", 
                data="comic_preview", on_click=show_new_item_dlg,
                tooltip="Preview the panels in your story as a comic strip",
                disabled=True, 
            ),
        ]
    )

    return ft.IconButton(
        ft.Icons.ADD, 
        ft.Colors.ON_SURFACE,
        bgcolor=ft.Colors.PRIMARY_CONTAINER,
        on_click=lambda: set_showing_sheet(True) if story else None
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

    file_options = PopupMenuButton(
        icon=ft.Icon(ft.Icons.MENU_OUTLINED, ft.Colors.ON_SURFACE),
        
        items=[      # The options shown inside of our button
            PopupMenuItem(
                "New Story",
                ft.Icon(ft.Icons.ADD_CIRCLE_OUTLINE_ROUNDED, ft.Colors.PRIMARY,),
                on_click=lambda: ft.context.page.show_dialog(new_story_dlg(ft.context.page, app)),
            ),
            PopupMenuItem(
                "Open Story",
                ft.Icon(ft.Icons.FOLDER_OPEN_OUTLINED, ft.Colors.PRIMARY),
                on_click=lambda: set_show_open_dlg(True),
            ),
            PopupMenuItem(
                "Rename Story",
                ft.Icon(ft.Icons.EDIT_OUTLINED, ft.Colors.PRIMARY),
                disabled=story is None,
                on_click=lambda: ft.context.page.show_dialog(rename_story_dlg(ft.context.page, app, story)) if story is not None else lambda: None,
            ),
            PopupMenuItem(
                "Settings",
                ft.Icon(ft.Icons.SETTINGS_OUTLINED, ft.Colors.PRIMARY),
                on_click=handle_settings_clicked,
            ),
            PopupMenuItem(
                "Delete Story", 
                ft.Icon(ft.Icons.DELETE_OUTLINED, ft.Colors.ERROR),
                disabled=story is None,
                on_click=lambda: ft.context.page.show_dialog(delete_story_dlg(ft.context.page, app, story)) if story is not None else lambda: None,
            ),
        ],
    )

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
            file_options,
            items_button,
            NewItemButton(story),
            MobileCloudButton(app),
            settings_button
        ]
    )
    
    