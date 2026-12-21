import flet as ft
from models.views.story import Story
from contexts.contexts import AppContext, SettingsContext
from view_components.cloud_button import CloudButton
from styles.highlight_button import HighlightButton
import flet_shadcn_ui as shad
from contexts.settings import settings_dlg

@ft.component
def NewItemButton(story):

    # Will activate cupertino bottom sheet

    return ft.IconButton(
        ft.Icons.ADD, 
        ft.Colors.ON_SURFACE,
        bgcolor=ft.Colors.PRIMARY_CONTAINER,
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

    file_options = ft.IconButton(ft.Icons.MENU_OUTLINED, ft.Colors.ON_SURFACE)

    # Button to file browse our items
    items_button = ft.IconButton(
        ft.Icons.NOW_WIDGETS_OUTLINED, 
        ft.Colors.ON_SURFACE, 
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
                    
    