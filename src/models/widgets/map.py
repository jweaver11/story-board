'''
The map class for all maps inside our story
Maps are widgets that have their own drawing canvas, background image, information display, and locations
'''

from models.mini_widgets.map_location import MapLocation, LOCATION_WIDTH, LOCATION_HEIGHT
from styles.colors import colors
from styles.text_styles import TextShadow
from flet_color_pickers import ColorPicker
import flet as ft
from collections import deque
from models.widget import Widget, Sidebar, WidgetView
from models.views.story import Story
from models.dataclasses.canvas_state import State
import flet.canvas as cv
import math
import json
import base64
from io import BytesIO
from PIL import Image
import asyncio
from styles.text_fields import TextField
import time
import uuid
import os
from PIL import Image, ImageColor
import flet_shadcn_ui as shad
from styles.text_styles import ContextMenuTextStyle
from contexts.constants import STACK_CUSHION
from dataclasses import dataclass, field
from utils.clamp import clamp_position
from styles.popovers import ColorPopover

MAP_WIDTH = 2000
MAP_HEIGHT = 1000

LABEL_WIDTH = 150
LABEL_HEIGHT = 40
LOCATION_WIDTH = 150

MINIMUM_SEGMENT_DISTANCE = 2
MAX_SHAPES_BEFORE_CAPTURE = 50
MAX_UNDO_LIST_TASKS = 30


@ft.observable
@dataclass
class Label:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    value: str = "Label"
    left: int = LABEL_WIDTH
    top: int = LABEL_HEIGHT

@ft.observable
@dataclass
class Location:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    title: str = "Location"
    color: str = "white"
    icon: str = "location_pin"    # Icon on the plotline
    icon_size: str = "small"  # Size of the icon on the plotline
    description: str = ""
    left: int = LOCATION_WIDTH
    top: int = LOCATION_HEIGHT.get('Small')

    thumbnail: str = ""      # Thumbnail image for this location, shown in sidebar and when hovering over the location on the map
    
    icon_size: str = "Small"                       # Size of our icon on the map. small=30, medium=65, large=100  
    map_id: str = ""                       # id of map we're connected too (if we're connected to one)

    def set_color(self, color: str):
        self.color = color

@ft.observable
@dataclass
class Map(Widget):

    tag: str = "map"

    # Map Background
    background_image: str = 'map_bg_fantasy_dark.png'    # Image path or src str of bg image. Used over coor
    background_color: str = None   
    visible_location: str = ""  # ID of the currently visible location in the sidebar

    labels: dict[Label] = field(default_factory=dict)
    locations: dict[MapLocation] = field(default_factory=dict)

    def __post_init__(self):
        self.labels = {
            label_id: Label(**label_data) if isinstance(label_data, dict) else label_data
            for label_id, label_data in self.labels.items()
        }
        self.locations = {
            location_id: Location(**location_data) if isinstance(location_data, dict) else location_data
            for location_id, location_data in self.locations.items()
        }

    # Create a new location
    def create_location(self, left: int, top: int):
        left = clamp_position(left, MAP_WIDTH, LOCATION_WIDTH + STACK_CUSHION)
        top = clamp_position(top, MAP_HEIGHT, LOCATION_HEIGHT.get('Small') + STACK_CUSHION)
        new_location = Location(left=left, top=top)
        self.locations[new_location.id] = new_location

    # Create a new label
    def create_label(self, left: int, top: int):
        left = clamp_position(left, MAP_WIDTH, LABEL_WIDTH + STACK_CUSHION)
        top = clamp_position(top, MAP_HEIGHT, LABEL_HEIGHT + STACK_CUSHION)
        new_label = Label(left=left, top=top)
        self.labels[new_label.id] = new_label

    def delete_label(self, label_id: str):
        if label_id in self.labels:
            del self.labels[label_id]

    def delete_location(self, location_id: str):
        if location_id in self.locations:
            del self.locations[location_id]

@ft.component
def LabelView(label: Label, delete_label: callable) -> ft.GestureDetector:

    print("LabelView")

    # Returns our options for our label
    def get_label_options() -> list[shad.MenuItem]:
        return [
            ft.Row([ft.Text(f"{label.value}", style=ContextMenuTextStyle())], alignment=ft.MainAxisAlignment.CENTER, margin=ft.Margin.only(bottom=4)),
            shad.MenuItem(        # Edit label text
                "Rename",
                leading=ft.Icon(ft.Icons.EDIT_OUTLINED, ft.Colors.WHITE, size=20),
                on_click=focus_label,
            ),
            shad.Separator(ft.Margin.symmetric(vertical=4)),
            shad.MenuItem(        # Delete label
                "Delete", 
                leading=ft.Icon(ft.Icons.DELETE_OUTLINE_OUTLINED, ft.Colors.ERROR, size=20),
                on_click=lambda: delete_label(label.id),
            )
        ]

    # Moves the node on the stack and updates the drawing that connects the edges
    async def move_label(e: ft.DragUpdateEvent):
        
        # Calculate
        new_left = left + e.local_delta.x
        new_top = top + e.local_delta.y

        # Clamp
        new_left = clamp_position(new_left, MAP_WIDTH, LABEL_WIDTH + STACK_CUSHION)
        new_top = clamp_position(new_top, MAP_HEIGHT, LABEL_HEIGHT + STACK_CUSHION)

        # Update
        set_left(new_left)
        set_top(new_top)

    async def focus_label(e=None):
        await label_ref.current.focus()

    def save_position(e=None):
        label.__setattr__('left', left)
        label.__setattr__('top', top)
        set_is_dragging(False)

    # State
    highlighting, set_highlighting = ft.use_state(False)
    is_dragging, set_is_dragging = ft.use_state(False)
    left, set_left = ft.use_state(label.left)
    top, set_top = ft.use_state(label.top)
    label_ref = ft.use_ref(ft.Ref(ft.TextField()))
    
    # Text field for editing our label
    label_tf = ft.TextField(
        label.value, 
        color=ft.Colors.WHITE, 
        text_style=ft.TextStyle(
            weight=ft.FontWeight.BOLD, 
            overflow=ft.TextOverflow.ELLIPSIS, 
            shadow=TextShadow(thickness=1)
        ),
        ref=label_ref,
        expand=True, 
        text_align=ft.TextAlign.CENTER,
        content_padding=ft.Padding.all(0),
        on_blur=lambda e: label.__setattr__('value', e.control.value), 
        dense=True,
        border=ft.OutlineInputBorder(side=ft.BorderSide(color=ft.Colors.TRANSPARENT), border_radius=4),
        multiline=True,
    )

    

    # Set our labels content
    return ft.GestureDetector(
        on_double_tap=focus_label,
        left=left,  # Give us our position
        top=top,
        width=LABEL_WIDTH, 
        animate_position=ft.Animation(200, ft.AnimationCurve.FAST_LINEAR_TO_SLOW_EASE_IN),
        on_enter=lambda: set_highlighting(True),
        on_exit=lambda: set_highlighting(False),
        on_pan_start=lambda: set_is_dragging(True),
        on_pan_update=move_label,
        on_pan_end=save_position,
        drag_interval=20,
        mouse_cursor=ft.MouseCursor.CLICK,
        offset=ft.Offset(-0.5, -0.5),
        content=shad.ContextMenu(
            ft.Container(
                content=label_tf, 
                ignore_interactions=True, # Block events so we can drag the label
                border_radius=4,
                shadow=ft.BoxShadow(4, 8, ft.Colors.with_opacity(0.25, ft.Colors.WHITE)) if highlighting or is_dragging else None
            ),
            get_label_options(),
        )
    )

# Build the map
@ft.component
def MapView(map: Map, story: Story) -> ft.Container:

    print("MapView")

    def get_new_item_options() -> list[ft.Control]:
    
        # Uploads an image and sets it as the background image for our map
        async def handle_set_bg_image(e: ft.Event[ft.MenuItemButton]):
            
            files = await ft.FilePicker().pick_files(allow_multiple=False, allowed_extensions=["jpg", "jpeg", "png", "webp", "jfif"])
            if files:

                file_path = files[0].path
                try:
                    import base64

                    with open(file_path, "rb") as image_file:
                        encoded_string = base64.b64encode(image_file.read()).decode('utf-8')
                        # Save to our data
                        map.background_image = f"{encoded_string}"
                        map.background_color = None

                except Exception:
                    pass

        # Set our built in options, or none, to set no background image
        def handle_set_built_in_image(e: ft.Event[ft.MenuItemButton]):
            map.background_image = e.control.data
            map.background_color = None

        def set_bg_color(e=None):

            def change_color(e: ft.Event[ft.Event]):
                nonlocal color
                color = e.data
            def save_and_close(e=None):
                nonlocal color
                map.background_image = None
                map.background_color = color
                ft.context.page.pop_dialog()

            close_popovers()
            
            color = map.background_color
            color_picker = ColorPicker(
                map.background_color,
                on_color_change=change_color, width=512, color_picker_width=152    # Fixed width of shad dialog
            )
            dlg = shad.Dialog(
                content=color_picker,
                title="Set Background to a Color",
                description="This will overwrite its current background image",
                actions=[
                    shad.Button("Cancel", on_click=lambda: ft.context.page.pop_dialog(), color=ft.Colors.ERROR, variant=shad.ButtonVariant.OUTLINE, size=shad.ButtonSize.SM),
                    shad.Button("Set", on_click=save_and_close, color=ft.Colors.PRIMARY, variant=shad.ButtonVariant.OUTLINE, size=shad.ButtonSize.SM),
                ], 
            )
            ft.context.page.show_dialog(dlg)
            

        def toggle_bg_popover(e=None):
            bg_popover.open = not bg_popover.open
            bg_popover.update()
        def close_popovers(e=None):
            bg_popover.open = False
            bg_popover.update()
            

        return [
            ft.Row([ft.Text(f"{map.title}", style=ContextMenuTextStyle())], alignment=ft.MainAxisAlignment.CENTER, margin=ft.Margin.only(bottom=4)),
            shad.MenuItem(
                leading=ft.Icon(ft.Icons.LOCATION_ON_OUTLINED, ft.Colors.PRIMARY, size=20), 
                content="New Location",
                on_click=lambda: map.create_location(left=new_item_position.current[0], top=new_item_position.current[1]), 
            ),
            shad.MenuItem(
                leading=ft.Icon(ft.Icons.TEXT_FIELDS_OUTLINED, ft.Colors.PRIMARY, size=20),
                content="New Label",
                on_click=lambda: map.create_label(left=new_item_position.current[0], top=new_item_position.current[1]), 
            ),
            shad.Separator(margin=ft.Margin.symmetric(vertical=4)),
            
            shad.MenuItem(
                leading=ft.Icon(ft.Icons.INFO_OUTLINE, ft.Colors.PRIMARY, size=20),
                content="Show Info",
                on_click=lambda: show_map_info(),
            ),
            shad.Separator(margin=ft.Margin.symmetric(vertical=4)),
            
            bg_popover := shad.Popover(
                shad.MenuItem(
                    content=ft.Row([ft.Text("Background"), ft.Icon(ft.Icons.ARROW_RIGHT, ft.Colors.OUTLINE, size=16)], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                    leading=ft.Icon(ft.Icons.IMAGE_OUTLINED, ft.Colors.PRIMARY, size=20),
                    on_click=toggle_bg_popover, close_on_click=False, 
                ),
                ft.Column([
                    ft.Row([ft.Text(f"Custom", style=ContextMenuTextStyle())], alignment=ft.MainAxisAlignment.CENTER, margin=ft.Margin.only(bottom=4)),
                    shad.MenuItem(      # Folders
                        leading=ft.Icon(ft.Icons.IMAGE_SEARCH_OUTLINED, ft.Colors.PRIMARY, size=20), content="Upload Image", 
                        tooltip="Upload an image to use as the background for this map",
                        on_click=handle_set_bg_image,
                    ),  
                    shad.MenuItem(
                        "Set Color", leading=ft.Icon(ft.Icons.COLOR_LENS_OUTLINED, ft.Colors.PRIMARY, size=20),
                        on_click=set_bg_color, 
                        tooltip="Set the map background to a color",
                        data="color",
                    ),
                    shad.Separator(margin=ft.Margin.symmetric(vertical=4)),
                    ft.Row([ft.Text(f"Built in", style=ContextMenuTextStyle())], alignment=ft.MainAxisAlignment.CENTER, margin=ft.Margin.only(bottom=4)),
                    shad.MenuItem(      # 1
                        "Dark Fantasy", leading=ft.Icon(ft.Icons.MAP_OUTLINED, ft.Colors.PRIMARY), 
                        data="map_bg_fantasy_dark.png", on_click=handle_set_built_in_image,
                    ), 
                    shad.MenuItem(      # 1
                        "Light Fantasy", leading=ft.Icon(ft.Icons.MAP_OUTLINED, ft.Colors.PRIMARY), 
                        data="map_bg_fantasy_light.png", on_click=handle_set_built_in_image,
                    ), 
                    shad.MenuItem(      # 2
                        "Sci-Fi", leading=ft.Icon(ft.Icons.MAP_OUTLINED, ft.Colors.PRIMARY), 
                        data="map_bg_scifi.png", on_click=handle_set_built_in_image,
                    ),
                    shad.MenuItem(      # 1
                        "Space", leading=ft.Icon(ft.Icons.MAP_OUTLINED, ft.Colors.PRIMARY), 
                        data="map_bg_space.jpg", on_click=handle_set_built_in_image,
                    ), 
                ], tight=True, width=150, spacing=0),
                on_dismiss=close_popovers
            ),
        ]

    # Hides our plot point if we're showing one in the sidebar and shows our plotlines sidebar info
    def show_map_info(e=None):
        map.visible_location = ""
        map.__setattr__("sidebar_visible", True)

    # Set the position for new items
    def set_position(e: ft.HoverEvent):
        new_item_position.current = (e.local_position.x, e.local_position.y)

    # State management
    new_item_position = ft.use_ref(None)

    background = ft.Container(           # Background container
        ignore_interactions=True,
        width=MAP_WIDTH + 4, height=MAP_HEIGHT + 4,
        image=ft.DecorationImage(       # Background image
            map.background_image,
            fit=ft.BoxFit.FILL
        )  if map.background_image else None,
        bgcolor=map.background_color,
        border=ft.Border.all(2, ft.Colors.OUTLINE_VARIANT)
    )

    # Stack to hold our labels
    label_stack = ft.Stack(
        [LabelView(label, map.delete_label) for label in map.labels.values()],
        width=MAP_WIDTH, height=MAP_HEIGHT,
    )

    # Stack to hold our locations
    location_stack = ft.Stack(
        #[MapLocation(map, data) for data in map.data.get('mini_widgets_data', {}).values()], 
        width=MAP_WIDTH,
        height=MAP_HEIGHT,
    )

    # Control setting coords and adding new items
    map_controller = ft.GestureDetector(
        expand=True,
        on_hover=set_position,
        drag_interval=20,
        hover_interval=5,
        width=MAP_WIDTH,
        height=MAP_HEIGHT,

        # Context menu for adding new items
        content=shad.ContextMenu(
            ft.Container(expand=True, ignore_interactions=True),
            items=get_new_item_options(),
        )
    )

    # Interactive viewer for our map
    iv = ft.InteractiveViewer(
        content=ft.Stack([
            background,
            map_controller,        # Gesture detector for our map
            location_stack,        # Stack with our map locations
            label_stack,           # Stack with our map labels
        ], alignment=ft.Alignment.CENTER),
        expand=3, 
        constrained=False,
        scale_factor=800, boundary_margin=1500,
        min_scale=0.01, max_scale=3.0,
    )


    # Add our settings button to the sidebar header, and build our body
    #sidebar_body_controls = map.create_sidebar_body_ctrls()  
    sidebar_body_controls = []
    

    ft.on_mounted(lambda: did_mount(map))
    # Sidebars width
    sidebar_width, set_sidebar_width = ft.use_state(0)
    
    # Set up our main conent
    return WidgetView(
        map,
        ft.Stack(
            expand=True, 
            alignment=ft.Alignment.CENTER_RIGHT,
            controls=[
                iv,
                Sidebar(
                    map, 
                    story,
                    sidebar_width,
                    body_ctrls=sidebar_body_controls
                )
            ]
        ),
        padding=0,
        on_size_change=lambda e: set_sidebar_width(e.width/4),
        size_change_interval=50,
    )

# Upon first creation, alert users how to add widgets to the stack
def did_mount(map: Map):
    if ft.context.page.route == "/tutorial":
        return
    if map.has_shown_new_widget_toast == False:
        ft.context.page.show_dialog(shad.Toast("Right click the map background to add new locations and labels.", duration=ft.Duration(seconds=8)))
        map.has_shown_new_widget_toast = True

#TODO: Add clamp to the other stack widgets