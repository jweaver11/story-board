import flet as ft
from models.views.story import Story
from contexts.contexts import AppContext, SettingsContext
from view_components.desktop.cloud_button import CloudButton
import flet_shadcn_ui as shad
from contexts.settings import settings_dlg
from styles.buttons import PopupMenuButton, PopupMenuItem
from styles.icons import all_icons
from styles.text_styles import popup_menu_text

@ft.component
def NewItemButton(story: Story=None):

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
                #on_click=new_item_clicked,
            )
        ] + [   # All our non-template widgets
            PopupMenuItem(
                icon=ft.Icon(all_icons.get(widget_data.get('icon', 'error'), 'error'), ft.Colors.PRIMARY, size=20),
                content=str(widget_name).replace('_', ' ').title(),
                data=widget_name, 
                #on_click=new_item_clicked,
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
                #on_click=new_item_clicked,
            )
            for widget_name, widget_data in settings.widgets.items() if widget_data.get('sections')
        ] + [   # Coming Soon section
            ft.PopupMenuItem(),
            popup_menu_text("Coming Soon"),
            PopupMenuItem(
                content="Canvas",
                icon=ft.Icon(all_icons.get('canvas', 'error'), ft.Colors.PRIMARY, size=20),
               # data="canvas", on_click=new_item_clicked, close_on_click=True,
                tooltip="Create a new Canvas for sketching, drawing, or visual note taking",
                disabled=True, 
            ),
            PopupMenuItem(
                content="Canvas Board",
                icon=ft.Icon(all_icons.get('canvas_board', 'error'), ft.Colors.PRIMARY, size=20), 
                #data="canvas_board", on_click=new_item_clicked, close_on_click=True,
                tooltip="Create a new Canvas Board to organize your panels and plan your story visually",
                disabled=True,
            ),
            PopupMenuItem(
                icon=ft.Icon(all_icons.get('comic_preview', 'error'), ft.Colors.PRIMARY, size=20), content="Comic Preview", 
                #data="comic_preview", on_click=new_item_clicked, close_on_click=True,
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
                #on_click=handle_create_story,
            ),
            PopupMenuItem(
                "Open Story",
                ft.Icon(ft.CupertinoIcons.BOOK, ft.Colors.PRIMARY),
                #on_click=handle_open_story,
            ),
            PopupMenuItem(
                "Rename Story",
                ft.Icon(ft.Icons.EDIT_OUTLINED, ft.Colors.PRIMARY),
                #disabled=story is None,
                #on_click=handle_rename_story,
            ),
            PopupMenuItem(
                "Settings",
                ft.Icon(ft.Icons.SETTINGS_OUTLINED, ft.Colors.PRIMARY),
               
                #on_click=handle_settings_clicked,
            ),
            PopupMenuItem(
                "Delete Story", 
                ft.Icon(ft.Icons.DELETE_OUTLINED, ft.Colors.ERROR),
               
                #disabled=story is None,
                #on_click=handle_delete_story,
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
            #ft.IconButton(ft.Icons.CLOUD_OUTLINED, ft.Colors.ON_SURFACE),
            CloudButton(app, icon_color=ft.Colors.ON_SURFACE),
            settings_button
        ]
    )
    
    