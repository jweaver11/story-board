import flet as ft
from models.views.story import Story
from contexts.contexts import AppContext, SettingsContext
from view_components.desktop.cloud_button import CloudButton
import flet_shadcn_ui as shad
from contexts.settings import settings_dlg


@ft.component
def NewItemButton(story):

    showing_sheet, set_showing_sheet = ft.use_state(False)
    ft.use_dialog(bottom_action_sheet(story, set_showing_sheet) if showing_sheet else None)

    return ft.IconButton(
        ft.Icons.ADD, 
        ft.Colors.ON_SURFACE,
        bgcolor=ft.Colors.PRIMARY_CONTAINER,
        on_click=lambda: set_showing_sheet(True)
    )

# Will activate cupertino bottom sheet
def bottom_action_sheet(story, set_showing_sheet: callable):
    return ft.BottomSheet(
        on_dismiss=lambda: set_showing_sheet(False),
        content=ft.Column(
            controls=[
                ft.Text("New Item"),
                # Add your new item controls here
            ]
        )
    )
     

@ft.component
def MobileMenuBar(story: Story):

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

    file_options = ft.PopupMenuButton(
        icon=ft.Icon(ft.Icons.MENU_OUTLINED, ft.Colors.ON_SURFACE),
        menu_padding=0,
        popup_animation_style=ft.AnimationStyle(
            ft.Duration(milliseconds=200),
            ft.Duration(milliseconds=200),
            ft.AnimationCurve.DECELERATE, 
            ft.AnimationCurve.DECELERATE
        ),
        items=[      # The options shown inside of our button
            ft.PopupMenuItem(
                "New Story",
                ft.Icon(ft.Icons.ADD_CIRCLE_OUTLINE_ROUNDED, ft.Colors.PRIMARY,),
                padding=10, 
                height=30,
                #on_click=handle_create_story,
            ),
            ft.PopupMenuItem(
                "Open Story",
                ft.Icon(ft.CupertinoIcons.BOOK, ft.Colors.PRIMARY),
                padding=10, 
                height=30,
                #on_click=handle_open_story,
            ),
            ft.PopupMenuItem(
                "Rename Story",
                ft.Icon(ft.Icons.EDIT_OUTLINED, ft.Colors.PRIMARY, ),
                padding=10, 
                height=30,
                #disabled=story is None,
                #on_click=handle_rename_story,
            ),
            ft.PopupMenuItem(
                "Settings",
                ft.Icon(ft.Icons.SETTINGS_OUTLINED, ft.Colors.PRIMARY),
                padding=10, 
                height=30,
                #on_click=handle_settings_clicked,
            ),
            ft.PopupMenuItem(
                "Delete Story", 
                ft.Icon(ft.Icons.DELETE_OUTLINED, ft.Colors.ERROR),
                padding=10, 
                height=30,
                #disabled=story is None,
                #on_click=handle_delete_story,
            ),
        ],
    )

    # Button to file browse our items
    items_button = ft.IconButton(
        ft.Icons.NOW_WIDGETS_OUTLINED, 
        ft.Colors.ON_SURFACE, 
        on_click=ft.context.page.show_drawer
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
    
    