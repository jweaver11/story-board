''' Webview widget allows for displaying a browser inside the workspace on mac and mobile, or opening the tab externally on windows and linux '''

import flet as ft
from models.views.story import Story
from models.widget import Widget, WidgetView
import flet_webview as fwv
from dataclasses import dataclass
from utils.google_drive import widget_open_url
from contexts.contexts import SettingsContext


INVERT_COLORS_JS = '''
(function() {
    if (document.getElementById('flet-dark')) return;

    var s = document.createElement('style');
    s.id = 'flet-dark';
    s.textContent = `
        html {
            background: #fff !important;
            filter: invert(100%) hue-rotate(180deg) !important;
        }
        img, video, picture {
            filter: invert(100%) hue-rotate(180deg) !important;
        }
    `;
    (document.head || document.documentElement).appendChild(s);
})();
'''


@ft.observable
@dataclass
class WebView(Widget):

    tag: str = "web_view"
    icon: str = "web_view"

    url: str = "https://www.google.com"     # Current url in the web view
    drive_file_id: str = ""     # If we're a google doc, this stores the file ID, and we ALWAYS open it instead
    

# The view for the webview in the workspace. This is NEVER called on windows or linux, so no need to handle checks
@ft.component
def WebViewView(web_view: WebView, story: Story):

    def normalize_web_url(value: str) -> str:
        url = value.strip()
        if url and not url.lower().startswith(("http://", "https://")):
            return f"https://{url}"
        return url
    
    def handle_focus(e: ft.Event[ft.TextField]):
        set_selection(ft.TextSelection(base_offset=0, extent_offset=len(e.control.value)))

    # Go to last visited page in the web view
    async def go_back():
        if await wv_ref.current.can_go_back():
            await wv_ref.current.go_back()
            await update_state()

    # Go to next page in the web view
    async def go_forward():
        if await wv_ref.current.can_go_forward():
            await wv_ref.current.go_forward()
            await update_state()

    # Refresh the current page in the web view
    async def refresh(e=None):
        await wv_ref.current.reload()

    async def page_loaded(e=None):
        set_is_loading(False)
        await update_state()

        # For docs, add a dark mode to the google doc view
        if ft.context.page.theme_mode == "dark" and web_view.tag == "google_doc":
            await wv_ref.current.run_javascript(INVERT_COLORS_JS)
        else:
            print("Not applying dark mode to web view")
        

    # Set the states of the control buttons after an action
    async def update_state(e=None):
        # Update URL State
        current_url = await wv_ref.current.get_current_url()
        if current_url:
            set_url(current_url)
            web_view.url = current_url

        # Update buttons state
        if await wv_ref.current.can_go_back():
            set_can_go_back(True)
        else:
            set_can_go_back(False)
        if await wv_ref.current.can_go_forward():
            set_can_go_forward(True)
        else:
            set_can_go_forward(False)
        
        
    async def go_to_url(e: ft.Event[ft.Control]):
        if isinstance(e.control, ft.TextField):
            new_url = e.control.value
        else:
            new_url = e.control.data
        new_url = normalize_web_url(new_url or "")
        if not new_url:
            return
        set_url(new_url)
        await wv_ref.current.load_request(new_url)
        
        web_view.url = new_url

    async def go_home(e=None):
        await wv_ref.current.load_request(widget_open_url(web_view) if web_view.tag == "google_doc" else "https://www.google.com")

    # State
    is_loading, set_is_loading = ft.use_state(False)
    url, set_url = ft.use_state(widget_open_url(web_view))
    can_go_back, set_can_go_back = ft.use_state(False)
    can_go_forward, set_can_go_forward = ft.use_state(False)
    wv_ref = ft.use_ref(ft.Ref(fwv.WebView()))
    progress, set_progress = ft.use_state(0)
    selection, set_selection = ft.use_state(None)
    

    # Control buttons for the web view
    back_button = ControlButton(ft.Icons.ARROW_BACK_OUTLINED, ft.Colors.PRIMARY if can_go_back else ft.Colors.OUTLINE, on_click=go_back, disabled=not can_go_back)
    forward_button = ControlButton(ft.Icons.ARROW_FORWARD_OUTLINED, ft.Colors.PRIMARY if can_go_forward else ft.Colors.OUTLINE, on_click=go_forward, disabled=not can_go_forward)

    # Refresh and bookmark buttons
    refresh_button = ControlButton(ft.Icons.REFRESH_OUTLINED, ft.Colors.PRIMARY, on_click=refresh)
    home_button = ControlButton(ft.Icons.HOME_OUTLINED, ft.Colors.PRIMARY, on_click=go_home)

    # Search bar for new url
    search_bar = ft.TextField(
        value=url, 
        expand=True,
        on_submit=go_to_url,
        on_focus=handle_focus,
        on_blur=lambda: set_selection(None),
        selection=selection,
        border=ft.OutlineInputBorder(side=ft.BorderSide(color=ft.Colors.TRANSPARENT), border_radius=4),
        dense=True,
        
    )

    # Progress loading bar when loading pages
    loading_bar = ft.ProgressBar(visible=is_loading, value=progress)

    # Control bar above the web view
    control_bar = ft.Row(
        spacing=0,
        visible=web_view.tag != "google_doc",       # Hide for google docs
        controls=[
            back_button,
            forward_button,
            refresh_button,
            home_button,
            search_bar,
        ],
    )

    # The actual web view
    wv = fwv.WebView(
        url=url,
        ref=wv_ref,
        expand=True,
        on_page_started=lambda: set_is_loading(True),
        on_page_ended=page_loaded,
        on_url_change=update_state,
        on_progress=lambda e: set_progress(e.data),
        #on_web_resource_error=lambda e: print(f"Web resource error: {e}"),
    )


    return WidgetView(
        content=ft.Column(
            expand=True, 
            spacing=0,
            controls=[
                control_bar,
                loading_bar,
                wv
            ],
        ),
        padding=0,
        bgcolor=ft.Colors.SURFACE,
        key=f"web_view_{web_view.id}"
    )


@ft.control
class ControlButton(ft.Container):
    def __init__(self, icon: ft.Icon, color: ft.Colors = ft.Colors.PRIMARY, on_click=None, disabled=False):
        super().__init__(
            content=ft.Icon(icon, color=color),
            on_click=on_click,
            disabled=disabled,
            ink=True,
            border_radius=6,
            padding=4
        )

        