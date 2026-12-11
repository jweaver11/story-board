'''
Class for showing all our widgets laid out in a family tree view.
'''

import flet as ft
from models.widget import Widget, WidgetView, Sidebar
from models.views.story import Story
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
from dataclasses import dataclass, field
from contexts.contexts import StoryContext

NODE_LABEL_HEIGHT = 20  # Height of label above each widget img
NODE_IMAGE_SIZE = 150   # Size of the widget image itself
ICON_SIZE = 100         # Size of the placeholder icon if there is no image
NODE_SIZE = NODE_IMAGE_SIZE + NODE_LABEL_HEIGHT

NODE_STACK_PADDING = NODE_SIZE / 2 # Padding around the edges of the stack with offset adjustment

@ft.observable
@dataclass
class Connection:
    source_widget_id: str
    target_widget_id: str
    icon: str = "error"
    color: str = "white"
    notes: str = ""


# Add label to the connection type. Allow changable symbols, colors, styles, etc
@ft.observable
@dataclass
class ConnectionMap(Widget):

    widgets: dict[str, tuple] = field(default_factory=dict) # Widgets on the map, stored as {widget_id: (position_x, position_y)}
    connections: list[Connection] = field(default_factory=list) # Connections between widgets on the map

    # Load our connections from the initial data and convert any dicts to Connection instances
    def __post_init__(self):
        self.connections = [
            Connection(**connection) if isinstance(connection, dict) else connection
            for connection in self.connections
        ]

    # Set the view mode for displaying connections (e.g., curved, zigzag, straight)
    def set_view_mode(self, view_mode: str):
        self.view_mode = view_mode

    # Add a widget to the map at a specified position
    def add_widget(self, widget_id: str, position: tuple):
        self.widgets[widget_id] = position

    # Add a connection between two widgets by their IDs
    def add_connection(self, source_widget_id: str, target_widget_id: str):
        self.connections.append(Connection(source_widget_id,target_widget_id))
        self.notify()

    # Sever all connections to a passed in widget id
    def sever_connections(self, widget_id: str):
        for connection in self.connections[:]:
            if connection.source_widget_id == widget_id or connection.target_widget_id == widget_id:
                self.connections.remove(connection)
        self.notify()


def get_menu_items(set_view_mode: callable) -> list[ft.Control]:

    return [
        ft.Row([ft.Text(f"Views", style=ContextMenuTextStyle())], alignment=ft.MainAxisAlignment.CENTER, margin=ft.Margin.only(bottom=4)),
        shad.MenuItem( 
            "Curved", 
            leading=ft.Icon(ft.Icons.GESTURE, ft.Colors.PRIMARY, size=20),
            on_click=lambda: set_view_mode("curved"),
        ),
        shad.MenuItem(
            "ZigZag",
            leading=ft.Icon(ft.Icons.SHOW_CHART, ft.Colors.PRIMARY, size=20),
            on_click=lambda: set_view_mode("zigzag"),
        ),
        shad.MenuItem(
            "Straight", 
            leading=ft.Icon(ft.Icons.VERTICAL_DISTRIBUTE_OUTLINED, ft.Colors.PRIMARY, size=20),
            on_click=lambda: set_view_mode("straight"),
        ),
        shad.Separator(margin=ft.Margin.symmetric(vertical=4)),
        ft.Row([
            ft.Text("Drag widgets from the rail to add them to the map.",  width=110, text_align=ft.TextAlign.CENTER, style=ContextMenuTextStyle(italic=True, size=12))
        ], alignment=ft.MainAxisAlignment.CENTER)
    ]


def get_icon_menu_items():

    return [
        shad.MenuItem(
            #leading=ft.Icon(ft.Icons.EDIT_NOTE_OUTLINED, color, size=20), 
            content="Open Notes", 
            #on_click=toggle_notes,
        ),
    ]

    async def _new_icon_clicked(e: ft.Event):
        icon_str = e.control.data
        icon = icon_str
        for connection in widget.data['connections']:
            if (connection['source_widget_id'] == source_widget_id and connection['target_widget_id'] == target_widget_id) or (connection['source_widget_id'] == target_widget_id and connection['target_widget_id'] == source_widget_id):
                connection['icon'] = icon_str
                widget.update_data(**{'connections': widget.data['connections']})
        build_icon()
        update()

    def get_icon_options():
        sorted_all_icons = add_all_icons(connection_icons)
        return [
            shad.Button(
                ft.Icon(icon, data.get('color', "primary")),
                on_click=_new_icon_clicked, data=icon_str,
                variant=shad.ButtonVariant.GHOST,
                size=shad.ButtonSize.SM,
            ) for icon_str, icon in sorted_all_icons.items()
        ]

    async def _delete_connection(e: ft.Event):
        for connection in widget.data['connections']:
            if (connection['source_widget_id'] == source_widget_id and connection['target_widget_id'] == target_widget_id) or (connection['source_widget_id'] == target_widget_id and connection['target_widget_id'] == source_widget_id):
                widget.data['connections'].remove(connection)
                widget.update_data(**{'connections': widget.data['connections']})
                widget.build_connection_map()
                widget.update()

    async def _change_icon_color(e: ft.Event):
        color_str = e.control.data
        color = color_str
        for connection in widget.data['connections']:
            if (connection['source_widget_id'] == source_widget_id and connection['target_widget_id'] == target_widget_id) or (connection['source_widget_id'] == target_widget_id and connection['target_widget_id'] == source_widget_id):
                connection['color'] = color_str
                widget.update_data(**{'connections': widget.data['connections']})
        build_icon()
        update()

        for edge in widget.connections_stack.controls:
            if isinstance(edge, widget.ConnectionEdge) and ((edge.source_widget_id == source_widget_id and edge.target_widget_id == target_widget_id) or (edge.source_widget_id == target_widget_id and edge.target_widget_id == source_widget_id)):
                edge.color = color_str
                edge.draw_connection()
                edge.update()
        

    def toggle_icon_popover(e: ft.Event):
        icon_popover.open = not icon_popover.open
        update()
    def toggle_color_popover(e: ft.Event):
        color_popover.open = not color_popover.open
        update()
    def close_popovers(e=None):
        icon_popover.open = False
        color_popover.open = False
        icon_popover.update()
        color_popover.update()

    return [
        color_popover := shad.Popover(
            shad.MenuItem(
                leading=ft.Icon(ft.Icons.COLOR_LENS, data.get('color', "primary"), size=20),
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
                leading=ft.Icon(ft.Icons.LINK, data.get('color', "primary"), size=20),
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
            leading=ft.Icon(ft.Icons.EDIT_NOTE_OUTLINED, color, size=20), 
            content="Open Notes", 
            on_click=toggle_notes,
        ),
        shad.Separator(margin=ft.Margin.symmetric(vertical=4)),
        shad.MenuItem(
            "Delete",
            leading=ft.Icon(ft.Icons.DELETE_OUTLINE_OUTLINED, ft.Colors.ERROR),
            on_click=_delete_connection,
        ),
    ]
       

    
# Class for the nodes for each widget added to the connection map
@ft.component
def WidgetNode(widget_id: str, widget: 'ConnectionMap', ref_widget: Widget, position: tuple, source_widget: str, target_widget: str, set_source_widget: callable, set_target_widget: callable):
        

    # Our displayed content when dragging from widget bank to stack to show as moving feedback
    is_dragging, set_is_dragging = ft.use_state(False)

    is_mac = ft.context.page.platform.is_apple()


    # Start creating a new connection (edge) from this node
    async def start_new_connection(self, e: ft.DragStartEvent):
        set_is_dragging(True)
        set_source_widget(e.control.data)
        
        mouse_cursor = ft.MouseCursor.PRECISE
        #update()


    # Update the visual feedback to follow our mouse as we drag to create a new edge
    async def _update_line(self, e: ft.PointerEvent):
        return
        line: cv.Line = page.overlay[-1].content.shapes[-1]  # Get the last line we added
        line.x2 = e.global_position.x
        line.y2 = e.global_position.y
        page.overlay[-1].update()

    # Creates our new edge (link) between nodes
    async def _create_new_connection(self, e: ft.PointerEvent):
        return
        is_dragging = False

        mouse_cursor = ft.MouseCursor.PRECISE if not is_mac else ft.MouseCursor.GRAB
        update()
        
        # Remove our visual feedback
        #ft.context.page.overlay.pop()
        #page.update() 

        

        # If its an incomplete edge (we didn't end on another node), reset and exit
        if not widget.source_widget or not widget.target_widget:
            widget.source_widget = None
            widget.target_widget = None
            update()
            return  

        #await _stop_highlight()   # Stop any highlighting from the hover that happens when we end our drag on another node
        
        # Don't allow connections to self
        if widget.source_widget.get('id') == widget.target_widget.get('id'): 
            return  
        
        # Create the new connection
        new_connection = {
            'source_widget_id': widget.source_widget.get('id'),
            'target_widget_id': widget.target_widget.get('id'),
            'color': "#FFFFFF",
            'icon': 'link'
        }

        # If the connection already exists, delete it and return
        for connection in widget.data['connections']:
            if (connection['source_widget_id'] == new_connection['source_widget_id'] and connection['target_widget_id'] == new_connection['target_widget_id']) or (connection['source_widget_id'] == new_connection['target_widget_id'] and connection['target_widget_id'] == new_connection['source_widget_id']):
                widget.data['connections'].remove(connection)  # Remove from data
                widget.update_data(**{'connections': widget.data['connections']})
                widget.build_connection_map()
                widget.update()
                return
        
        

        # Save new edget to data with source, target, start, end, and default color
        widget.data['connections'].append(new_connection)
        widget.needs_file_write = True

        # Reset state trackers
        widget.source_widget = None
        widget.target_widget = None

        # Draw this new connection and give it an icon
        widget.connections_stack.controls.append(widget.ConnectionEdge(widget, new_connection))
        widget.connections_stack.controls.append(widget.ConnectionIcon(widget, new_connection))
        widget.connections_stack.update()

    def get_widget_node_menu_items() -> list[ft.Control]:
    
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
                        ref_widget.set_thumnail(encoded_string)
                        close_popovers()

                except Exception:
                    pass 

        # Resets our image to nothing and our button to the placeholder
        async def clear_image(e: ft.Event):
            ref_widget.set_thumnail("")
            close_popovers()
    
            

        async def change_color(e: ft.Event[ft.Control]):
            color = e.control.data
            ref_widget.__setattr__("color", color)
            close_popovers()

        
        

        def toggle_color_popover(e=None):
            set_show_color_popover(not show_color_popover)

        
        def close_popovers(e=None):
            set_show_color_popover(False)

        

        def remove_widget_from_map(e=None):
            widget_id = ref_widget.data.get('id')
            for id in widget.data.get('widgets', {}).keys():   # Remove the node from data
                if id == widget_id:
                    del widget.data['widgets'][id]
                    break
            # Remove all connections involving the widget
            widget.sever_connections(widget_id)
            widget.build_connection_map()
            widget.update()

        def handle_rename(e=None):

            async def confirm_rename(e=None):
                new_title = new_name.value
                await ref_widget.submit_rename(new_name=new_title)
                content = build_content()
                #update()
                #await ref_widget.update_data(**{'title': new_title})

            new_name = shad.Input(
                value=ref_widget.data.get('title', ''),
                autofocus=True, 
                on_submit=confirm_rename,
            )
            ft.context.page.show_dialog(
                shad.Dialog(
                    title=f"Rename {ref_widget.data.get('title', '')}", 
                    content=new_name,
                    # Our two action buttons at the bottom of the dialog
                    actions=[
                        shad.Button("Cancel", on_click=lambda: ft.context.page.pop_dialog(), color=ft.Colors.ERROR, variant=shad.ButtonVariant.OUTLINE, size=shad.ButtonSize.SM),
                        shad.Button("Rename", on_click=confirm_rename, color=ft.Colors.PRIMARY, variant=shad.ButtonVariant.OUTLINE, size=shad.ButtonSize.SM),
                    ],
                )
            )
        
        show_color_popover, set_show_color_popover = ft.use_state(False)

        # color, rename, sever connections, set image, remove from map
        return [
            ft.Row([ft.Text(f"{ref_widget.data.get('title', '')}", style=ContextMenuTextStyle())], alignment=ft.MainAxisAlignment.CENTER, margin=ft.Margin.only(bottom=4)),
            color_popover := shad.Popover(
                shad.MenuItem(
                    leading=ft.Icon(ft.Icons.COLOR_LENS_OUTLINED, ref_widget.data.get('color', 'primary'), size=20),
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
                on_click=handle_rename,
                content="Rename", 
                leading=ft.Icon(ft.Icons.EDIT_OUTLINED, ref_widget.data.get('color', 'primary'), size=20),
            ),
            shad.MenuItem(
                on_click=lambda: widget.sever_connections(ref_widget.data.get('id')),
                content="Sever", 
                leading=ft.Icon(ft.Icons.LINK_OFF_OUTLINED, ref_widget.data.get('color', 'primary'), size=20),
            ),
            shad.MenuItem(
                leading=ft.Icon(ft.Icons.IMAGE_SEARCH_OUTLINED, ref_widget.data.get('color', 'primary'), size=20),
                content="Upload Image",
                on_click=upload_image,
            ),
            shad.MenuItem(
                leading=ft.Icon(ft.Icons.HIDE_IMAGE_OUTLINED, ref_widget.data.get('color', 'primary'), size=20),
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
    def build_content() -> ft.Container:

        def get_icon() -> ft.Icon:
            return widget_icons.get(ref_widget.data.get('tag', 'error'))
            

        drag_handle = ft.GestureDetector(     # GD for moving the node via pan events
            ft.Text(
                ref_widget.data.get('title'), 
                style=ft.TextStyle(NODE_LABEL_HEIGHT, color=ft.Colors.ON_SURFACE, weight=ft.FontWeight.W_500),
                text_align=ft.TextAlign.CENTER,
                max_width=NODE_SIZE,
                overflow=ft.TextOverflow.ELLIPSIS
            ),
            #on_pan_start=_start_drag,
            #on_pan_update=move_widget_node,
            #on_pan_end=_drag_end,
            mouse_cursor=ft.MouseCursor.MOVE if not is_mac else ft.MouseCursor.GRAB,
            drag_interval=20,
        )     
        
        highlight_container = ft.Container(
            width=NODE_IMAGE_SIZE,  # Always be the image size + offset border
            height=NODE_IMAGE_SIZE,
            shape=ft.BoxShape.CIRCLE,
            border=ft.Border.all(1, ref_widget.data.get('color')),
            shadow=STACK_ITEM_UNHIGHLIGHT_SHADOW(ref_widget.data.get('color')),
            bgcolor=ft.Colors.SURFACE,
            content=ft.Image(
                ref_widget.data.get('images', [])[0], 
                expand=True, 
                gapless_playback=True,
                fit=ft.BoxFit.COVER,
                border_radius=ft.BorderRadius.all(NODE_IMAGE_SIZE / 2)
            ) if ref_widget.data.get('images', [])[0] else
            ft.Icon(get_icon(), ref_widget.data.get('color'), size=ICON_SIZE), # Icon placeholder
        )     

        content=build_content(),    

    return ft.GestureDetector(
        #on_enter=_highlight,
        #on_exit=_stop_highlight,
        #on_pan_start=start_new_connection,   # Show line to follow mouse
        #on_pan_update=_update_line,   # Update line to follow mouse
        #on_pan_end=_create_new_connection,  # Create the new connection when dragging ends (or remove it if it already exists)
        left=position[0],
        top=position[1],
        animate_position=ft.Animation(250, ft.AnimationCurve.FAST_LINEAR_TO_SLOW_EASE_IN),
        offset=ft.Offset(-0.5, -0.5),
        width=NODE_SIZE, 
        mouse_cursor=ft.MouseCursor.PRECISE,
        #data={'id': widget_id, 'position': position, 'widget_id': widget_id},   
        drag_interval=20,
        content=shad.ContextMenu(
            ft.Column(
                width=NODE_SIZE,    # Pad for border radius
                height=NODE_SIZE,   # Pad for border radius
                tight=True,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=0,
                controls=[
                    #drag_handle,
                    #highlight_container     
                ]
            ),
            get_widget_node_menu_items()
        )
    )


    # Highlight our widgetacter node when we hover over it
    async def _highlight(self, e=None):
        ''' When we hover over a widgetacter node, we want to highlight it and show its connections '''
        if widget.source_widget:
            widget.target_widget = e.control.data
        highlight_container.shadow = STACK_ITEM_HIGHLIGHT_SHADOW(ref_widget.data.get('color'))
        update()

    # Stop highlighting our widgetacter node when we stop hovering over it. Ignore if we're dragging
    async def _stop_highlight(self, e=None):
        ''' When we stop hovering over a widgetacter node, we want to stop highlighting it '''
        if is_dragging:
            return
        if widget.target_widget:
            widget.target_widget = None
        highlight_container.shadow = STACK_ITEM_UNHIGHLIGHT_SHADOW(ref_widget.data.get('color'))
        update()

    async def _start_drag(self, e: ft.DragStartEvent):
        is_dragging = True
        if is_mac == True:
            drag_handle.mouse_cursor = ft.MouseCursor.GRABBING
            drag_handle.update()
        
    # Moves our widgetacter node or feedback on the stack
    async def move_widget_node(self, e: ft.DragUpdateEvent):
            
        left += e.local_delta.x
        top += e.local_delta.y

        # Clamp
        if left < NODE_STACK_PADDING + STACK_CUSHION: 
            left = NODE_STACK_PADDING + STACK_CUSHION 
        elif left > FIXED_STACK_WIDTH - NODE_STACK_PADDING - STACK_CUSHION:
            left = FIXED_STACK_WIDTH - NODE_STACK_PADDING - STACK_CUSHION
        if top < NODE_STACK_PADDING + STACK_CUSHION:
            top = NODE_STACK_PADDING + STACK_CUSHION
        elif top > FIXED_STACK_HEIGHT - NODE_STACK_PADDING - STACK_CUSHION:
            top = FIXED_STACK_HEIGHT - NODE_STACK_PADDING - STACK_CUSHION
        
        update()

        # Update the data in real time, but don't call a save until done dragging
        widget.data['widgets'][widget_id] = (left, top)
        
        # Update our controls on the stack
        for ctrl in widget.connections_stack.controls:

            # Redraw the edges
            if isinstance(ctrl, widget.ConnectionEdge):
                if (ctrl.source_widget_id == widget_id or ctrl.target_widget_id == widget_id):
                    ctrl.draw_connection()
                    ctrl.update()

            # Update the icons positions
            elif isinstance(ctrl, widget.ConnectionIcon):
                if (ctrl.source_widget_id == widget_id or ctrl.target_widget_id == widget_id):
                    ctrl.set_position()

    # Handles when we stop dragging
    async def _drag_end(self, e: ft.DragEndEvent[ft.GestureDetector]):
        is_dragging = False
        if is_mac == True:
            e.control.mouse_cursor = ft.MouseCursor.GRAB
            update()
        
        # Update our positional data
        widget.update_data(**{'widgets': widget.data['widgets']})
                

# Just for drawing the connection on the canvas, and icon on the stack
@ft.component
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
        
# ConnectionIcon represents an interactive icon for a connection between two widgets in the ConnectionMap.
@ft.component
def ConnectionIcon(connection: Connection, start_position: tuple, end_position: tuple):     

    async def toggle_notes(e=None):
        set_show_notes(not show_notes)
        await notes_text_ref.current.focus()

    # State tracking
    is_highlighting, set_is_highlighting = ft.use_state(False)  # Highlight when hovering over this icon
    show_notes, set_show_notes = ft.use_state(False)    # Showing notes popover
    notes_text_ref = ft.use_ref(ft.Ref(shad.Textarea()))    # Ref for notes textarea

    # Text area for our notes in the popover
    notes_text = shad.Textarea(
        value=connection.notes, 
        on_blur=lambda: connection.__setattr__('notes', notes_text_ref.current.value), 
        width=300, autofocus=True,
        label=ft.Row([
            ft.Text("Notes"), 
            shad.Button(
                ft.Icon(ft.Icons.CLOSE, ft.Colors.OUTLINE, size=16), 
                height=24, size=shad.ButtonSize.SM, variant=shad.ButtonVariant.GHOST, 
                on_click=toggle_notes, gap=0
            )
        ], width=300, alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
        resizable=False,
    )

    # Popover for displaying and editing notes
    notes_popover = shad.Popover(
        ft.Container(width=2),  # Just some non-blank content
        notes_text,
    )

    # Get the start and end positions of the connection in the widget map
    if not start_position or not end_position:
        print("Could not find start or end position for connection")
        return

    # Calc positions for offset the label at the top of the node so we go to middle of the image/icon
    sp = (start_position[0], start_position[1] + NODE_LABEL_HEIGHT)
    ep = (end_position[0], end_position[1] + NODE_LABEL_HEIGHT)
    mp = ((sp[0] + ep[0]) / 2, (sp[1] + ep[1]) / 2) 


    return ft.GestureDetector(
        data=connection,
        on_enter=lambda: set_is_highlighting(True),
        on_exit=lambda: set_is_highlighting(False),
        offset = ft.Offset(-0.5, -0.5),
        mouse_cursor=ft.MouseCursor.CLICK,
        tooltip = Tooltip(message=connection.notes),
        left=mp[0],     
        top=mp[1],
        content=shad.ContextMenu(
            ft.Row([
                ft.Container(
                    ft.Icon(all_icons.get(connection.icon, ft.Icons.ERROR), connection.color, size=30),
                    shape=ft.BoxShape.CIRCLE,
                    bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
                    padding=ft.Padding.all(6),
                    margin=ft.Margin.only(left=2),   # Offset the width of 2 from the popover
                    shadow=STACK_ITEM_HIGHLIGHT_SHADOW(connection.color) if is_highlighting else None
                ),
                notes_popover
            ], spacing=0),
            get_icon_menu_items(),
            open_on_tap=True
        )
    )

    
# Called after any changes happen to the data that need to be reflected in the UI
@ft.component
def ConnectionMapView(connection_map: ConnectionMap):
    ''' Reloads/Rebuilds our widget based on current data '''


    # Adds the widget to the stack if its not there
    def accept_drag(e: ft.DragTargetEvent):
        ''' Accepts a drag to add the widget to the connection map'''
        
        draggable = e.page.get_control(e.src_id)
        widget_id = draggable.data

        # Protect against folders dragged in
        if not isinstance(widget_id, str):
            ft.context.page.show_dialog(shad.Toast("Folders cannot be added onto the map.", duration=ft.Duration(seconds=8)))
            return

        # Protect against widgets already on the map
        if widget_id in connection_map.data['widgets']:
            ft.context.page.show_dialog(shad.Toast("Widget is already on the map.", duration=ft.Duration(seconds=8)))
            return

        widget = story.get_widget_by_id(widget_id)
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

        connection_map.add_widget(widget_id, new_position)

        
    # State tracking
    add_widget_position, set_add_widget_position = ft.use_state((NODE_STACK_PADDING, NODE_STACK_PADDING))   # Position for adding new widget
    source_widget, set_source_widget = ft.use_state("")   # Source widget id for establishing new connection
    target_widget, set_target_widget = ft.use_state("")   # Target widget id for establishing new connection
    feedback_start_position, set_feedback_start_position = ft.use_state((NODE_STACK_PADDING, NODE_STACK_PADDING))   # Feedback when creating a new connection
    feedback_end_position, set_feedback_end_position = ft.use_state((NODE_STACK_PADDING, NODE_STACK_PADDING))   # Feedback when creating a new connection

    # Grab story context
    story: Story = ft.use_context(StoryContext) 

    # Holds our widget nodes, icons, and edge canvases that draw the connections
    connections_stack = ft.Stack([], width=FIXED_STACK_WIDTH, height=FIXED_STACK_HEIGHT)

    # Go through connections and add
    for connection in connection_map.connections[::-1]:

        # Clean up outdated connections from widgets that may have been deleted
        source_widget(story.get_widget_by_id(connection.source_widget_id))
        target_widget(story.get_widget_by_id(connection.target_widget_id))
        if not source_widget or not target_widget:  
            connection_map.connections.remove(connection)
            continue

        start_position = connection_map.widgets.get(connection.source_widget_id)
        end_position = connection_map.widgets.get(connection.target_widget_id)
        if not start_position or not end_position:
            print("Error finding position for connection:")
            continue

        # Add the edge (line) between widgets and icon to represent the connection
        #connections_stack.controls.append(ConnectionEdge(connection_map, connection))
        connections_stack.controls.append(ConnectionIcon(connection, start_position, end_position))

    # Go through our data and add nodes of all our widgets
    for widget_id, position in connection_map.widgets.items():

        # Grab the reference widget for this node, and remove it from the map if it no longer exists
        ref_widget = story.get_widget_by_id(widget_id)
        if ref_widget is None:
            connection_map.widgets.pop(widget_id, None)
            continue

        connections_stack.controls.append(WidgetNode(widget_id, connection_map, ref_widget, position))

    # Drag target on top to allow new widgets to be dropped onto the map
    connections_stack.controls.append(
        ft.DragTarget(
            ft.Container(expand=True, ignore_interactions=True),
            expand=True, group="widgets",
            on_accept=accept_drag,
        ),
    )

    # Feedback canvas that sits on top
    connections_stack.controls.append(
        ft.Container(
            cv.Canvas([
                cv.Line(
                    feedback_start_position[0], feedback_start_position[1], 
                    feedback_start_position[1], feedback_end_position[1], 
                    ft.Paint("#FFFFFF", stroke_width=3, style="stroke")
                )
            ], expand=True), 
            expand=True, ignore_interactions=True
        )
    )

    

    # Interactive viewer to hold the stack for UI manipulation
    iv = ft.InteractiveViewer(
        content=shad.ContextMenu(
            content=ft.Stack([
                ft.Container(   # BG Image
                    image=ft.DecorationImage("flow_chart_background.png", repeat=ft.ImageRepeat.REPEAT),
                    expand=True, border_radius=4, width=FIXED_STACK_WIDTH, height=FIXED_STACK_HEIGHT, 
                ),
                connections_stack,
            ]),
            items=get_menu_items(connection_map.set_view_mode),
            expand=True,
            width=FIXED_STACK_WIDTH, height=FIXED_STACK_HEIGHT
        ),
        expand=True, 
        constrained=False,
        scale_factor=800, boundary_margin=1500,
        min_scale=0.02, max_scale=3.0,
    )

    #connection_map.sidebar_notes_label.margin = None

    # Set our mounted function
    ft.on_mounted(lambda: did_mount(connection_map))
    sidebar_width, set_sidebar_width = ft.use_state(0)

    return WidgetView(
        connection_map,  
        ft.Stack([
            iv,
            Sidebar(connection_map, sidebar_width)
        ], expand=True, alignment=ft.Alignment.CENTER_RIGHT),
        padding=0,
        on_size_change=lambda e: set_sidebar_width(e.width/4),
        size_change_interval=50,
    )

# TODO: Add feedback canvas on the stack normally, not in overlay
# use memo for connections, icons, and nodes


    
    
# Upon first creation, alert users how to add widgets to the stack
def did_mount(connection_map: ConnectionMap):
    if ft.context.page.route == "/tutorial":
        return
    if connection_map.has_shown_new_widget_toast == False:
        ft.context.page.show_dialog(shad.Toast("Drag widgets from the rail to add them to the map.", duration=ft.Duration(seconds=8)))
        connection_map.has_shown_new_widget_toast = True
    return
    