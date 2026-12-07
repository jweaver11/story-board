'''
Class for marking any point of interest (location) on a map
'''

import flet as ft
from models.mini_widget import MiniWidget
from models.widget import Widget
import math
from styles.text_styles import text_style
import flet.canvas as cv 
from styles.icons import location_icons, add_all_icons, all_icons
from styles.text_fields import TextField
import time
import asyncio
from styles.colors import colors
from styles.text_styles import TextShadow
from styles.snack_bar import SnackBar
import flet_shadcn_ui as shad
from styles.text_styles import ContextMenuTextStyle
from contexts.constants import STACK_CUSHION

LOCATION_WIDTH = 150

LOCATION_HEIGHT = {
    'Small': 30,
    'Medium': 65,
    'Large': 100,
    'Beefy': LOCATION_WIDTH
}

# Locations that appear on our map
class MapLocation(MiniWidget):

    # Constructor. Requires title, widget widget, page reference, and optional data dictionary
    def __init__(
        self, 
        widget: Widget, 
        data: dict = {},
        is_new: bool=False
    ):

        # Parent constructor
        super().__init__(widget=widget, data=data, is_new=is_new) 

        # If we're new, give default values for our data 
        if self.is_new:
            self.data.update({ 
                'tag': "location",            # Tag to identify what type of object this is

                'icon': "location_pin",                 # Which icon to use for this location
                'thumbnail': "",                     # If we have a custom image for this location. Shown in sidebar and when hovering over the location on the map

                'label_color': "#FFFFFF",                # Color of the label text on the map, default white
                'icon_size': "Small",                       # Size of our icon on the map. small=30, medium=65, large=100  
                'map_id': "",                       # id of map we're connected too (if we're connected to one)
                'text_outline_thickness': 1,              # Thickness of the outline around our text label on the map

                # Notesrmation for our notesrmation display
                'notes': [
                    {'label': 'Type', 'value': ""},
                    {'label': 'Lore', 'value': ""},
                    {'label': 'Weather', 'value': ""},
                    {'label': 'Environment', 'value': ""}
                ]
            })

        # UI elements
        self.map_label: ft.Text     # Label above our icon/image on the map
        self.snapshot: ft.Image     # Snapshot that appears on the stack 
        self.hover_timer: float = 0.0    # Timer for how long we've been hovering over our location, used to show our snapshot after a delay
        self._hover_task: asyncio.Task = None
        self.image_preview: ft.Image
        self.set_image_preview_button: ft.GestureDetector
        
       
    # Moves our location on the map
    def move_location(self, e: ft.DragUpdateEvent):
        ''' Changes our x position on the slider, and saves it to our data dictionary, but not to our file yet '''
        # Update our position
        self.left += e.local_delta.x
        self.top += e.local_delta.y

        # Clamp 
        if self.left < STACK_CUSHION:
            self.left = STACK_CUSHION
        elif self.left > self.widget.map_width - LOCATION_WIDTH - STACK_CUSHION:
            self.left = self.widget.map_width - LOCATION_WIDTH - STACK_CUSHION
        if self.top < STACK_CUSHION:
            self.top = STACK_CUSHION
        elif self.top > self.widget.map_height - LOCATION_HEIGHT.get(self.data.get('icon_size', 'Small'), 30) - STACK_CUSHION: 
            self.top = self.widget.map_height - LOCATION_HEIGHT.get(self.data.get('icon_size', 'Small'), 30) - STACK_CUSHION
        self.update()

    

    # Called when hovering over our plot point to show the slider
    def highlight(self, e=None):
        ''' Shows our slider and hides our map_marker. Makes sure all other sliders are hidden '''
        #self.map_label_tf.parent.shadow = ft.BoxShadow(4, 8, ft.Colors.with_opacity(0.25, self.data.get('color'))) 
        self.icon.parent.shadow = ft.BoxShadow(5, 20, ft.Colors.with_opacity(0.5, self.data.get('color')))
        self.update()
        if self._hover_task:
            self._hover_task.cancel()
        self._hover_task = asyncio.create_task(self.show_image_preview())

    # Hides are shadow unless our notes display is visible, then stay highlighted
    def stop_highlight(self, e=None):
        if self._hover_task:
            self._hover_task.cancel()
            self._hover_task = None
            if self.image_preview in self.widget.location_stack.controls:
                self.widget.location_stack.controls.remove(self.image_preview)
                self.widget.location_stack.update()
        # If we're dragging, keep highlighted
        if self.is_dragging:
            return
        # Stay highlighted if we're showing our notes display
        if self.widget.visible_mw_id == self.data.get('id', ''):
            return
        #self.map_label_tf.parent.shadow = None
        self.icon.parent.shadow = None
        self.update()
        self.hover_timer = 0.0    # Reset our hover timer so we don't show our snapshot after we stop hovering

    # Shows our image on the stack after 1 second of hovering
    async def show_image_preview(self):
        ''' Waits 2 seconds; if stop_highlight hasn't cancelled this task, prints a statement '''
        await asyncio.sleep(1)
        if self.data.get('thumbnail', ""):
            self.image_preview.left = self.left
            self.image_preview.top = self.top
            self.image_preview.src = self.data.get('thumbnail', "")
            self.widget.location_stack.controls.append(self.image_preview)
            self.widget.location_stack.update()

    # Overrite parent method of renaming if called from sidebar
    async def handle_rename(self, e=None):
        await self.map_label_tf.focus()

    # Handles deleting our location from the map and data
    async def handle_delete(self, e=None):
        if self._hover_task:    # If preview is showing, remove it
            self.stop_highlight()
        await super().handle_delete()   # Delete from data
        # Remove from stack and sidebar if we're showing
        self.widget.location_stack.controls.remove(self)
        self.widget.location_stack.update()
        if self.widget.visible_mw_id == self.data.get('id', ''):
            await self.widget.show_notes()

    
        
    # Gets our menu options for the location
    def get_menu_options(self) -> list[ft.Control]:

        def get_label_color_options() -> list[ft.Control]:
            ''' Returns a list of all available colors for icon changing '''
            async def change_label_color(e: ft.Event[ft.MenuItemButton]):
                close_popovers()
                
                self.update_data(**{'label_color': e.control.data})
                self.map_label_tf.color = e.control.data
                self.map_label_tf.update()
                self.content.items = self.get_menu_options()
                self.update()
                if self.widget.visible_mw_id == self.data.get('id', ''):
                    self.widget.sidebar_header.controls = self.create_sidebar_header_ctrls()    # Rebuild our header if we're shown in sidebar
                    self.widget.sidebar_header.update()
    
            return [
                shad.MenuItem(
                    content=ft.Icon(ft.Icons.CIRCLE, color=color, size=20),
                    on_click=change_label_color, data=color,
                ) for color in colors
            ]
        # Called when color button is clicked
        def get_color_options() -> list[ft.Control]:
            ''' Returns a list of all available colors for icon changing '''
    
            # Changes our color in data and the UI to reflect
            async def change_color(e: ft.Event[ft.MenuItemButton]):
                close_popovers()
                self.update_data(**{'color': e.control.data})
                self.icon.color = e.control.data
                self.content.items = self.get_menu_options()
                self.update()
                if self.widget.visible_mw_id == self.data.get('id', ''):
                    self.widget.sidebar_header.controls = self.create_sidebar_header_ctrls()    # Rebuild our header if we're shown in sidebar
                    self.widget.sidebar_header.update()
    
            return [
                shad.MenuItem(
                    content=ft.Icon(ft.Icons.CIRCLE, color=color, size=20),
                    on_click=change_color, data=color,
                ) for color in colors
            ]
        def get_icon_options() -> list[ft.Control]:
            ''' Returns a list of all available icons for icon changing '''
            async def change_icon(e: ft.Event[ft.MenuItemButton]):
                
                self.update_data(**{'icon': e.control.data})
                self.icon.icon = all_icons.get(e.control.data, ft.Icons.LOCATION_PIN)
                self.content.items = self.get_menu_options()
                self.update()
                if self.widget.visible_mw_id == self.data.get('id', ''):
                    self.widget.sidebar_header.controls = self.create_sidebar_header_ctrls()    # Rebuild our header if we're shown in sidebar
                    self.widget.sidebar_header.update()
            sorted_all_icons = add_all_icons(location_icons)
            return [
                shad.Button(
                    ft.Icon(icon, self.data.get('color', "primary")),
                    on_click=change_icon, data=icon_str,
                    variant=shad.ButtonVariant.GHOST,
                    size=shad.ButtonSize.SM,
                ) for icon_str, icon in sorted_all_icons.items()
            ]


        def toggle_size_popover(e: ft.Event[ft.MenuItemButton]):
            size_popover.open = not size_popover.open
            size_popover.update()
        def toggle_icon_color_popover(e: ft.Event[ft.MenuItemButton]):
            icon_color_popover.open = not icon_color_popover.open
            icon_color_popover.update()
        def toggle_label_color_popover(e: ft.Event[ft.MenuItemButton]):
            label_color_popover.open = not label_color_popover.open
            label_color_popover.update()
        def toggle_icon_popover(e: ft.Event[ft.MenuItemButton]):
            icon_popover.open = not icon_popover.open
            icon_popover.update()

        def close_popovers():
            size_popover.open = False
            icon_color_popover.open = False
            label_color_popover.open = False
            icon_popover.open = False
            size_popover.update()
            icon_color_popover.update()
            label_color_popover.update()
            icon_popover.update()
            
        return [
            ft.Row([ft.Text(f"{self.data.get('title', '')}", style=ContextMenuTextStyle())], alignment=ft.MainAxisAlignment.CENTER, margin=ft.Margin.only(bottom=4)),
            shad.MenuItem(
                leading=ft.Icon(ft.Icons.INFO_OUTLINE, self.data.get('color', "primary"), size=20),
                content="Show Info",
                on_click=self.show_mini_widget,
            ),
            shad.MenuItem(
                leading=ft.Icon(ft.Icons.EDIT_OUTLINED, self.data.get('color', 'primary'), size=20), 
                content="Rename", 
                on_click=self.handle_rename, 
            ),
            shad.Separator(ft.Margin.symmetric(vertical=4)),
            label_color_popover := shad.Popover(
                shad.MenuItem(
                    leading=ft.Icon(ft.Icons.COLOR_LENS_OUTLINED, self.data.get('label_color', ft.Colors.PRIMARY), size=20),
                    content=ft.Row([ft.Text("Label Color"), ft.Icon(ft.Icons.ARROW_RIGHT, ft.Colors.OUTLINE, size=16)], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                    trailing=ft.Icons.ARROW_RIGHT,
                    on_click=toggle_label_color_popover,
                    close_on_click=False,
                ),
                ft.Column(
                    get_label_color_options(),
                    tight=True, spacing=0, width=100, height=min(375, ft.context.page.height * 0.45), scroll=ft.ScrollMode.HIDDEN),
                on_dismiss=close_popovers
            ), 
            #shad.Separator(ft.Margin.symmetric(vertical=4)),

            icon_color_popover := shad.Popover(
                shad.MenuItem(
                    leading=ft.Icon(ft.Icons.COLOR_LENS_OUTLINED, self.data.get('color', ft.Colors.PRIMARY), size=20),
                    content=ft.Row([ft.Text("Icon Color"), ft.Icon(ft.Icons.ARROW_RIGHT, ft.Colors.OUTLINE, size=16)], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                    trailing=ft.Icons.ARROW_RIGHT,
                    on_click=toggle_icon_color_popover,
                    close_on_click=False,
                ),
                ft.Column(
                    get_color_options(),
                 tight=True, spacing=0, width=100, height=min(375, ft.context.page.height * 0.45), scroll=ft.ScrollMode.HIDDEN),
                on_dismiss=close_popovers
            ), 
           # shad.Separator(ft.Margin.symmetric(vertical=4)),

            icon_popover := shad.Popover(
                shad.MenuItem(
                    leading=ft.Icon(all_icons.get(self.data.get('icon'), ft.Icons.LOCATION_PIN), self.data.get('color', "primary"), size=20),
                    content=ft.Row([ft.Text("Icon"), ft.Icon(ft.Icons.ARROW_RIGHT, ft.Colors.OUTLINE, size=16)], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                    trailing=ft.Icons.ARROW_RIGHT,
                    on_click=toggle_icon_popover,
                    close_on_click=False,
                ),
                ft.Column([
                    ft.Row(
                        get_icon_options(),
                        width=min(300, ft.context.page.width * 0.3), 
                        wrap=True, expand=True,
                        spacing=0, run_spacing=0
                    ),
                ], scroll=ft.ScrollMode.HIDDEN, tight=True, height=min(375, ft.context.page.height * 0.45)),
                on_dismiss=close_popovers,
            ), 
            
            
           # shad.Separator(ft.Margin.symmetric(vertical=4)),
            size_popover := shad.Popover(
                shad.MenuItem(
                    leading=ft.Icon(ft.Icons.PHOTO_SIZE_SELECT_SMALL_OUTLINED, self.data.get('color', "primary"), size=20),
                    content=ft.Row([ft.Text("Size"), ft.Icon(ft.Icons.ARROW_RIGHT, ft.Colors.OUTLINE, size=16)], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                    on_click=toggle_size_popover, close_on_click=False
                ),
                ft.Column([
                    shad.MenuItem(
                        size, data=size, close_on_click=True,
                        on_click=self.set_icon_size,
                    ) for size in ("Small", "Medium", "Large", "Beefy")
                ], tight=True, spacing=0, width=80,),
                on_dismiss=close_popovers
            ), 
            shad.Separator(ft.Margin.symmetric(vertical=4)),
            
            
            shad.MenuItem(
                on_click=self.handle_delete,
                leading=ft.Icon(ft.Icons.DELETE_OUTLINE_ROUNDED, ft.Colors.ERROR, size=20),
                content="Delete",
            ),
        ]

    # Options when setting the image of a widget. Either upload, set a canvas, or clear image
    def set_mw_image_options(self) -> list[ft.Control]:
        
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
                        self.update_data(**{'thumbnail': f"{encoded_string}"})

                    # Update the image in our widget
                    self.set_image_preview_button.content.content.content = ft.Image(
                        src=self.data.get('thumbnail', ""),
                        width=LOCATION_WIDTH,
                        height=LOCATION_WIDTH,
                        fit=ft.BoxFit.FILL,
                    )
                    self.set_image_preview_button.update()

                except Exception:
                    pass

        # Sets a canvas as our image
        async def set_canvas_as_image(e=None):

            # Set the canvas id when selecting a canvas from the radio group
            def select_canvas(e: ft.Event[ft.RadioGroup]):
                nonlocal canvas_id
                canvas_id = e.data
                
            # Sets the canvas image from the returned canvas snapshot
            def set_canvas_image(e=None):
                if canvas_id is None:
                    self.page.pop_dialog()
                    return
                widget = self.widget.story.get_widget_by_id(canvas_id)
                if widget is None:
                    self.page.pop_dialog()
                    self.page.show_dialog(SnackBar("Canvas not found. Please try again."))
                    return

                snapshot_str = widget.get_snapshot_string(quality="low")
                if not snapshot_str:
                    self.page.pop_dialog()
                    self.page.show_dialog(SnackBar("Empty Canvas cannot be made as the image"))
                    return

                self.update_data(**{'thumbnail': snapshot_str})
                
                self.set_image_preview_button.content.content.content = ft.Image(
                    src=self.data.get('images', [])[0] if self.data.get('images', []) else "",
                    width=LOCATION_WIDTH,
                    height=LOCATION_WIDTH,
                    fit=ft.BoxFit.FILL,
                )
                self.set_image_preview_button.update()
                
                self.page.pop_dialog()

            canvas_id: str = None

            dlg = ft.AlertDialog(
                title=ft.Text("Set a Canvas as Image", weight=ft.FontWeight.BOLD),
                content=ft.RadioGroup(
                    ft.Column([
                        ft.Radio(
                            label=widget.data.get('title', 'Untitled'),
                            value=id, mouse_cursor=ft.MouseCursor.CLICK,
                        ) for id, widget in self.widget.story.widgets.items() if widget.data.get('tag', '') == "canvas"],
                        tight=True
                    ),
                    on_change=select_canvas
                ),
                actions=[
                    ft.TextButton("Cancel", on_click=lambda: self.page.pop_dialog(), style=ft.ButtonStyle(mouse_cursor="click", color=ft.Colors.ERROR)),
                    ft.TextButton("Select", on_click=set_canvas_image, style=ft.ButtonStyle(color=ft.Colors.PRIMARY, mouse_cursor="click")),]
            )
            self.page.show_dialog(dlg)


        # Resets our image to nothing and our button to the placeholder
        async def clear_image(e: ft.Event):
            self.update_data(**{'thumbnail': ""})
            self.set_image_preview_button.content.content.content = ft.Icon(ft.Icons.IMAGE_OUTLINED, ft.Colors.PRIMARY, size=LOCATION_WIDTH)
            self.set_image_preview_button.update()

        # Build the options
        return [
            
            shad.MenuItem(
                leading=ft.Icon(ft.Icons.BRUSH_OUTLINED, ft.Colors.PRIMARY),
                content="Set Canvas",
                on_click=set_canvas_as_image,
                visible=False,
            ),
            shad.MenuItem(
                leading=ft.Icon(ft.Icons.IMAGE_SEARCH_OUTLINED, ft.Colors.PRIMARY),
                content="Upload Image",
                on_click=upload_image,
            ),
            shad.Separator(ft.Margin.symmetric(vertical=4)),
            shad.MenuItem(
                leading=ft.Icon(ft.Icons.HIDE_IMAGE_OUTLINED, ft.Colors.ERROR),
                content="Clear Image",
                on_click=clear_image,
            )
        ]

    # Called when reloading changes to our plot point and in constructor
    def create_sidebar_body_ctrls(self) -> list[ft.Control]:
        ''' Rebuilds any parts of our UI and notesrmation that may have changed when we update our data '''
        def highlight(e):
            e.control.content.bgcolor = ft.Colors.with_opacity(0.1, ft.Colors.ON_SURFACE)
            e.control.update()

        def unhighlight(e):
            e.control.content.bgcolor = None
            e.control.update()
        # Our image button 
        self.set_image_preview_button = shad.ContextMenu(
            ft.GestureDetector(
                ft.Container(
                    ft.Image(
                        src=self.data.get('thumbnail', ""),
                        width=LOCATION_WIDTH,
                        height=LOCATION_WIDTH,
                        fit=ft.BoxFit.FILL,
                    ) if self.data.get('thumbnail', '') else ft.Icon(ft.Icons.IMAGE_OUTLINED, ft.Colors.PRIMARY, size=LOCATION_WIDTH), 
                    clip_behavior=ft.ClipBehavior.ANTI_ALIAS, border_radius=4
                ), 
                on_enter=highlight, on_exit=unhighlight, mouse_cursor=ft.MouseCursor.CLICK, drag_interval=20
            ), 
            self.set_mw_image_options(),
            open_on_tap=True,
            tooltip="Upload an Image for this widget",
        )
                
        return [

            # Add Image
            ft.Row([self.set_image_preview_button], alignment=ft.MainAxisAlignment.CENTER),
        
            self.sidebar_notes_label,
            self.sidebar_notes_column,

        ]

    def save_rename(self, e: ft.Event[ft.TextField]):
        super().save_rename(e)
        self.map_label_tf.value = e.control.value
        self.map_label_tf.update()
        self.content.items = self.get_menu_options()
        self.content.update()
    

    # Called from reload_mini_widget
    def build(self):
        """ Rebuilds our map control that holds our plot point and slider """

        super().build()  # Call parent build to set up our data and content

        # Updates state and close any open menus
        async def start_drag(e=None):
            self.is_dragging = True
            
        
        # Set our position on the map
        self.left = self.data.get('position', (200, 0))[0]
        self.top = self.data.get('position', (200, 0))[1]
        self.width = LOCATION_WIDTH
        
        # Create our label above our icon in our content
        self.map_label_tf = ft.TextField(
            self.data.get('title'), color=self.data.get('label_color', None), 
            text_style=ft.TextStyle(
                weight=ft.FontWeight.BOLD, 
                overflow=ft.TextOverflow.ELLIPSIS, 
                shadow=TextShadow(thickness=self.data.get('text_outline_thickness', 1)),
            ),
            expand=True, text_align=ft.TextAlign.CENTER,
            content_padding=ft.Padding.all(0),
            on_blur=self.save_rename, dense=True, #border_radius=4,
            #border_color=ft.Colors.TRANSPARENT,
            #focused_border_color=ft.Colors.PRIMARY,
            border=ft.OutlineInputBorder(side=ft.BorderSide(color=ft.Colors.TRANSPARENT), border_radius=4),
            multiline=True,
        )

        # Create our icon with the right color and size
        self.icon = ft.Icon(
            all_icons.get(self.data.get('icon'), ft.Icons.LOCATION_PIN), self.data.get('color', None), expand=False, 
            size=LOCATION_HEIGHT.get(self.data.get('icon_size', 'Small'), 30),
            animate_size=ft.Animation(200, ft.AnimationCurve.FAST_LINEAR_TO_SLOW_EASE_IN),
        )
        

        # Set our content in a column with label on top
        self.content = shad.ContextMenu(
            ft.Column([
                ft.GestureDetector(     # Allows us to drag from our tf and still use it by focusing it
                    ft.Container(self.map_label_tf, ignore_interactions=True, border_radius=4),
                    on_pan_start=start_drag,
                    on_pan_update=self.move_location, 
                    on_pan_end=self.save_position,
                    #on_double_tap=self.handle_rename,
                    on_tap=self.show_mini_widget,
                    #on_tap=self.handle_rename,
                    on_enter=self.highlight, on_exit=self.stop_highlight,
                    mouse_cursor=ft.MouseCursor.CLICK,
                    drag_interval=20,
                ),
                ft.Row([        # Constrain icon size to not fit our whole width
                    ft.GestureDetector(     # GD that holds our icon and allows us to drag
                        ft.Container(self.icon, shape=ft.BoxShape.CIRCLE),    # Stick in container so we can apply shadows
                        mouse_cursor=ft.MouseCursor.CLICK,
                        on_enter=self.highlight, 
                        on_exit=self.stop_highlight,
                        on_pan_start=start_drag,
                        on_pan_update=self.move_location, 
                        on_pan_end=self.save_position,
                        drag_interval=20, 
                        expand=False,
                        on_tap=self.show_mini_widget,
                    )
                ], tight=True, expand=False),   # End row constrainment
            ], tight=True, horizontal_alignment=ft.CrossAxisAlignment.CENTER, expand=False, spacing=0),
            self.get_menu_options()
        )


        self.image_preview = ft.Image(
            self.data.get('thumbnail', ""),
            height=LOCATION_WIDTH, width=LOCATION_WIDTH,
            left=self.left, top=self.top,
            offset=ft.Offset(1, -0.5)
        )