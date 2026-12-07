'''
Class for showing all our widgets laid out in a family tree view.
'''

import flet as ft
from models.widget import Widget
from models.views.story import Story
from models.app import app
import flet.canvas as cv
from styles.text_fields import NoLabelTextField
from styles.icons import connection_icons, add_all_icons, all_icons
from styles.colors import colors
from contexts.constants import FIXED_STACK_WIDTH, FIXED_STACK_HEIGHT
import flet_shadcn_ui as shad
from styles.tooltip import Tooltip
from styles.icons import widget_icons
from styles.text_styles import ContextMenuTextStyle
from contexts.constants import STACK_CUSHION, EDGE_PAINT, STACK_ITEM_HIGHLIGHT_SHADOW, STACK_ITEM_UNHIGHLIGHT_SHADOW
import math

NODE_LABEL_HEIGHT = 20  # Height of label above each widget img
NODE_IMAGE_SIZE = 150   # Size of the widget image itself
ICON_SIZE = 100         # Size of the placeholder icon if there is no image
NODE_SIZE = NODE_IMAGE_SIZE + NODE_LABEL_HEIGHT

NODE_STACK_PADDING = NODE_SIZE / 2 # Padding around the edges of the stack with offset adjustment



# Add label to the connection type. Allow changable symbols, colors, styles, etc
class ConnectionMap(Widget):
    # Constructor
    def __init__(self, title: str, directory_path: str, story: Story, data: dict={}, is_new: bool = False):

        # Parent class constructor
        super().__init__(
            title = title,  
            directory_path = directory_path, 
            story = story,   
            data = data,    
            is_new = is_new
        )

        # If we're new, give default values for our data 
        if self.is_new == True:
            self.data.update({
                # Widget data
                'tag': "connection_map",
                'color': app.settings.get('widget_defaults', {}).get('connection_map', {}).get('color'),

                'show_sidebar': False,  # Start hidden so our toast notification is more visible
                
                'view_mode': app.settings.get('widget_defaults', {}).get('connection_map', {}).get('view_mode', "curved"),
                'widgets': {
                    #'id': (position) # Widget id, tied to a position
                },
                'connections': [    # List of our connections
                    #{
                        # source_widget_id: str
                        # target_widget_id: str
                        # icon: str -- icon of the connection
                        # color: str  -- color of the drawn line and icon for the connection
                    #}
                ],  
            },
        )

    
        # State tracking
        self.source_widget: str = None
        self.target_widget: str = None

        # Controls to hold our edges and connections in the UI
        self.connections_stack: ft.Stack = None

        self.add_widget_position: tuple = (NODE_STACK_PADDING, NODE_STACK_PADDING)  # Where we add widgets to the stack 
       
    # Class for the nodes for each widget added to the connection map
    class WidgetNode(ft.GestureDetector):
        def __init__(self, widget_id: str, widget: 'ConnectionMap', ref_widget: Widget, position: tuple):
            self.widget_id = widget_id
            self.widget = widget
            self.position = position
            self.ref_widget = ref_widget

            # Our displayed content when dragging from widget bank to stack to show as moving feedback
            self.dragging_content: ft.Container = None
            self.is_dragging: bool = False

            self.is_mac = self.widget.page.platform.is_apple()

            

            super().__init__(
                content=self.build_content(),
                on_enter=self._highlight,
                on_exit=self._stop_highlight,
                on_pan_start=self.start_new_connection,   # Show line to follow mouse
                on_pan_update=self._update_line,   # Update line to follow mouse
                on_pan_end=self._create_new_connection,  # Create the new connection when dragging ends (or remove it if it already exists)
                left=position[0],
                top=position[1],
                animate_position=ft.Animation(250, ft.AnimationCurve.FAST_LINEAR_TO_SLOW_EASE_IN),
                offset=ft.Offset(-0.5, -0.5),
                width=NODE_SIZE, 
                mouse_cursor=ft.MouseCursor.PRECISE,
                data={'id': self.widget_id, 'position': self.position, 'widget_id': self.widget_id},   
                drag_interval=20
            )

        # Start creating a new connection (edge) from this node
        async def start_new_connection(self, e: ft.DragStartEvent):
            self.is_dragging = True
            self.widget.source_widget = e.control.data
            self.mouse_cursor = ft.MouseCursor.PRECISE
            self.update()

            # Reflect visually using the overlay
            self.page.overlay.append(
                ft.Container(
                    cv.Canvas([
                        cv.Line(
                            e.global_position.x, e.global_position.y, 
                            e.global_position.x, e.global_position.y, 
                            ft.Paint("#FFFFFF", stroke_width=3, style="stroke")
                        )
                    ], expand=True), 
                expand=True, ignore_interactions=True
                )
            )
            
            # Change cursor for visual feedback
            self.page.update()

        # Update the visual feedback to follow our mouse as we drag to create a new edge
        async def _update_line(self, e: ft.PointerEvent):
            line: cv.Line = self.page.overlay[-1].content.shapes[-1]  # Get the last line we added
            line.x2 = e.global_position.x
            line.y2 = e.global_position.y
            self.page.overlay[-1].update()

        # Creates our new edge (link) between nodes
        async def _create_new_connection(self, e: ft.PointerEvent):
            self.is_dragging = False

            self.mouse_cursor = ft.MouseCursor.PRECISE if not self.is_mac else ft.MouseCursor.GRAB
            self.update()
            
            # Remove our visual feedback
            self.page.overlay.pop()
            self.page.update() 

            

            # If its an incomplete edge (we didn't end on another node), reset and exit
            if not self.widget.source_widget or not self.widget.target_widget:
                self.widget.source_widget = None
                self.widget.target_widget = None
                self.update()
                return  

            #await self._stop_highlight()   # Stop any highlighting from the hover that happens when we end our drag on another node
            
            # Don't allow connections to self
            if self.widget.source_widget.get('id') == self.widget.target_widget.get('id'): 
                return  
            
            # Create the new connection
            new_connection = {
                'source_widget_id': self.widget.source_widget.get('id'),
                'target_widget_id': self.widget.target_widget.get('id'),
                'color': "#FFFFFF",
                'icon': 'link'
            }

            # If the connection already exists, delete it and return
            for connection in self.widget.data['connections']:
                if (connection['source_widget_id'] == new_connection['source_widget_id'] and connection['target_widget_id'] == new_connection['target_widget_id']) or (connection['source_widget_id'] == new_connection['target_widget_id'] and connection['target_widget_id'] == new_connection['source_widget_id']):
                    self.widget.data['connections'].remove(connection)  # Remove from data
                    self.widget.update_data(**{'connections': self.widget.data['connections']})
                    self.widget.build_connection_map()
                    self.widget.update()
                    return
            
            

            # Save new edget to data with source, target, start, end, and default color
            self.widget.data['connections'].append(new_connection)
            self.widget.needs_file_write = True

            # Reset state trackers
            self.widget.source_widget = None
            self.widget.target_widget = None

            # Draw this new connection and give it an icon
            self.widget.connections_stack.controls.append(self.widget.ConnectionEdge(self.widget, new_connection))
            self.widget.connections_stack.controls.append(self.widget.ConnectionIcon(self.widget, new_connection))
            self.widget.connections_stack.update()

        def get_menu_options(self) -> list[ft.Control]:
        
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
                            self.ref_widget.data['images'][0] = encoded_string
                            self.ref_widget.update_data(**{'images': self.ref_widget.data['images']})
                            close_popovers()
    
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
                        #self.page.show_dialog(SnackBar("Canvas not found. Please try again."))
                        return
    
                    snapshot_str = widget.get_snapshot_string(quality="low")
                    if not snapshot_str:
                        self.page.pop_dialog()
                        #self.page.show_dialog(SnackBar("Empty Canvas cannot be made as the image"))
                        return
    
                    self.ref_widget.data['images'][0] = snapshot_str
                    self.ref_widget.update_data(**{'images': self.ref_widget.data['images']})
                    
                    self.page.pop_dialog()

                    close_popovers()
    
                canvas_id: str = None
    
                dlg = shad.Dialog(
                    title="Set a Canvas as Image",
                    content=shad.RadioGroup(
                        [
                            shad.Radio(
                                label=widget.data.get('title', 'Untitled'),
                                value=id, 
                            ) for id, widget in self.widget.story.widgets.items() if widget.data.get('tag', '') == "canvas"
                        ],
                            
                        on_change=select_canvas
                    ),
                    actions=[
                        shad.Button("Cancel", on_click=lambda: self.page.pop_dialog(), color=ft.Colors.ERROR, variant=shad.ButtonVariant.OUTLINE, size=shad.ButtonSize.SM),
                        shad.Button("Select", on_click=set_canvas_image, color=ft.Colors.PRIMARY, variant=shad.ButtonVariant.OUTLINE, size=shad.ButtonSize.SM),
                    ]
                )
                self.page.show_dialog(dlg)
    
            # Resets our image to nothing and our button to the placeholder
            async def clear_image(e: ft.Event):
                self.ref_widget.data['images'][0] = ""
                self.ref_widget.update_data(**{'images': self.ref_widget.data['images']})
                close_popovers()
        
                

            async def change_color(e: ft.Event[ft.Control]):
                color = e.control.data
                
                # Update the data
                self.ref_widget.update_data(**{'color': color})
                await self.ref_widget.save_file()  # Force a file save to persist the color change
                
                if self.ref_widget.data.get('id', '') in self.ref_widget.story.data.get('visible_widgets', []):
                    await self.widget.story.workspace.update_widget_tab_color(self.ref_widget.data.get('id'), color)  # Update the color of the tab in the workspace if we're visible
                    
                self.widget.story.tree_view_rail.reload_rail()   # Reload the rail to reflect the color change
                close_popovers()
            

            def toggle_color_popover(e=None):
                color_popover.open = not color_popover.open
                color_popover.update()
            
            def close_popovers(e=None):
                self.content = self.build_content()
                self.update()

            def sever_connections(widget_id: str):
                for connection in self.widget.data.get('connections', [])[:]:
                    if connection.get('source_widget_id') == widget_id or connection.get('target_widget_id') == widget_id:
                        self.widget.data['connections'].remove(connection)
                self.widget.build_connection_map()
                self.widget.update()

            def remove_widget_from_map(e=None):
                widget_id = self.ref_widget.data.get('id')
                for id in self.widget.data.get('widgets', {}).keys():   # Remove the node from data
                    if id == widget_id:
                        del self.widget.data['widgets'][id]
                        break
                # Remove all connections involving the widget
                sever_connections(widget_id)
                self.widget.build_connection_map()
                self.widget.update()

            def handle_rename(e=None):

                async def confirm_rename(e=None):
                    new_title = new_name.value
                    await self.ref_widget.submit_rename(new_name=new_title)
                    self.content = self.build_content()
                    self.update()
                    #await self.ref_widget.update_data(**{'title': new_title})

                new_name = shad.Input(
                    value=self.ref_widget.data.get('title', ''),
                    autofocus=True, 
                    on_submit=confirm_rename,
                )
                self.page.show_dialog(
                    shad.Dialog(
                        title=f"Rename {self.ref_widget.data.get('title', '')}", 
                        content=new_name,
                        # Our two action buttons at the bottom of the dialog
                        actions=[
                            shad.Button("Cancel", on_click=lambda: ft.context.page.pop_dialog(), color=ft.Colors.ERROR, variant=shad.ButtonVariant.OUTLINE, size=shad.ButtonSize.SM),
                            shad.Button("Rename", on_click=confirm_rename, color=ft.Colors.PRIMARY, variant=shad.ButtonVariant.OUTLINE, size=shad.ButtonSize.SM),
                        ],
                    )
                )
            


            # color, rename, sever connections, set image, remove from map
            return [
                ft.Row([ft.Text(f"{self.ref_widget.data.get('title', '')}", style=ContextMenuTextStyle())], alignment=ft.MainAxisAlignment.CENTER, margin=ft.Margin.only(bottom=4)),
                color_popover := shad.Popover(
                    shad.MenuItem(
                        leading=ft.Icon(ft.Icons.COLOR_LENS_OUTLINED, self.ref_widget.data.get('color', 'primary'), size=20),
                        content=ft.Row([ft.Text("Color"), ft.Icon(ft.Icons.ARROW_RIGHT, ft.Colors.OUTLINE, size=16)], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                        trailing=ft.Icons.ARROW_RIGHT,
                        on_click=toggle_color_popover,
                        close_on_click=False,
                    ),
                    ft.Column([
                        shad.MenuItem(
                            content=ft.Icon(ft.Icons.CIRCLE, color=color, size=20),
                            on_click=change_color, close_on_click=True, data=color,
                        ) for color in colors
                    ], tight=True, spacing=0, width=100, height=min(375, ft.context.page.height * 0.45), scroll=ft.ScrollMode.AUTO),
                    on_dismiss=close_popovers
                ), 
                shad.Separator(margin=ft.Margin.symmetric(vertical=4)),
                shad.MenuItem(
                    leading=ft.Icon(ft.Icons.BRUSH_OUTLINED, self.ref_widget.data.get('color', 'primary'), size=20),
                    content="Set Canvas",
                    on_click=set_canvas_as_image,
                    visible=False
                ),
                
                shad.MenuItem(
                    on_click=handle_rename,
                    content="Rename", 
                    leading=ft.Icon(ft.Icons.EDIT_OUTLINED, self.ref_widget.data.get('color', 'primary'), size=20),
                ),
                shad.MenuItem(
                    on_click=lambda: sever_connections(self.ref_widget.data.get('id')),
                    content="Sever", 
                    leading=ft.Icon(ft.Icons.LINK_OFF_OUTLINED, self.ref_widget.data.get('color', 'primary'), size=20),
                ),
                shad.MenuItem(
                    leading=ft.Icon(ft.Icons.IMAGE_SEARCH_OUTLINED, self.ref_widget.data.get('color', 'primary'), size=20),
                    content="Upload Image",
                    on_click=upload_image,
                ),
                shad.MenuItem(
                    leading=ft.Icon(ft.Icons.HIDE_IMAGE_OUTLINED, self.ref_widget.data.get('color', 'primary'), size=20),
                    content="Clear Image",
                    on_click=clear_image,
                ),
                shad.Separator(margin=ft.Margin.symmetric(vertical=4)),
                shad.MenuItem(
                    on_click=remove_widget_from_map,
                    content="Remove",
                    leading=ft.Icon(ft.Icons.CLOSE_OUTLINED, ft.Colors.ERROR, size=20),
                )
            ]

        # Used for building our content in case we need to add it temporarily when dragging from the widgetacter bank
        def build_content(self) -> ft.Container:

            def get_icon() -> ft.Icon:
                return widget_icons.get(self.ref_widget.data.get('tag', 'error'))
                

            self.drag_handle = ft.GestureDetector(     # GD for moving the node via pan events
                ft.Text(
                    self.ref_widget.data.get('title'), 
                    style=ft.TextStyle(NODE_LABEL_HEIGHT, color=ft.Colors.ON_SURFACE, weight=ft.FontWeight.W_500),
                    text_align=ft.TextAlign.CENTER,
                    max_width=NODE_SIZE,
                    overflow=ft.TextOverflow.ELLIPSIS
                ),
                on_pan_start=self._start_drag,
                on_pan_update=self.move_widget_node,
                on_pan_end=self._drag_end,
                mouse_cursor=ft.MouseCursor.MOVE if not self.is_mac else ft.MouseCursor.GRAB,
                drag_interval=20,
            )     
            
            self.highlight_container = ft.Container(
                width=NODE_IMAGE_SIZE,  # Always be the image size + offset border
                height=NODE_IMAGE_SIZE,
                shape=ft.BoxShape.CIRCLE,
                border=ft.Border.all(1, self.ref_widget.data.get('color')),
                shadow=STACK_ITEM_UNHIGHLIGHT_SHADOW(self.ref_widget.data.get('color')),
                bgcolor=ft.Colors.SURFACE,
                content=ft.Image(
                    self.ref_widget.data.get('images', [])[0], 
                    expand=True, 
                    gapless_playback=True,
                    fit=ft.BoxFit.COVER,
                    border_radius=ft.BorderRadius.all(NODE_IMAGE_SIZE / 2)
                ) if self.ref_widget.data.get('images', [])[0] else
                ft.Icon(get_icon(), self.ref_widget.data.get('color'), size=ICON_SIZE), # Icon placeholder
            )         

            return shad.ContextMenu(
                
                ft.Column(
                    width=NODE_SIZE,    # Pad for border radius
                    height=NODE_SIZE,   # Pad for border radius
                    tight=True,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=0,
                    controls=[
                        self.drag_handle,
                        self.highlight_container     
                    ]
                ),
                self.get_menu_options() 
            )


        # Highlight our widgetacter node when we hover over it
        async def _highlight(self, e=None):
            ''' When we hover over a widgetacter node, we want to highlight it and show its connections '''
            if self.widget.source_widget:
                self.widget.target_widget = e.control.data
            self.highlight_container.shadow = STACK_ITEM_HIGHLIGHT_SHADOW(self.ref_widget.data.get('color'))
            self.update()

        # Stop highlighting our widgetacter node when we stop hovering over it. Ignore if we're dragging
        async def _stop_highlight(self, e=None):
            ''' When we stop hovering over a widgetacter node, we want to stop highlighting it '''
            if self.is_dragging:
                return
            if self.widget.target_widget:
                self.widget.target_widget = None
            self.highlight_container.shadow = STACK_ITEM_UNHIGHLIGHT_SHADOW(self.ref_widget.data.get('color'))
            self.update()

        async def _start_drag(self, e: ft.DragStartEvent):
            self.is_dragging = True
            if self.is_mac == True:
                self.drag_handle.mouse_cursor = ft.MouseCursor.GRABBING
                self.drag_handle.update()
            
        # Moves our widgetacter node or feedback on the stack
        async def move_widget_node(self, e: ft.DragUpdateEvent):
                
            self.left += e.local_delta.x
            self.top += e.local_delta.y

            # Clamp
            if self.left < NODE_STACK_PADDING + STACK_CUSHION: 
                self.left = NODE_STACK_PADDING + STACK_CUSHION 
            elif self.left > FIXED_STACK_WIDTH - NODE_STACK_PADDING - STACK_CUSHION:
                self.left = FIXED_STACK_WIDTH - NODE_STACK_PADDING - STACK_CUSHION
            if self.top < NODE_STACK_PADDING + STACK_CUSHION:
                self.top = NODE_STACK_PADDING + STACK_CUSHION
            elif self.top > FIXED_STACK_HEIGHT - NODE_STACK_PADDING - STACK_CUSHION:
                self.top = FIXED_STACK_HEIGHT - NODE_STACK_PADDING - STACK_CUSHION
            
            self.update()

            # Update the data in real time, but don't call a save until done dragging
            self.widget.data['widgets'][self.widget_id] = (self.left, self.top)
            
            # Update our controls on the stack
            for ctrl in self.widget.connections_stack.controls:

                # Redraw the edges
                if isinstance(ctrl, self.widget.ConnectionEdge):
                    if (ctrl.source_widget_id == self.widget_id or ctrl.target_widget_id == self.widget_id):
                        ctrl.draw_connection()
                        ctrl.update()

                # Update the icons positions
                elif isinstance(ctrl, self.widget.ConnectionIcon):
                    if (ctrl.source_widget_id == self.widget_id or ctrl.target_widget_id == self.widget_id):
                        ctrl.set_position()

        # Handles when we stop dragging
        async def _drag_end(self, e: ft.DragEndEvent[ft.GestureDetector]):
            self.is_dragging = False
            if self.is_mac == True:
                e.control.mouse_cursor = ft.MouseCursor.GRAB
                self.update()
            
            # Update our positional data
            self.widget.update_data(**{'widgets': self.widget.data['widgets']})
                

    # Just for drawing the connection on the canvas, and icon on the stack
    class ConnectionEdge(cv.Canvas):
        def __init__(self, widget: 'ConnectionMap', data: dict):

            # Set our attributes
            self.source_widget_id = data.get('source_widget_id')
            self.target_widget_id = data.get('target_widget_id')
            self.color = data.get('color', "#FFFFFF")
            self.widget = widget
            self.start_position: tuple
            self.end_position: tuple
            super().__init__(
                data=data,
                shapes=[],
                width=FIXED_STACK_WIDTH,
                height=FIXED_STACK_HEIGHT
            )
            

            # Set our content
            self.draw_connection()
            
        # Draws our connection between our two widgetacter Nodes based on position
        def draw_connection(self):

            self.start_position = self.widget.data['widgets'].get(self.source_widget_id, None)
            self.end_position = self.widget.data['widgets'].get(self.target_widget_id, None)

            if not self.start_position or not self.end_position:
                return

            # Unpack into local vars so we don't mutate the stored tuples
            start_x, start_y = self.start_position
            end_x, end_y = self.end_position
            #self.paint = ft.Paint(self.color, stroke_width=3, style="stroke", anti_alias=True)  # Update our paint

            # Offset the label at the top of the node so we go to middle of the image/icon
            start_y += NODE_LABEL_HEIGHT
            end_y += NODE_LABEL_HEIGHT

            line_paint = EDGE_PAINT.get('line').copy()
            highlight_paint = EDGE_PAINT.get('highlight').copy()
            shadow_paint = EDGE_PAINT.get('shadow').copy()

            # Update the colors
            highlight_opacity = float(str(highlight_paint.color).split(',')[-1])
            shadow_opacity = float(str(shadow_paint.color).split(',')[-1])

            line_paint.color = self.color
            highlight_paint.color = ft.Colors.with_opacity(highlight_opacity, self.color)
            shadow_paint.color = ft.Colors.with_opacity(shadow_opacity, self.color)

            # Straight edges between nodes
            if self.widget.data.get('view_mode', '') == "straight":
                # Three lines for the glow effect around the edge
                self.shapes = [
                    cv.Line(start_x, start_y, end_x, end_y, paint=line_paint),
                    cv.Line(start_x, start_y, end_x, end_y, paint=highlight_paint),
                    cv.Line(start_x, start_y, end_x, end_y, paint=shadow_paint),
                ]

            # ZigZags between nodes
            elif self.widget.data.get('view_mode', '') == "zigzag":
                mid_x = (start_x + end_x) / 2
                # Three lines for the glow effect around the edge
                self.shapes = [

                    # Line
                    cv.Path(
                        paint=line_paint,
                        elements=[
                            cv.Path.MoveTo(start_x, start_y),
                            cv.Path.LineTo(mid_x, start_y),
                            cv.Path.LineTo(mid_x, end_y),
                            cv.Path.LineTo(end_x, end_y),
                        ]
                    ),

                    # Highlight
                    cv.Path(
                        paint=highlight_paint,
                        elements=[
                            cv.Path.MoveTo(start_x, start_y),
                            cv.Path.LineTo(mid_x, start_y),
                            cv.Path.LineTo(mid_x, end_y),
                            cv.Path.LineTo(end_x, end_y),
                        ]
                    ),

                    # Shadow
                    cv.Path(
                        paint=shadow_paint,
                        elements=[
                            cv.Path.MoveTo(start_x, start_y),
                            cv.Path.LineTo(mid_x, start_y),
                            cv.Path.LineTo(mid_x, end_y),
                            cv.Path.LineTo(end_x, end_y),
                        ]
                    ),
                ]

            # Curved edges between nodes
            else:
                direction = 1 if start_x < end_x else -1
                start_x += direction 
                end_x -= direction 
                handle_length = abs(end_x - start_x) / 2
                self.shapes = [
                
                    # Line
                    cv.Path(
                        paint=line_paint,
                        elements=[
                            cv.Path.MoveTo(start_x, start_y),
                            cv.Path.CubicTo(
                                start_x + direction * handle_length, start_y,
                                end_x - direction * handle_length, end_y,
                                x=end_x, y=end_y
                            ),
                        ]
                    ),

                    # Highlight
                    cv.Path(
                        paint=highlight_paint,
                        elements=[
                            cv.Path.MoveTo(start_x, start_y),
                            cv.Path.CubicTo(
                                start_x + direction * handle_length, start_y,
                                end_x - direction * handle_length, end_y,
                                x=end_x, y=end_y
                            ),
                        ]
                    ),

                    # Shadow
                    cv.Path(
                        paint=shadow_paint,
                        elements=[
                            cv.Path.MoveTo(start_x, start_y),
                            cv.Path.CubicTo(
                                start_x + direction * handle_length, start_y,
                                end_x - direction * handle_length, end_y,
                                x=end_x, y=end_y
                            ),
                        ]
                    ),
                    
                ]
            

    class ConnectionIcon(ft.GestureDetector):
        def __init__(self, widget: 'ConnectionMap', data: dict):
            self.source_widget_id = data.get('source_widget_id')
            self.target_widget_id = data.get('target_widget_id')
            self.color = data.get('color', "#FFFFFF")
            self.icon = data.get('icon', '')
            self.notes = data.get('notes', '')
            self.widget = widget
            super().__init__(
                data=data,
                on_enter=self._highlight_icon,
                on_exit=self._stop_highlight_icon,
                offset = ft.Offset(-0.5, -0.5),
                mouse_cursor=ft.MouseCursor.CLICK,
            )
            self.build_icon()   # Set our content

        def _get_menu_options(self):

            
            async def _new_icon_clicked(e: ft.Event):
                icon_str = e.control.data
                self.icon = icon_str
                for connection in self.widget.data['connections']:
                    if (connection['source_widget_id'] == self.source_widget_id and connection['target_widget_id'] == self.target_widget_id) or (connection['source_widget_id'] == self.target_widget_id and connection['target_widget_id'] == self.source_widget_id):
                        connection['icon'] = icon_str
                        self.widget.update_data(**{'connections': self.widget.data['connections']})
                self.build_icon()
                self.update()

            def get_icon_options():
                sorted_all_icons = add_all_icons(connection_icons)
                return [
                    shad.Button(
                        ft.Icon(icon, self.data.get('color', "primary")),
                        on_click=_new_icon_clicked, data=icon_str,
                        variant=shad.ButtonVariant.GHOST,
                        size=shad.ButtonSize.SM,
                    ) for icon_str, icon in sorted_all_icons.items()
                ]


            async def _delete_connection(e: ft.Event):
                for connection in self.widget.data['connections']:
                    if (connection['source_widget_id'] == self.source_widget_id and connection['target_widget_id'] == self.target_widget_id) or (connection['source_widget_id'] == self.target_widget_id and connection['target_widget_id'] == self.source_widget_id):
                        self.widget.data['connections'].remove(connection)
                        self.widget.update_data(**{'connections': self.widget.data['connections']})
                        self.widget.build_connection_map()
                        self.widget.update()

            async def _change_icon_color(e: ft.Event):
                color_str = e.control.data
                self.color = color_str
                for connection in self.widget.data['connections']:
                    if (connection['source_widget_id'] == self.source_widget_id and connection['target_widget_id'] == self.target_widget_id) or (connection['source_widget_id'] == self.target_widget_id and connection['target_widget_id'] == self.source_widget_id):
                        connection['color'] = color_str
                        self.widget.update_data(**{'connections': self.widget.data['connections']})
                self.build_icon()
                self.update()

                for edge in self.widget.connections_stack.controls:
                    if isinstance(edge, self.widget.ConnectionEdge) and ((edge.source_widget_id == self.source_widget_id and edge.target_widget_id == self.target_widget_id) or (edge.source_widget_id == self.target_widget_id and edge.target_widget_id == self.source_widget_id)):
                        edge.color = color_str
                        edge.draw_connection()
                        edge.update()
                

            def toggle_icon_popover(e: ft.Event):
                icon_popover.open = not icon_popover.open
                self.update()
            def toggle_color_popover(e: ft.Event):
                color_popover.open = not color_popover.open
                self.update()
            def close_popovers(e=None):
                icon_popover.open = False
                color_popover.open = False
                icon_popover.update()
                color_popover.update()

            return [
                color_popover := shad.Popover(
                    shad.MenuItem(
                        leading=ft.Icon(ft.Icons.COLOR_LENS, self.data.get('color', "primary"), size=20),
                        content=ft.Row([ft.Text("Color"), ft.Icon(ft.Icons.ARROW_RIGHT, ft.Colors.OUTLINE, size=16)], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                        on_click=toggle_color_popover,
                        close_on_click=False,
                    ),
                    ft.Column([
                        shad.MenuItem(
                            ft.Icon(ft.Icons.CIRCLE, color, size=20), 
                            data=color,
                            on_click=_change_icon_color, 
                        ) for color in colors
                    ], tight=True, spacing=0, width=100, height=min(375, ft.context.page.height * 0.45), scroll=ft.ScrollMode.AUTO),
                    on_dismiss=close_popovers
                ),
                icon_popover := shad.Popover(
                    shad.MenuItem(
                        leading=ft.Icon(ft.Icons.LINK, self.data.get('color', "primary"), size=20),
                        content=ft.Row([ft.Text("Icon"), ft.Icon(ft.Icons.ARROW_RIGHT, ft.Colors.OUTLINE, size=16)], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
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
                    on_dismiss=close_popovers
                ),
                #shad.Separator(margin=ft.Margin.symmetric(vertical=4)),
                
                shad.Separator(margin=ft.Margin.symmetric(vertical=4)),
                shad.MenuItem(
                    leading=ft.Icon(ft.Icons.EDIT_NOTE_OUTLINED, self.color, size=20), 
                    content="Open Notes", 
                    on_click=self.toggle_notes,
                ),
                shad.Separator(margin=ft.Margin.symmetric(vertical=4)),
                shad.MenuItem(
                    "Delete",
                    leading=ft.Icon(ft.Icons.DELETE_OUTLINE_OUTLINED, ft.Colors.ERROR),
                    on_click=_delete_connection,
                ),
                
                
            ]
                
        # Highlight the node
        async def _highlight_icon(self, e: ft.PointerEvent):
            e.control.content.content.controls[0].shadow = STACK_ITEM_HIGHLIGHT_SHADOW(self.color)
            e.control.update()

        # Stop highlighting the node
        async def _stop_highlight_icon(self, e: ft.PointerEvent):
            e.control.content.content.controls[0].shadow = None
            e.control.update()

        def set_position(self, update=True):
            start_position = self.widget.data['widgets'].get(self.source_widget_id, None)
            end_position = self.widget.data['widgets'].get(self.target_widget_id, None)

            if not start_position or not end_position:
                return

            # Offset the label at the top of the node so we go to middle of the image/icon
            start_position = (start_position[0], start_position[1] + NODE_LABEL_HEIGHT)
            end_position = (end_position[0], end_position[1] + NODE_LABEL_HEIGHT)

            if start_position and end_position:
                mid_position = ((start_position[0] + end_position[0]) / 2, (start_position[1] + end_position[1]) / 2)
                self.left = mid_position[0]
                self.top = mid_position[1]
                if update:
                    self.update()

        async def toggle_notes(self, e=None):
            self.notes_popover.open = not self.notes_popover.open
            self.notes_popover.update()
            await self.notes_text.focus()

        def build_icon(self):
            self.set_position(False)

            async def update_notes(e=None):
                self.notes = self.notes_text.value
                for connection in self.widget.data['connections']:
                    if (connection['source_widget_id'] == self.source_widget_id and connection['target_widget_id'] == self.target_widget_id) or (connection['source_widget_id'] == self.target_widget_id and connection['target_widget_id'] == self.source_widget_id):
                        connection['notes'] = self.notes
                        self.widget.update_data(**{'connections': self.widget.data['connections']})
                
                self.tooltip = Tooltip(message=self.notes)
                self.update()

            self.notes_text = shad.Textarea(
                value=self.notes, on_blur=update_notes, width=300, autofocus=True,
                label=ft.Row([
                    ft.Text("Notes"), 
                    shad.Button(
                        ft.Icon(ft.Icons.CLOSE, ft.Colors.OUTLINE, size=16), 
                        height=24, size=shad.ButtonSize.SM, variant=shad.ButtonVariant.GHOST, 
                        on_click=self.toggle_notes, gap=0
                    )
                ], width=300, alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                resizable=False,
            )

            self.notes_popover = shad.Popover(
                ft.Container(width=2),  # Set a width of 2
                self.notes_text,
            )

            self.tooltip = Tooltip(message=self.notes)
            self.content = shad.ContextMenu(
                ft.Row([
                    ft.Container(
                        ft.Icon(all_icons.get(self.icon, ft.Icons.ERROR), self.color, size=30),
                        shape=ft.BoxShape.CIRCLE,
                        bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
                        padding=ft.Padding.all(6),
                        margin=ft.Margin.only(left=2)   # Offset the width of 2 from the popover
                    ),
                    self.notes_popover
                ], spacing=0),
                self._get_menu_options(),
                open_on_tap=True
            )

    def build_connection_map(self):
        ''' Builds the connection map controls for the widgets on the map. '''

        # Update our mouse cursor when interacting with the drag target
        def show_accept_mc(e: ft.Event[ft.DragTarget]):
            e.control.content.mouse_cursor = ft.MouseCursor.GRABBING if self.page.platform == ft.PagePlatform.MACOS else ft.MouseCursor.CLICK
            e.control.update()
            
        # Reset our mouse cursor when leaving the drag target
        def hide_accept_mc(e: ft.Event[ft.DragTarget]):
            e.control.content.mouse_cursor = None
            e.control.update()
            
        # Adds the widget to the stack if its not there
        def accept_drag(e: ft.DragTargetEvent):
            
            draggable = e.page.get_control(e.src_id)
            widget_id = draggable.data

            # Protect against folders dragged in
            if not isinstance(widget_id, str):
                self.page.show_dialog(shad.Toast("Folders cannot be added onto the map.", duration=ft.Duration(seconds=8)))
                return

            # Protect against widgets already on the map
            if widget_id in self.data['widgets']:
                self.page.show_dialog(shad.Toast("Widget is already on the map.", duration=ft.Duration(seconds=8)))
                return

            widget = self.story.get_widget_by_id(widget_id)
            if not widget:  # Should be impossible, but protect errors
                print("Error finding widget for id: ", widget_id)
                return

            new_position = (e.local_position.x, e.local_position.y)

            # Clamp our position to be within the fixed stack boundaries
            if new_position[0] < NODE_STACK_PADDING + STACK_CUSHION:
                new_position = (NODE_STACK_PADDING + STACK_CUSHION, new_position[1])
            elif new_position[0] > FIXED_STACK_WIDTH - NODE_STACK_PADDING - STACK_CUSHION:
                new_position = (FIXED_STACK_WIDTH - NODE_STACK_PADDING - STACK_CUSHION, new_position[1])
            if new_position[1] < NODE_STACK_PADDING + STACK_CUSHION:
                new_position = (new_position[0], NODE_STACK_PADDING + STACK_CUSHION)
            elif new_position[1] > FIXED_STACK_HEIGHT - NODE_STACK_PADDING - STACK_CUSHION:
                new_position = (new_position[0], FIXED_STACK_HEIGHT - NODE_STACK_PADDING - STACK_CUSHION)
    
            self.data['widgets'][widget_id] = new_position

            self.build_connection_map()
            self.update()

        self.connections_stack.controls.clear()

        # Go through our data and draw the edges and icons onto the stack
        for connection in self.data['connections'][::-1]:

            source_widget = self.story.get_widget_by_id(connection.get('source_widget_id'))
            target_widget = self.story.get_widget_by_id(connection.get('target_widget_id'))
            if not source_widget or not target_widget:  # Remove outdated connections from data (from widgets removed from stack)
                self.data['connections'].remove(connection)
                continue

            # Add the edge (line) between widgets and icon to represent the connection
            self.connections_stack.controls.append(self.ConnectionEdge(self, connection))
            self.connections_stack.controls.append(self.ConnectionIcon(self, connection))

        
        
        # Go through our data and add nodes of all our widgets
        for widget_id, position in self.data.get('widgets').items():
                    
            ref_widget = self.story.get_widget_by_id(widget_id)
            if ref_widget is None:
                continue

            self.connections_stack.controls.append(
                self.WidgetNode(widget_id, self, ref_widget, position)
            )

        # Re-add the drag target on top to allow new widgets to be dropped onto the map
        self.connections_stack.controls.append(
            ft.DragTarget(
                ft.Container(expand=True, ignore_interactions=True),
                expand=True, group="widgets",
                on_accept=accept_drag,
                on_will_accept=show_accept_mc,
                on_leave=hide_accept_mc
            ),
        )

    def get_menu_options(self) -> list[ft.Control]:
        async def set_view_mode(e: ft.Event[shad.MenuItem]):
            view_mode = e.control.data
            self.update_data(**{'view_mode': view_mode})

            for connection in self.connections_stack.controls:
                if isinstance(connection, self.ConnectionEdge):
                    connection.draw_connection()
                    connection.update()

        return [
            ft.Row([ft.Text(f"Views", style=ContextMenuTextStyle())], alignment=ft.MainAxisAlignment.CENTER, margin=ft.Margin.only(bottom=4)),
            shad.MenuItem( 
                "Curved", data="curved",
                leading=ft.Icon(ft.Icons.GESTURE, ft.Colors.PRIMARY, size=20),
                on_click=set_view_mode,
            ),
            shad.MenuItem(
                "ZigZag", data="zigzag",
                leading=ft.Icon(ft.Icons.SHOW_CHART, ft.Colors.PRIMARY, size=20),
                on_click=set_view_mode,
            ),
            shad.MenuItem(
                "Straight", data="straight",
                leading=ft.Icon(ft.Icons.VERTICAL_DISTRIBUTE_OUTLINED, ft.Colors.PRIMARY, size=20),
                on_click=set_view_mode,
            ),
            shad.Separator(margin=ft.Margin.symmetric(vertical=4)),
            ft.Row([
                ft.Text("Drag widgets from the rail to add them to the map.",  width=110, text_align=ft.TextAlign.CENTER, style=ContextMenuTextStyle(italic=True, size=12))
            ], alignment=ft.MainAxisAlignment.CENTER)
        ]
            

    # Called after any changes happen to the data that need to be reflected in the UI
    def build(self):
        ''' Reloads/Rebuilds our widget based on current data '''

        super().build()

        # Holds our widget nodes, icons, and edge canvases that draw the connections
        self.connections_stack = ft.Stack([], width=FIXED_STACK_WIDTH, height=FIXED_STACK_HEIGHT)

        # Build/rebuild the connectio map
        self.build_connection_map()
        

        # Interactive viewer to hold the stack for UI manipulation
        self.iv = ft.InteractiveViewer(
            content=shad.ContextMenu(
                content=ft.Stack([
                    ft.Container(   # BG Image
                        image=ft.DecorationImage("flow_chart_background.png", repeat=ft.ImageRepeat.REPEAT),
                        expand=True, border_radius=4, width=FIXED_STACK_WIDTH, height=FIXED_STACK_HEIGHT, 
                    ),
                    self.connections_stack,
                ]),
                items=self.get_menu_options(),
                expand=True,
                width=FIXED_STACK_WIDTH, height=FIXED_STACK_HEIGHT
            ),
            expand=True, 
            constrained=False,
            scale_factor=800, boundary_margin=1500,
            min_scale=0.02, max_scale=3.0,
            on_interaction_end=self.handle_iv_transform
        )

        self.sidebar_notes_label.margin = None

        # Info container on the right to show details of our edges and nodes
        self.sidebar_body.controls.extend([
            self.sidebar_notes_label,
            self.sidebar_notes_column
        ])


        self.content = ft.Stack([
            self.iv,
            ft.Row(
                [self.toggle_sidebar_visibility_button, self.sidebar], 
                spacing=0, expand=True, alignment=ft.MainAxisAlignment.END, 
                vertical_alignment=ft.CrossAxisAlignment.CENTER
            ),
        ], expand=True, alignment=ft.Alignment.CENTER_RIGHT)


        
        
    # Upon first creation, alert users how to add widgets to the stack
    def did_mount(self):
        if self.page.route == "/tutorial":
            return
        if self.data.get('has_shown_new_widget_toast', True) == False:
            self.page.show_dialog(shad.Toast("Drag widgets from the rail to add them to the map.", duration=ft.Duration(seconds=8)))
            self.update_data(**{'has_shown_new_widget_toast': True})
        return
        self.page.run_task(self.transform_iv)
        