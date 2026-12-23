'''
UI model for our active rail, which is stored at app.active_story.active_rail
Keeps consistent styling and width between different workspace rails, 
And gives us the correct rail on startup based on selected workspace
'''

import flet as ft
from contexts.contexts import AppContext, SettingsContext, StoryContext
from models.views.story import Story
from utils.load_directory import load_directory_controls
from utils.new_canvas import new_canvas_alert_dlg
import os
import flet_shadcn_ui as shad
import asyncio
from styles.tooltip import Tooltip
from styles.icons import all_icons
from styles.text_styles import context_menu_text
from styles.highlight_button import HighlightButton
from contexts.constants import CONTEXT_MENU_MAX_HEIGHT

RAIL_RESIZER_WIDTH = 8

# Class is created in main on program startup
@ft.component
def TreeViewRail(visible: bool=True, rail_width: int=None):

    #print("TreeViewRail")

    app = ft.use_context(AppContext)
    settings = ft.use_context(SettingsContext)
    story: Story = ft.use_context(StoryContext)
    page = ft.context.page
    
    
    # Called when a widget is dragged and dropped into this directory
    async def accept_drag(e: ft.DragTargetEvent):
        ''' Accepts a rail file or folder to move into the base content directory '''

        draggable = e.page.get_control(e.src_id)
        identifier = draggable.data
        set_highlighting_rail(False)

        # Moving widgets
        if identifier in story.widgets:
            await story.move_widget(identifier, story.get_content_directory_path())
            return

        # Otherwise it must be a folder
        if identifier in story.folders:
            try:
                await story.move_folder(identifier, story.get_content_directory_path())
            except (OSError, ValueError) as ex:
                page.show_dialog(shad.Toast(f"Could not move folder: {ex}", variant=shad.ToastVariant.DESTRUCTIVE))


    # Called when new category button or menu option is clicked
    async def new_item_clicked(e: ft.Event[ft.Control]):
        ''' Handles setting our textfield for new category creation '''

        # Set the tag, and show our textfield
        tag = str(e.control.data)
        
        # Canvas get their own dialog
        if tag == "canvas":
            page.show_dialog(new_canvas_alert_dlg(page, story))
            return

        # Make sure we're authed if its a Google Doc
        elif tag == "google_doc":
            if not app.is_cloud_authed():
                page.show_dialog(shad.Toast("Connect to Google Drive to create a new Google Doc", variant=shad.ToastVariant.DESTRUCTIVE))
                return
            
        # Otherwise, set our state variables
        set_new_item_tag(tag)
        set_new_item_visible(True)
        set_new_item_hint(tag.capitalize().replace("_", " ") + " Name")

        # Open the textfield early since we have to wait for async close menu
        #await directory_view.scroll_to(offset=0, duration=200)
        #await asyncio.sleep(0.05)

        await new_item_tf.focus()
        
        

    # Called when clicking off the textfield and after submission
    def reset_new_item_state(e=None):
        set_new_item_visible(False)
        set_new_item_hint("")
        set_new_item_tag("")
        set_new_item_value("")


    # Called whenever we submit a new item (Chapter, note, category, etc.) via enter key
    async def submit_item(e=None):
        ''' Sets our state to submitting, and creates new item if unique. Father is either Plotline or arc for creating mini widgets '''

        # Grab our title from the textfield
        title = new_item_tf.value or ""

        # Protect against empty titles. They break things
        if title is None or title.strip() == "":
            return
        
        tag = new_item_tf.data
            
        if tag == "folder":
            await story.create_folder(name=title, color=settings.default_folder_color)
        else:
            kwargs = settings.widgets.get(tag, {})
            await story.create_widget(title, tag, **kwargs)

    async def change_sort_method(e: ft.Event[ft.MenuItemButton]):
        sort_method = e.control.data
        settings.__setattr__('rail_sort_method', sort_method)

    def new_item_options() -> list[ft.Control]:

        return [
            context_menu_text("Widgets"),    # Widgets label
            shad.MenuItem(
                leading=ft.Icon(ft.Icons.FOLDER_OUTLINED, ft.Colors.PRIMARY, size=20),
                content="Folder",
                data="folder", 
                on_click=new_item_clicked,
            )
        ] + [   # All our non-template widgets
            shad.MenuItem(
                leading=ft.Icon(all_icons.get(widget_data.get('icon', 'error'), 'error'), ft.Colors.PRIMARY, size=20),
                content=str(widget_name).replace('_', ' ').title(),
                data=widget_name, 
                on_click=new_item_clicked,
                trailing=ft.Icon(   # Show disabled tooltip for web views on Windows or Linux
                    ft.Icons.ERROR_OUTLINE_OUTLINED, 
                    ft.Colors.OUTLINE, 
                    16, 
                    tooltip=Tooltip("Web View is not supported on Windows or Linux")
                ) if widget_name == "web_view" and (app.is_windows or app.is_linux) else None,
                # Web view doesnt work on windows or mac
                disabled=widget_name == "web_view" and (app.is_windows or app.is_linux),
            )
            for widget_name, widget_data in settings.widgets.items() if not widget_data.get('sections')
        ] + [
            shad.Separator(margin=ft.Margin.symmetric(vertical=4)),
            context_menu_text("Templates")  # Templates label
        ] + [       # All template widgets
            shad.MenuItem(
                leading=ft.Icon(all_icons.get(widget_data.get('icon', 'error'), 'error'), ft.Colors.PRIMARY, size=20),
                content=str(widget_name).replace('_', ' ').title(),
                data=widget_name, 
                on_click=new_item_clicked,
            )
            for widget_name, widget_data in settings.widgets.items() if widget_data.get('sections')
        ] + [   # Coming Soon section
            shad.Separator(margin=ft.Margin.symmetric(vertical=4)),
            context_menu_text("Coming Soon"),
            shad.MenuItem(
                content="Canvas",
                leading=ft.Icon(all_icons.get('canvas', 'error'), ft.Colors.PRIMARY, size=20),
                data="canvas", on_click=new_item_clicked, close_on_click=True,
                tooltip="Create a new Canvas for sketching, drawing, or visual note taking",
                disabled=True, 
            ),
            shad.MenuItem(
                content="Canvas Board",
                leading=ft.Icon(all_icons.get('canvas_board', 'error'), ft.Colors.PRIMARY, size=20), 
                data="canvas_board", on_click=new_item_clicked, close_on_click=True,
                tooltip="Create a new Canvas Board to organize your panels and plan your story visually",
                disabled=True,
            ),
            shad.MenuItem(
                leading=ft.Icon(all_icons.get('comic_preview', 'error'), ft.Colors.PRIMARY, size=20), content="Comic Preview", 
                data="comic_preview", on_click=new_item_clicked, close_on_click=True,
                tooltip="Preview the panels in your story as a comic strip",
                disabled=True, 
            ),
        ]


    def sort_options() -> list[ft.Control]:
        return [
            context_menu_text("Sort"),
            shad.MenuItem(
                leading=ft.Icon(ft.Icons.SORT_BY_ALPHA_OUTLINED, ft.Colors.PRIMARY, size=20), content="Alphabetical", 
                trailing="Desc",
                on_click=change_sort_method, close_on_click=True, data="alphabetical", 
            ),  
            shad.MenuItem(
                leading=ft.Icon(ft.Icons.SORT_BY_ALPHA_OUTLINED, ft.Colors.PRIMARY, size=20), content="Alphabetical", 
                trailing="Asc",
                on_click=change_sort_method, close_on_click=True, data="alphabetical_reversed", 
            ),  
            shad.Separator(margin=ft.Margin.symmetric(vertical=4)),
            shad.MenuItem(
                leading=ft.Icon(ft.Icons.COLOR_LENS_OUTLINED, ft.Colors.PRIMARY, size=20), content="Color", 
                trailing="Desc",
                on_click=change_sort_method, close_on_click=True, data="color",
            ),
            shad.MenuItem(
                leading=ft.Icon(ft.Icons.COLOR_LENS_OUTLINED, ft.Colors.PRIMARY, size=20), content="Color", 
                trailing="Asc",
                on_click=change_sort_method, close_on_click=True, data="color_reversed",
            ),
            shad.Separator(margin=ft.Margin.symmetric(vertical=4)),
            shad.MenuItem(
                leading=ft.Icon(ft.Icons.UPDATE_OUTLINED, ft.Colors.PRIMARY, size=20), content="Creation Date", 
                trailing="Desc",
                on_click=change_sort_method, close_on_click=True, data="creation_date",
            ),
            shad.MenuItem(
                leading=ft.Icon(ft.Icons.UPDATE_OUTLINED, ft.Colors.PRIMARY, size=20), content="Creation Date", 
                trailing="Asc",
                on_click=change_sort_method, close_on_click=True, data="creation_date_reversed",
            ),
        ]

    highlighting_rail, set_highlighting_rail = ft.use_state(False)

    header = ft.Row(
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
        alignment=ft.MainAxisAlignment.CENTER, spacing=20,
        controls=[
            shad.ContextMenu(
                HighlightButton(content=ft.Icon(ft.Icons.ADD_CIRCLE_OUTLINE_OUTLINED, ft.Colors.PRIMARY), use_padding=True, padding=6),
                open_on_tap=True,
                items=[
                    ft.Column(
                        controls=new_item_options(),
                        spacing=0,
                        height=min(ft.context.page.height * 0.87, CONTEXT_MENU_MAX_HEIGHT),
                        scroll=ft.ScrollMode.HIDDEN,
                        tight=True,
                    ),
                ]
            ),
            shad.ContextMenu(
                HighlightButton(content=ft.Icon(ft.Icons.SORT_OUTLINED, ft.Colors.PRIMARY), use_padding=True, padding=6),
                open_on_tap=True,
                items=sort_options(),
            ),
        ]
    )

    new_item_visible, set_new_item_visible = ft.use_state(False)
    new_item_tag, set_new_item_tag = ft.use_state("")
    new_item_value, set_new_item_value = ft.use_state("")
    new_item_hint, set_new_item_hint = ft.use_state("")

    is_resizing, set_is_resizing = ft.use_state(False)


    # Textfield for creating new folders and widgets
    new_item_tf = ft.TextField(     
        value=new_item_value,
        hint_text=new_item_hint, 
        data=new_item_tag,                 # Hint text and data tag for logic  
        visible=new_item_visible,                      
        autofocus=True, dense=True,    
        bgcolor=ft.Colors.TRANSPARENT,             
        capitalization=ft.TextCapitalization.SENTENCES,     # Capitalize sentences for names                          
        text_style=ft.TextStyle(
            size=14,
            color=ft.Colors.ON_SURFACE,
            weight=ft.FontWeight.BOLD,
        ),                         # Text style for consistency
        on_blur=reset_new_item_state,                      # Called when clicking off the textfield and after submitting
        on_submit=submit_item,                         # Called when enter is pressed and textfield is focused
        suffix_icon=ft.IconButton(
            ft.Icons.ADD_OUTLINED, ft.Colors.PRIMARY,
            on_click=submit_item,
            mouse_cursor="click",
        ),
        margin=ft.Margin.only(left=10, right=10, top=6),
    )

    rail_item_ctrls = ft.use_memo(
        lambda: load_directory_controls(
            sort_method=settings.rail_sort_method,
            story=story,
            directory=story.get_content_directory_path(),
            in_base_directory=True,
            settings=settings,
        ),
        dependencies=[settings.rail_sort_method, story.widgets, story.folders]
    )

    directory_view = ft.ListView(
        scroll=ft.ScrollMode.HIDDEN,
        spacing=0, 
        expand=True,
        controls=[new_item_tf] + rail_item_ctrls
    )


    # Container for highlighting the rail when we would accept a dragged widget 
    highlight_container = ft.Container(
        border_radius=6, 
        expand=True,
        bgcolor=ft.Colors.with_opacity(0.1, ft.Colors.ON_SURFACE) if highlighting_rail else None,
        content=ft.DragTarget(      # Accept the dragged widgets
            content=directory_view,     # Our content is the content we built above
            group="widgets", 
            on_will_accept=lambda: set_highlighting_rail(True), 
            on_leave=lambda: set_highlighting_rail(False),
            on_accept=accept_drag,
            expand=True
        ),
    )


    # Called when resizing the active rail by dragging the resizer
    def resize_tree_view_rail(e: ft.DragUpdateEvent):
        ''' Responsible for altering the width of the active rail '''
        
        # Grab the new rail width value
        new_width = rail_width + int(e.local_delta.x)

        # Clamp width
        if new_width <= 120:
            new_width = 120
        elif new_width > ft.context.page.width / 2:
            new_width = ft.context.page.width / 2

        # Set the new value
        set_rail_width(new_width)

    def set_size(e=None):
        settings.__setattr__('tree_view_rail_width', rail_width)
        set_is_resizing(False)

    rail_width, set_rail_width = ft.use_state(rail_width if rail_width is not None else settings.tree_view_rail_width)

    # The actual resizer for the active rail (gesture detector)
    tree_view_rail_resizer = ft.GestureDetector(
        content=ft.Column(width=RAIL_RESIZER_WIDTH),
        mouse_cursor=ft.MouseCursor.RESIZE_LEFT_RIGHT,  # Show horizontal resize cursor when hovering over the resizer
        on_pan_start=lambda: set_is_resizing(True),
        on_pan_update=resize_tree_view_rail, # Resize the active rail as app is dragging
        on_pan_end=set_size,  # Save the resize when app is done dragging
        drag_interval=40,
        width=RAIL_RESIZER_WIDTH,
        visible=not ft.context.page.platform.is_mobile()
    )

    # The container that is our tree view size with styling
    rail_container = ft.Container(
        alignment=ft.Alignment.TOP_CENTER,
        padding=ft.Padding.only(top=10, bottom=10),
        width=rail_width,
        animate_size=ft.Animation(500, ft.AnimationCurve.FAST_LINEAR_TO_SLOW_EASE_IN),
        animate=ft.Animation(500, ft.AnimationCurve.FAST_LINEAR_TO_SLOW_EASE_IN),
        bgcolor=ft.Colors.SURFACE,
        clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
        visible=not ft.context.page.platform.is_mobile(),
        border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
        border_radius=6,
        margin=ft.Margin.only(left=6, bottom=6),
        ignore_interactions=is_resizing,
        content=ft.Column(
            expand=True, spacing=0,
            controls=[
                header, 
                ft.Divider(thickness=2, leading_indent=8),
                highlight_container,
            ],
        )
    )

    # Set our content
    return ft.Row(
        spacing=0,
        tight=True,
        visible=visible,
        controls=[
            rail_container,
            tree_view_rail_resizer
        ]
    )
    