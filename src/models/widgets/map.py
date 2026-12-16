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
from models.widget import Widget, Sidebar, WidgetView, Description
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
from styles.text_fields import SidebarTitleTextField
from styles.text_styles import ContextMenuTextStyle
from contexts.constants import STACK_CUSHION
from dataclasses import dataclass, field
from utils.clamp import clamp_position
from styles.popovers import ColorPopover, IconPopover, SizePopover
from styles.icons import all_icons, location_icons
from styles.tooltip import Tooltip
from styles.sidebar_notes import NotesColumn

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
    icon: str = "location_pin"    # Icon on the map
    icon_size: str = "Small"  # Size of the icon on the map
    description: str = ""
    left: int = LOCATION_WIDTH
    top: int = LOCATION_HEIGHT.get('Small')

    notes: list = field(default_factory=list)

    thumbnail: str = ""      # Thumbnail image for this location, shown in sidebar and when hovering over the location on the map
    map_id: str = ""                       # id of map we're connected too (if we're connected to one)

    def set_color(self, color: str):
        self.color = color
    def set_icon(self, icon: str):
        self.icon = icon
    def set_icon_size(self, icon_size: str):
        self.icon_size = icon_size

    def add_note(self, label: str=""):
        self.notes.append({'label': label, 'value': ''})

def save_note(self, idx: int, value: str):
    if len(self.notes) > idx:
        self.notes[idx]['value'] = value

def delete_note(self, idx: int):
    if len(self.notes) > idx:
        self.notes.pop(idx)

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
        new_left = clamp_position(new_left, MAP_WIDTH, LOCATION_WIDTH // 2 + STACK_CUSHION)
        new_top = clamp_position(new_top, MAP_HEIGHT, LOCATION_HEIGHT.get("Small", 30) // 2 + STACK_CUSHION)
        new_location = Location(left=left, top=top)
        self.locations[new_location.id] = new_location

    # Create a new label
    def create_label(self, left: int, top: int):
        new_left = clamp_position(new_left, MAP_WIDTH, LABEL_WIDTH // 2 + STACK_CUSHION)
        new_top = clamp_position(new_top, MAP_HEIGHT, LABEL_HEIGHT // 2 + STACK_CUSHION)
        new_label = Label(left=left, top=top)
        self.labels[new_label.id] = new_label

    def delete_label(self, label_id: str):
        if label_id in self.labels:
            del self.labels[label_id]

    def delete_location(self, location_id: str):
        if location_id in self.locations:
            del self.locations[location_id]

    def show_location(self, location_id: str):
        if location_id in self.locations:
            self.sidebar_visible = True
            self.visible_location = location_id

@ft.component
def LocationSidebarBody(location: Location) -> ft.Column:

    # Options when setting the image of a widget. Either upload, set a canvas, or clear image
    def set_mw_image_options() -> list[ft.Control]:
        
        # Called when clicking our upload image button 
        async def upload_image(e: ft.Event):

            files = await ft.FilePicker().pick_files(allow_multiple=False, allowed_extensions=["jpg", "jpeg", "png", "webp"])
            if files:

                file_path = files[0].path
                try:
                    import base64

                    with open(file_path, "rb") as image_file:
                        encoded_string = base64.b64encode(image_file.read()).decode('utf-8')
                        # Save to our data
                        location.thumbnail = f"{encoded_string}"
                except Exception:
                    pass

        # Build the options
        return [
            shad.MenuItem(
                leading=ft.Icon(ft.Icons.IMAGE_SEARCH_OUTLINED, ft.Colors.PRIMARY),
                content="Upload Image",
                on_click=upload_image,
            ),
            shad.Separator(ft.Margin.symmetric(vertical=4)),
            shad.MenuItem(
                leading=ft.Icon(ft.Icons.HIDE_IMAGE_OUTLINED, ft.Colors.ERROR),
                content="Clear Image",
                on_click=lambda: location.__setattr__("thumbnail", ""),
            )
        ]

    highlighting, set_highlighting = ft.use_state(False)
    sidebar_column_ref = ft.use_ref(ft.Ref(ft.Column()))

    set_image_preview_button = shad.ContextMenu(
        ft.GestureDetector(
            ft.Container(
                ft.Image(
                    src=location.thumbnail,
                    width=LOCATION_WIDTH,
                    height=LOCATION_WIDTH,
                    fit=ft.BoxFit.FILL,
                    gapless_playback=True,
                ) if location.thumbnail else ft.Icon(ft.Icons.IMAGE_OUTLINED, ft.Colors.PRIMARY, size=LOCATION_WIDTH * 0.66), 
                clip_behavior=ft.ClipBehavior.ANTI_ALIAS, 
                border_radius=6,
                bgcolor=ft.Colors.with_opacity(0.1, ft.Colors.ON_SURFACE) if highlighting else None,
                width=LOCATION_WIDTH,
                height=LOCATION_WIDTH,
                alignment=ft.Alignment.CENTER
            ), 
            on_enter=lambda: set_highlighting(True), 
            on_exit=lambda: set_highlighting(False), 
            mouse_cursor=ft.MouseCursor.CLICK, 
            drag_interval=20
        ), 
        set_mw_image_options(),
        open_on_tap=True,
        tooltip=Tooltip("Upload an Image for this location"),
    )
    return ft.Column(
        scroll=ft.ScrollMode.HIDDEN, 
        expand=True, 
        spacing=10, 
        ref=sidebar_column_ref,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        controls=[
            set_image_preview_button,
            NotesColumn(location, sidebar_column_ref)
        ], 
    )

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
        new_left = clamp_position(new_left, MAP_WIDTH, LABEL_WIDTH // 2 + STACK_CUSHION)
        new_top = clamp_position(new_top, MAP_HEIGHT, LABEL_HEIGHT // 2 + STACK_CUSHION)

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

@ft.component
def LocationView(location: Location, show_location: callable, delete_location: callable) -> ft.GestureDetector:
    """ Rebuilds our map control that holds our plot point and slider """

    print("LocationView")

    # Gets our menu options for the location
    def get_menu_options() -> list[ft.Control]:

        def toggle_size_popover(e: ft.Event[ft.MenuItemButton]):
            return
            size_popover.open = not size_popover.open
            size_popover.update()
        

        def close_popovers():
            return
            size_popover.open = False
            
            size_popover.update()
            
            
        return [
            ft.Row([ft.Text(f"{location.title}", style=ContextMenuTextStyle())], alignment=ft.MainAxisAlignment.CENTER, margin=ft.Margin.only(bottom=4)),
            shad.MenuItem(
                leading=ft.Icon(ft.Icons.INFO_OUTLINE, location.color, size=20),
                content="Show Info",
                on_click=lambda: show_location(location.id),
            ),
            shad.MenuItem(
                leading=ft.Icon(ft.Icons.EDIT_OUTLINED, location.color, size=20), 
                content="Rename", 
                on_click=focus_label, 
            ),
            shad.Separator(ft.Margin.symmetric(vertical=4)),
            ColorPopover(location, location.color, location.set_color),
            IconPopover(location, location.icon, location.color, location_icons, location.set_icon),
            SizePopover(location, location.color, location.set_icon_size),
            shad.Separator(ft.Margin.symmetric(vertical=4)),
            shad.MenuItem(
                on_click=lambda: delete_location(location.id),
                leading=ft.Icon(ft.Icons.DELETE_OUTLINE_ROUNDED, ft.Colors.ERROR, size=20),
                content="Delete",
            ),
        ]

    # Moves the node on the stack and updates the drawing that connects the edges
    async def move_location(e: ft.DragUpdateEvent):
        
        # Calculate
        new_left = left + e.local_delta.x
        new_top = top + e.local_delta.y

        new_left = clamp_position(new_left, MAP_WIDTH, LOCATION_WIDTH // 2 + STACK_CUSHION)
        new_top = clamp_position(new_top, MAP_HEIGHT, LOCATION_HEIGHT.get(location.icon_size, 30) // 2 + STACK_CUSHION)

        # Update
        set_left(new_left)
        set_top(new_top)

    async def focus_label(e=None):
        await label_ref.current.focus()

    def save_position(e=None):
        location.__setattr__('left', left)
        location.__setattr__('top', top)
        set_is_dragging(False)

    async def start_hovering(e=None):
        set_highlighting(True)
        hovering.current = True
        await asyncio.sleep(1)
        if hovering.current:
            if location.thumbnail:  # Don't show if we don't have a preview
                set_show_thumbnail(True)

    def stop_hovering(e=None):
        set_highlighting(False)
        hovering.current = False
        
        set_show_thumbnail(False)

    async def toggle_thumbnail(e=None):
        set_show_thumbnail(not show_thumbnail)
    
    # State
    left, set_left = ft.use_state(location.left)
    top, set_top = ft.use_state(location.top)
    highlighting, set_highlighting = ft.use_state(False)
    is_dragging, set_is_dragging = ft.use_state(False)
    label_ref = ft.use_ref(ft.Ref(ft.TextField()))

    # For showing the thumbnail
    show_thumbnail, set_show_thumbnail = ft.use_state(False)
    hovering = ft.use_ref(False)
    
    # Create our label above our icon in our content
    map_label_tf = ft.TextField(
        location.title, 
        color=ft.Colors.WHITE, 
        text_style=ft.TextStyle(
            weight=ft.FontWeight.BOLD, 
            overflow=ft.TextOverflow.ELLIPSIS, 
            shadow=TextShadow(thickness=1),
        ),
        width=LOCATION_WIDTH, 
        ref=label_ref,
        text_align=ft.TextAlign.CENTER,
        content_padding=ft.Padding.all(0),
        on_change=lambda e: location.__setattr__('title', e.control.value), 
        dense=True, 
        border=ft.OutlineInputBorder(side=ft.BorderSide(color=ft.Colors.TRANSPARENT), border_radius=4),
        multiline=True,
    )

    # Create our icon with the right color and size
    icon = ft.Icon(
        all_icons.get(location.icon, ft.Icons.LOCATION_PIN), location.color, expand=False, 
        size=LOCATION_HEIGHT.get(location.icon_size, 30),
        animate_size=ft.Animation(200, ft.AnimationCurve.FAST_LINEAR_TO_SLOW_EASE_IN),
    )

    # Offset for the thumbnail so we stay on the stack
    x_offset = -1 if left > MAP_WIDTH - LOCATION_WIDTH * 2 else 1
    y_offset = -0.5 if top > LOCATION_HEIGHT.get(location.icon_size) + LABEL_HEIGHT * 2 + 20 else 0.5

    # Create the thumbnail for this location
    thumbnail = ft.Image(
        location.thumbnail if location.thumbnail else "",
        height=LOCATION_WIDTH, 
        width=LOCATION_WIDTH,
        offset=ft.Offset(x_offset, y_offset),
        gapless_playback=True,
        visible=show_thumbnail,
    )

    # Set our content in a column with label on top
    return shad.ContextMenu(
        items=get_menu_options(),
        animate_position=ft.Animation(250, ft.AnimationCurve.FAST_LINEAR_TO_SLOW_EASE_IN),
        width=LOCATION_WIDTH,
        left=left,
        top=top,
        offset=ft.Offset(-0.5, -0.5),
        content=ft.Stack(
            clip_behavior=ft.ClipBehavior.NONE,
            alignment=ft.Alignment.CENTER,
            controls=[
                thumbnail,
                ft.Column(
                    tight=True, 
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER, 
                    spacing=0,
                    controls=[
                    ft.GestureDetector(     # Allows us to drag from our tf and still use it by focusing it
                        ft.Container(map_label_tf, ignore_interactions=True, border_radius=4),
                        on_pan_start=lambda: set_is_dragging(True),
                        on_pan_update=move_location, 
                        on_pan_end=save_position,
                        on_double_tap=focus_label,
                        #on_tap=lambda: show_location(location.id), # Works but is slow
                        on_enter=start_hovering, 
                        on_exit=stop_hovering,
                        mouse_cursor=ft.MouseCursor.CLICK,
                        drag_interval=20,
                    ),
                    ft.GestureDetector(     # GD that holds our icon and allows us to drag
                        ft.Container(
                            icon, 
                            shape=ft.BoxShape.CIRCLE,
                            shadow=ft.BoxShadow(5, 20, ft.Colors.with_opacity(0.5, location.color)) if highlighting or is_dragging else None
                        ),    # Stick in container so we can apply shadows
                        mouse_cursor=ft.MouseCursor.CLICK,
                        on_enter=start_hovering, 
                        on_exit=stop_hovering,
                        on_pan_start=lambda: set_is_dragging(True),
                        on_pan_update=move_location, 
                        on_pan_end=save_position,
                        drag_interval=20, 
                        expand=False,
                        on_double_tap=focus_label,
                        #on_tap=lambda: show_location(location.id)
                    ),
                    
                ]
            )
        ]),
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

    # Hides our plot point if we're showing one in the sidebar and shows our maps sidebar info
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
        [LocationView(location, map.show_location, map.delete_location) for location in map.locations.values()], 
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

    # Lazy build our sidebar controls if we are showing a plot point in the sidebar or not
    sidebar_body_ctrls = [] if not map.visible_location else []  # Normal map sidebar
    header = ft.Row([SidebarTitleTextField(
        value=map.locations.get(map.visible_location).title,
        on_blur=lambda e: map.locations.get(map.visible_location).__setattr__('title', e.control.value)
    )]) if map.visible_location else None
    body = LocationSidebarBody(map.locations.get(map.visible_location)) if map.visible_location else None  # Plot point sidebar
    footer = ft.Row([Description(map.locations.get(map.visible_location))]) if map.visible_location else None
    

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
                    body_ctrls=sidebar_body_ctrls,
                    header=header,
                    body=body,
                    footer=footer,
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
