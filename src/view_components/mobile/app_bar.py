import flet as ft
from models.views.story import Story
from contexts.contexts import AppContext, SettingsContext
from view_components.cloud_button import CloudButton
from styles.highlight_button import HighlightButton
import flet_shadcn_ui as shad
from contexts.settings import settings_dlg

@ft.component
def MobileBottomAppBar(story: Story):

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

    # Button to file browse our items
    items_button = ft.IconButton(
        ft.Icons.NOW_WIDGETS, 
        ft.Colors.PRIMARY, 
        style=ft.ButtonStyle(
            mouse_cursor=ft.MouseCursor.CLICK, 
            shape=ft.RoundedRectangleBorder(radius=6),
            overlay_color={ft.ControlState.HOVERED: ft.Colors.with_opacity(0.1, ft.Colors.ON_SURFACE)}
        ),
    )

    # Button to open settings dialog
    settings_button = HighlightButton(content=ft.Icon(ft.Icons.SETTINGS_OUTLINED, ft.Colors.PRIMARY), use_padding=True, on_tap=handle_settings_clicked)

    return ft.BottomAppBar(
        
        #title=story.data.get('title') if story else "StoryBoard",
        bgcolor=ft.Colors.BLACK,
        shape=ft.CircularRectangleNotchShape(),
        border_radius=ft.BorderRadius.only(top_left=8, top_right=8),
        padding=0,
        notch_margin=0,
        content=ft.Row(
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=30, 
            alignment=ft.Alignment.CENTER,
            controls=[
                #file_options,
                items_button,
                #ft.Container(expand=True),
                CloudButton(app),
                settings_button
            ]
        )
            
        
        #settings_button,   # Settings button
        
    )