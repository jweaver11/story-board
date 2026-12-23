''' Class for the WebView, allowing user to connect to external web content '''

import flet as ft
from models.views.story import Story
from models.widget import Widget, WidgetView, Sidebar
from styles.text_fields import TextField
import asyncio
import flet_webview as fwv
from flet_webview_all import FletWebviewAll
from dataclasses import dataclass

@ft.observable
@dataclass
class WebView(Widget):

    tag: str = "web_view"
    icon: str = "web_view"

    url: str = "https://www.google.com" # Current url in the web view

    

@ft.component
def WebViewView(web_view: WebView, story: Story):

    
            
    

    async def go_back():
        if wv.can_go_back():
            await wv.go_back()

    async def go_forward():
        if wv.can_go_forward():
            await wv.go_forward()

    def show_loading(e=None):
        progress_bar.visible = True
        progress_bar.update()
    def hide_loading(e=None):
        progress_bar.visible = False
        progress_bar.update()

    async def refresh(e=None):
        await wv.reload()

    def bookmark_url():
        # TODO: Store bookmarks for the app, not per wv
        # Give landing page in settings.
        return
        if bookmark in bookmarks:
            return
        web_view.page.show_dialog()

    # Set the states of the control buttons after an action
    def set_control_buttons():
        return

    async def go_to_url(e: ft.Event[ft.TextField]):
        url = e.control.value
        web_view.data['url'] = url
        wv.url = url
        
        wv.update()
        await wv.open_devtools()
        print("Loading url: ", url)

    back_button = ControlButton(ft.Icons.ARROW_BACK_OUTLINED, ft.Colors.PRIMARY, on_click=go_back)
    forward_button = ControlButton(ft.Icons.ARROW_FORWARD_OUTLINED, ft.Colors.PRIMARY, on_click=go_forward,)
    refresh_button = ControlButton(ft.Icons.REFRESH_OUTLINED, ft.Colors.PRIMARY, on_click=refresh,)
    bookmark_button = ControlButton(ft.Icons.BOOKMARK_ADD_OUTLINED, ft.Colors.PRIMARY, on_click=bookmark_url, )
    home_button = ControlButton(ft.Icons.HOME_OUTLINED, ft.Colors.PRIMARY, on_click=lambda e: go_to_url(ft.Event(control=search_bar, value="https://www.google.com")))
    set_home_button = ControlButton(ft.Icons.HOME_OUTLINED, ft.Colors.PRIMARY, on_click=lambda e: go_to_url(ft.Event(control=search_bar, value="https://www.google.com")))

    progress_bar = ft.ProgressBar(visible=False)

    
    search_bar = ft.TextField(
        value=web_view.data.get('url') or "https://www.google.com", 
        expand=True,
        suffix_icon=ft.Row([bookmark_button, set_home_button], spacing=0, tight=True),
        on_submit=go_to_url,
        prefix_icon=home_button,
    )
    
    bookmarks = ft.Row([])

    control_bar = ft.Row(
        spacing=0,
        controls=[
            back_button,
            forward_button,
            refresh_button,
            search_bar
        ],
        
    )
    
    wv = FletWebviewAll(
        url=web_view.data.get('url') or "https://www.google.com",
        expand=True,
        javascript_channels=["FletBridge"],
        on_permission_request=lambda e: print(e),
        ad_block_allowed_domains=["example.com"],   # never block here (subdomains too)
        ad_block_blocked_domains=["adserver.somedomain.com",],    # always block
        on_ad_blocked=lambda e: print("blocked", e.url, e.is_main_frame),
        on_page_started=show_loading,
        on_page_finished=hide_loading,
        on_progress=lambda e: print(f"{e.progress}%"),  # Any updates as its loading (usually 1)
        on_web_resource_error=lambda e: print(e.error_code, e.description),
        on_javascript_message=lambda e: print(e.channel_name, e.message_body),
        debugging_enabled=True, allow_webview_permissions=True,
        ad_block_enabled=False, javascript_mode=True
    )

    # Sidebars width
    sidebar_width, set_sidebar_width = ft.use_state(0)

    return WidgetView(
        content=ft.Row(
            expand=True,
            spacing=0,
            controls=[
                ft.Column(
                    expand=True, 
                    spacing=0,
                    controls=[
                        control_bar,
                        bookmarks,
                        wv,
                        progress_bar
                    ],
                ),
                Sidebar(web_view, story, width=sidebar_width),
            ]
        ),
        padding=10,
        bgcolor=ft.Colors.SURFACE,
        on_size_change=lambda e: set_sidebar_width(e.width/4),
        size_change_interval=50,
    )


@ft.control
class ControlButton(ft.IconButton):
    def __init__(web_view, *args, **kwargs):
        super().__init__(*args, **kwargs)
        web_view.style = ft.ButtonStyle(
            shape=ft.RoundedRectangleBorder(radius=6),
        )