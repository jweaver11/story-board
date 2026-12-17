''' Class for the Plot Chart widget, works similar to a flow chart'''

import flet as ft
from models.views.story import Story
from models.widget import Widget, WidgetView, Sidebar
from styles.text_fields import SmallTextField, TextField
import flet.canvas as cv
from styles.colors import colors
import asyncio
from contexts.constants import FIXED_STACK_WIDTH, FIXED_STACK_HEIGHT, FIXED_STACK_PADDING
import uuid
from styles.text_fields import NoLabelTextField
import flet_shadcn_ui as shad
import math
from styles.text_styles import ContextMenuTextStyle
from contexts.constants import STACK_CUSHION, EDGE_PAINT, STACK_ITEM_HIGHLIGHT_SHADOW, STACK_ITEM_UNHIGHLIGHT_SHADOW
from dataclasses import dataclass, field
from styles.search_bar import RelevantCharactersSearchBar
from styles.sidebar_notes import NotesColumn
from utils.clamp import clamp_position

NODE_WIDTH = 200
NODE_HEIGHT = 200

NODE_STACK_PADDING = NODE_WIDTH / 2

CONNECTOR_WIDTH = 16
CONNECTOR_HEIGHT = 30

NODE_BG_COLOR = ft.Colors.SURFACE_CONTAINER_HIGHEST
CONNECTOR_COLOR = ft.Colors.GREY_800
EDGE_COLOR = ft.Colors.WHITE

# Offsets for the feedback
FEEDBACK_OFFSET_X = (NODE_WIDTH / 2)    # Only as wide as the image
FEEDBACK_OFFSET_Y = (NODE_HEIGHT / 2)    # Img + label height


@ft.observable
@dataclass
class Node:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    label: str = ""
    description: str = ""
    left: int = NODE_STACK_PADDING
    top: int = NODE_STACK_PADDING

@ft.observable
@dataclass
class Edge:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    source: str = ""
    target: str = ""

@ft.observable
@dataclass
class PlotChart(Widget):

    tag: str = "plot_chart"
    view_mode: str = "curved"

    # List of all nodes in the plot chart
    nodes: dict[str, Node] = field(default_factory=dict)

    # List of all edges (connections) between nodes
    edges: list[Edge] = field(default_factory=list)

    # ID's of relevant characters
    relevant_characters: list[str] = field(default_factory=list)  

    # Load our connections from the initial data and convert any dicts to Connection instances
    def __post_init__(self):
        self.nodes = {
            node_id: Node(**node_data) if isinstance(node_data, dict) else node_data
            for node_id, node_data in self.nodes.items()
        }
        self.edges = [
            Edge(**edge_data) if isinstance(edge_data, dict) else edge_data
            for edge_data in self.edges
        ]

    # Creates our node with given title if unique
    def create_node(self, left: int, top: int):

        # Default label
        label = f"Event {len(self.nodes) + 1}"

        # Clamp
        left = clamp_position(left, FIXED_STACK_WIDTH, NODE_WIDTH // 2 + STACK_CUSHION)
        top = clamp_position(top, FIXED_STACK_HEIGHT, NODE_HEIGHT // 2 + STACK_CUSHION)

        new_node = Node(label=label, left=left, top=top)
        self.nodes[new_node.id] = new_node

    def create_edge(self, source: str, target: str):
        new_edge = Edge(source=source, target=target)
        self.edges.append(new_edge)

    def delete_node(self, node_id: str):
        if node_id in self.nodes:
            del self.nodes[node_id]
            self.sever_edges(node_id)

    def sever_edges(self, node_id: str):
        for edge in self.edges[:]:
            if edge.source == node_id or edge.target == node_id:
                self.edges.remove(edge)
        self.notify()

    # Class for handling all node logic
    class Node(ft.GestureDetector): 

        # Opens a menu with our options when right clicking a node
        def node_menu_options(self) -> list[shad.MenuItem]:

            def sever_connections(e=None):
                # Logic to sever connections for this node
                node_id = self.data.get('id', '')
                self.widget.data['edges'] = [
                    edge for edge in self.widget.data.get('edges', [])
                    if edge.get('source', '') != node_id and edge.get('target', '') != node_id
                ]
                self.widget.edge_stack.controls = [
                    shape for shape in self.widget.edge_stack.controls
                    if not (isinstance(shape, self.widget.Edge) and (shape.source_node == node_id or shape.target_node == node_id))
                ]
                self.widget.update_data(**{'edges': self.widget.data.get('edges', [])})
                self.widget.update()
            
            return [
                ft.Row([ft.Text(f"{self.data.get('label', '')}", style=ContextMenuTextStyle())], alignment=ft.MainAxisAlignment.CENTER, margin=ft.Margin.only(bottom=4)),
                shad.MenuItem(
                    on_click=sever_connections,
                    content="Sever", 
                    leading=ft.Icon(ft.Icons.LINK_OFF_OUTLINED, ft.Colors.PRIMARY, size=20),
                ),
                shad.Separator(margin=ft.Margin.symmetric(vertical=4)),
                shad.MenuItem(
                    on_click=self.delete_clicked,
                    content="Delete",
                    leading=ft.Icon(ft.Icons.DELETE_OUTLINE_ROUNDED, ft.Colors.ERROR, size=20),
                )
            ] 

            
          
        
    # Class for the Edges/Links between our nodes that show up as a line on the stack
    class OldEdge(cv.Canvas):
        def __init__(self, widget: 'PlotChart', data: dict):
            self.source_node = data.get('source')
            self.target_node = data.get('target')
            self.widget = widget

            super().__init__(
                shapes=[],
                width=FIXED_STACK_WIDTH,
                height=FIXED_STACK_HEIGHT
            )

        def build(self):
            self.content = ft.Container(width=FIXED_STACK_WIDTH, height=FIXED_STACK_HEIGHT, ignore_interactions=True)
            self.draw_edge()

        def draw_edge(self):
            self.start_position = None
            self.end_position = None

            # Go find our start and end position based on the node data
            for node_data in self.widget.data.get('nodes', []):
                if node_data.get('id') == self.source_node:
                    self.start_position = node_data.get('position', (0, 0))
                elif node_data.get('id') == self.target_node:
                    self.end_position = node_data.get('position', (0, 0))

            # Catch errors
            if not self.start_position or not self.end_position:
                return

            # Unpack into local vars so we don't mutate the stored tuples
            start_x, start_y = self.start_position
            end_x, end_y = self.end_position


            # Straight edges between nodes
            if self.widget.data.get('view_mode', '') == "straight":
                # Adjust for in/out nodes
                if start_x < end_x:
                    start_x += NODE_WIDTH / 2
                    end_x -= NODE_WIDTH / 2
                else:
                    end_x += NODE_WIDTH / 2
                    start_x -= NODE_WIDTH / 2

                # Three lines for the glow effect around the edge
                self.shapes = [
                    cv.Line(start_x, start_y, end_x, end_y, paint=EDGE_PAINT.get('line')),
                    cv.Line(start_x, start_y, end_x, end_y, paint=EDGE_PAINT.get('highlight')),
                    cv.Line(start_x, start_y, end_x, end_y, paint=EDGE_PAINT.get('shadow')),
                ]

            # ZigZags between nodes
            elif self.widget.data.get('view_mode', '') == "zigzag":
                mid_x = (start_x + end_x) / 2

                # Three lines for the glow effect around the edge
                self.shapes = [

                    # Line
                    cv.Path(
                        paint=EDGE_PAINT.get('line'),
                        elements=[
                            cv.Path.MoveTo(start_x, start_y),
                            cv.Path.LineTo(mid_x, start_y),
                            cv.Path.LineTo(mid_x, end_y),
                            cv.Path.LineTo(end_x, end_y),
                        ]
                    ),

                    # Highlight
                    cv.Path(
                        paint=EDGE_PAINT.get('highlight'),
                        elements=[
                            cv.Path.MoveTo(start_x, start_y),
                            cv.Path.LineTo(mid_x, start_y),
                            cv.Path.LineTo(mid_x, end_y),
                            cv.Path.LineTo(end_x, end_y),
                        ]
                    ),

                    # Shadow
                    cv.Path(
                        paint=EDGE_PAINT.get('shadow'),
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
                start_x += direction * NODE_WIDTH / 2
                end_x -= direction * NODE_WIDTH / 2
                handle_length = max(abs(end_x - start_x) / 2, CONNECTOR_WIDTH)
                self.shapes = [

                    # Line
                    cv.Path(
                        paint=EDGE_PAINT.get('line'),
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
                        paint=EDGE_PAINT.get('highlight'),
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
                        paint=EDGE_PAINT.get('shadow'),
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

# Produces a canvas to draw our connection on the stack
@ft.component
def EdgeView(source_node: Node, target_node: Node, view_mode: str) -> ft.Container:
        
    # Draws our connection between our two widgetacter Nodes based on position
    def draw_connection():

        # Grab our start and end positions from the source and target nodes
        start_x = source_node.left
        start_y = source_node.top
        end_x = target_node.left
        end_y = target_node.top

        # Grab our three paints
        line_paint = EDGE_PAINT.get('line').copy()
        highlight_paint = EDGE_PAINT.get('highlight').copy()
        shadow_paint = EDGE_PAINT.get('shadow').copy()

        # Update the colors
        highlight_opacity = float(str(highlight_paint.color).split(',')[-1])
        shadow_opacity = float(str(shadow_paint.color).split(',')[-1])
        line_paint.color = EDGE_COLOR
        highlight_paint.color = ft.Colors.with_opacity(highlight_opacity, EDGE_COLOR)
        shadow_paint.color = ft.Colors.with_opacity(shadow_opacity, EDGE_COLOR)

        # Adjust for offsets and connectors
        if start_x < end_x:
            start_x += NODE_WIDTH / 2 - 2
            end_x -= NODE_WIDTH / 2 - 2
        else:
            end_x += NODE_WIDTH / 2 - 2
            start_x -= NODE_WIDTH / 2 - 2

        # Straight edges between nodes
        if view_mode == "straight":
            
            # Three lines for the glow effect around the edge
            return [
                cv.Line(start_x, start_y, end_x, end_y, paint=line_paint),
                cv.Line(start_x, start_y, end_x, end_y, paint=highlight_paint),
                cv.Line(start_x, start_y, end_x, end_y, paint=shadow_paint),
            ]

        # ZigZags between nodes
        elif view_mode == "zigzag":
            mid_x = (start_x + end_x) / 2
            # Three lines for the glow effect around the edge
            return [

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
            
            return [
            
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

    return ft.Container(
        ignore_interactions=True,
        content=cv.Canvas(
            shapes=draw_connection(),
            width=FIXED_STACK_WIDTH,
            height=FIXED_STACK_HEIGHT
        )
    )

@ft.component
def NodeConnector(
    node: Node,
    side: str,

    # State
    source: str,
    target: str,
    set_source: callable,
    set_target: callable,

    # State feedback refs
    fsp: ft.Ref, 
    fep: ft.Ref,
    set_feedback_start_position: callable,
    set_feedback_end_position: callable,
    create_edge: callable,
     
):

    def handle_enter_connector(e: ft.PointerEvent[ft.GestureDetector]):
        ''' Highlight the connector when we enter it, and set it as the target node if we're dragging from another node.'''
        
        if source:   
            set_target(node.id)
        set_highlighting(True)

    def handle_exit_connector(e: ft.PointerEvent[ft.GestureDetector]):
        ''' Set us as not the target node and stop highlighting'''
        return
        self.widget.target_node = None
        e.control.content.shadow = None
        e.control.update()
        self.handle_enter_node()    # Call enter to re-set the state tracking if we are dragging

    # Creates our new edge (link) between nodes
    def _create_new_edge(e: ft.PointerEvent[ft.GestureDetector]):
        
        return
        
        # Remove our visual feedback
        self.page.overlay.pop()
        self.page.update()

        # If its an incomplete edge (we didn't end on another node), reset and exit
        if not self.widget.source_node or not self.widget.target_node:
            self.widget.source_node = None
            self.widget.target_node = None
            handle_exit_connector(e)   # Stops the highlight
            return  
        
        # Don't allow connections to self
        if self.widget.source_node == self.widget.target_node:    # Don't allow connections to self
            return  
        
        # If the edge already exists, delete it
        for edge_data in self.widget.data.get('edges', []):
            if (edge_data.get('source', '') == self.widget.source_node and edge_data.get('target', '') == self.widget.target_node) or (edge_data.get('source', '') == self.widget.target_node and edge_data.get('target', '') == self.widget.source_node):
                self.widget.data['edges'].remove(edge_data)
                self.widget.needs_file_write = True
                # Reset state trackers
                self.widget.source_node = None
                self.widget.target_node = None
                #self.widget.source_side = None
                #self.widget.target_side = None
                # Reload
                source_node = edge_data['source']
                target_node = edge_data['target']

                # Remove from edge canvas
                for edge in self.widget.edge_stack.controls:
                    if not isinstance(edge, self.widget.Edge):
                        continue
                    if edge.source_node == source_node and edge.target_node == target_node:
                        self.widget.edge_stack.controls.remove(edge)
                        #print("Removing edge from canvas")
                        break
                    if edge.source_node == target_node and edge.target_node == source_node:
                        self.widget.edge_stack.controls.remove(edge)
                        #print("Removing edge from canvas")
                        break
                    
                self.widget.update_data(**{'edges': self.widget.data.get('edges', [])})
                self.widget.update()
                return   

        # Save new edget to data with source, target, start, end, and default color
        self.widget.data['edges'].append({
            'source': self.widget.source_node,
            'target': self.widget.target_node,
        })
        self.widget.update_data(**{'edges': self.widget.data.get('edges', [])})   # Update our data with the new edge

        # Reset state trackers
        self.widget.source_node = None
        self.widget.target_node = None

        # Re-render page to show new edge
        handle_exit_connector(e)   # Stops the highlight

        # Add edge to the canvas
        self.widget.edge_stack.controls.append(
            self.widget.Edge(
                self.widget,
                self.widget.data.get('edges')[-1]
            )
        )
        self.widget.edge_stack.update()

        

    # Update our state trackers for new edges and show visual feedback
    async def start_new_edge(e: ft.PointerEvent[ft.Control]):
        # Set our feedbacks start and end to the same starting point
        #fsp.current = (node.left + e.local_position.x - FEEDBACK_OFFSET_X, node.left + e.local_position.y - FEEDBACK_OFFSET_Y)
        #fep.current = (node.top + e.local_position.x - FEEDBACK_OFFSET_X, node.top + e.local_position.y - FEEDBACK_OFFSET_Y)
        #set_feedback_start_position((fsp.current[0], fsp.current[1]))
        set_source(node.id)
        return
        self.widget.source_node = e.control.data
        #self.widget.source_side = e.control.data.get('side')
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
    async def _update_line(e: ft.PointerEvent):
        return
        line: cv.Line = self.page.overlay[-1].content.shapes[-1]  # Get the last line we added
        line.x2 = e.global_position.x
        line.y2 = e.global_position.y
        self.page.overlay[-1].update()

    # State
    highlighting, set_highlighting = ft.use_state(False)
    is_connecting, set_is_connecting = ft.use_state(False)

    return ft.GestureDetector(
        ft.Container(
            ft.Icon(
                ft.Icons.KEYBOARD_ARROW_LEFT_OUTLINED if side == "right" else ft.Icons.KEYBOARD_ARROW_RIGHT_OUTLINED, 
                ft.Colors.PRIMARY, size=CONNECTOR_WIDTH - 2,
            ), 
            height=CONNECTOR_HEIGHT, 
            width=CONNECTOR_WIDTH, 
            border_radius=40, 
            bgcolor=CONNECTOR_COLOR,
            shadow=ft.BoxShadow(10, 20, ft.Colors.with_opacity(0.25, ft.Colors.WHITE)) if highlighting or is_connecting else None
        ), 
        mouse_cursor=ft.MouseCursor.PRECISE,
        on_enter=handle_enter_connector,  
        on_pan_start=start_new_edge,   
        on_pan_update=_update_line,   
        on_pan_end=_create_new_edge,  
        on_exit=handle_exit_connector,  
        drag_interval=20,
        left=0 if side == "left" else None,
        right=0 if side == "right" else None,
    )
    

@ft.component
def NodeView(
    node: Node, 
    
    # State
    source: str,
    target: str,
    set_source: callable,
    set_target: callable,

    # Feedback for creating new edges
    set_feedback_start_position: callable,
    set_feedback_end_position: callable,

    # Other callables
    delete_node: callable,
    create_edge: callable,

) -> ft.Stack:

    print("NodeView")

    # Moves the node on the stack and updates the drawing that connects the edges
    def move_node(e: ft.DragUpdateEvent):
        
        # Update us visually
        new_left = left + e.local_delta.x
        new_top = top + e.local_delta.y

        # Clamp
        new_left = clamp_position(new_left, FIXED_STACK_WIDTH, NODE_WIDTH // 2 + STACK_CUSHION)
        new_top = clamp_position(new_top, FIXED_STACK_HEIGHT, NODE_HEIGHT // 2 + STACK_CUSHION)

        # Set and update
        set_left(new_left)
        set_top(new_top)
        node.left = new_left
        node.top = new_top

        ## Update data - Edge needs this to redraw as we drag, so we can't wait until drag is over
        #for node in self.widget.data.get('nodes', []):
            #if node.get('id', '') == self.data.get('id', ''):
                #node['position'] = (self.left, self.top)
                #break
        # Redraw any relevant edges
        #for edge in self.widget.edge_stack.controls:
            #if isinstance(edge, self.widget.Edge) and (edge.source_node == self.data.get('id', '') or edge.target_node == self.data.get('id', '')):
                #edge.draw_edge()   
                #edge.update()

    def handle_enter_node(e=None):
        ''' Highlight the node when mouse enters it and set it correctly '''
        if source:
            set_target(node.id)
        set_highlighting(True)

    def handle_exit_node(e=None):
        ''' Remove the highlight from the node when mouse exits it, and unmark us as a target '''
        if target == node.id:
            set_target('')
        set_highlighting(False)
                

    # State
    left, set_left = ft.use_state(node.left)
    top, set_top = ft.use_state(node.top)
    highlighting, set_highlighting = ft.use_state(False)
    is_dragging, set_is_dragging = ft.use_state(False)
    is_mac = ft.context.page.platform.is_apple()

    # Feedback start and end positions for connection lines that we can track
    fsp = ft.use_ref(None)
    fep = ft.use_ref(None)

    # Text field for editing the node's description
    description_ctrl = SmallTextField(
        node.description,
        on_change=lambda e: node.__setattr__('description', e.control.value),
        expand=True
    )

    label_tf = NoLabelTextField(
        value=node.label,
        on_blur=lambda e: node.__setattr__('label', e.control.value),
        text_align=ft.TextAlign.CENTER,
        margin=ft.Margin.only(top=12),
    )

    highlight_ctrl = ft.Container(
        expand=True, 
        bgcolor=NODE_BG_COLOR,
        border_radius=8, 
        padding=ft.Padding.only(top=0, bottom=8, left=8, right=8),
        alignment=ft.Alignment.TOP_CENTER,
        left=CONNECTOR_WIDTH / 2, 
        right=CONNECTOR_WIDTH / 2, 
        top=0, 
        bottom=0,
        shadow=STACK_ITEM_HIGHLIGHT_SHADOW(ft.Colors.with_opacity(0.25, ft.Colors.WHITE), 0) if highlighting or is_dragging else None,
        content=ft.Column([
            label_tf,      # Title text field
            ft.Divider(ft.Colors.SURFACE_CONTAINER_LOW, 2),     # Divider between title and description
            description_ctrl,  # Description text field
        ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=6),
    )

    
    drag_handle = ft.GestureDetector(     # GD for moving the node via pan events
        ft.Icon(ft.Icons.REMOVE, ft.Colors.OUTLINE),
        on_pan_start=lambda: set_is_dragging(True),
        on_pan_update=move_node,
        on_pan_end=lambda: set_is_dragging(False),
        #on_pan_end=save_position,
        mouse_cursor=ft.MouseCursor.MOVE if not is_mac else ft.MouseCursor.GRAB,
        drag_interval=20,
        top=0, 
        offset=ft.Offset(0, -0.25)
    )

    return ft.GestureDetector(
        left=left,
        top=top,
        width=NODE_WIDTH, 
        height=NODE_HEIGHT,
        on_enter=handle_enter_node, 
        on_exit=handle_exit_node,
        offset=ft.Offset(-0.5, -0.5),   # So we sit in the middle of our actual position
        animate_position=ft.Animation(250, ft.AnimationCurve.FAST_LINEAR_TO_SLOW_EASE_IN),
        content=shad.ContextMenu(
            #items=self.node_menu_options(),
            content=ft.Stack(   # Stack to hold our connectors and node
                alignment=ft.Alignment.CENTER, 
                clip_behavior=ft.ClipBehavior.NONE,
                controls=[
                    highlight_ctrl,
                    drag_handle,
                    NodeConnector(node, "left", set_source, set_target, fsp, fep, set_feedback_start_position, set_feedback_end_position, create_edge),
                    NodeConnector(node, "right", set_source, set_target, fsp, fep, set_feedback_start_position, set_feedback_end_position, create_edge),
                ]
            ),
        )
    )

@ft.component
def PlotChartView(plot_chart: PlotChart, story: Story):

    print("PlotChartView")

    def get_new_node_menu_options() -> list[ft.Control]:
        return [
            ft.Row([ft.Text(f"{plot_chart.title}", style=ContextMenuTextStyle())], alignment=ft.MainAxisAlignment.CENTER, margin=ft.Margin.only(bottom=4)),
            shad.MenuItem(
                "New Event",
                leading=ft.Icon(ft.Icons.ADD_CIRCLE_OUTLINE_OUTLINED, ft.Colors.PRIMARY, size=20),
                on_click=lambda: plot_chart.create_node(new_item_position.current.x, new_item_position.current.y),
            ),
            shad.Separator(margin=ft.Margin.symmetric(vertical=4)),
            ft.Row([ft.Text(f"Views", style=ContextMenuTextStyle())], alignment=ft.MainAxisAlignment.CENTER, margin=ft.Margin.only(bottom=4)),
            shad.MenuItem(
                "Curved", data="curved",
                leading=ft.Icon(ft.Icons.GESTURE, ft.Colors.PRIMARY, size=20),
                on_click=lambda: plot_chart.__setattr__('view_mode', 'curved'),
            ),
            shad.MenuItem(
                "ZigZag", data="zigzag",
                leading=ft.Icon(ft.Icons.SHOW_CHART, ft.Colors.PRIMARY, size=20),
                on_click=lambda: plot_chart.__setattr__('view_mode', 'zigzag'),
            ),
            shad.MenuItem(
                "Straight", data="straight",
                leading=ft.Icon(ft.Icons.VERTICAL_DISTRIBUTE_OUTLINED, ft.Colors.PRIMARY, size=20),
                on_click=lambda: plot_chart.__setattr__('view_mode', 'straight'),
            ),
        ]

    # Set the position for new items
    def set_position(e: ft.HoverEvent):
        new_item_position.current = e.local_position

    # State
    new_item_position = ft.use_ref(None)
    source, set_source = ft.use_state('')   # Source widget id for establishing new connection
    target, set_target = ft.use_state('')   # Target widget id for establishing new connection
    feedback_start_position, set_feedback_start_position = ft.use_state(None)   # Feedback when creating a new connection
    feedback_end_position, set_feedback_end_position = ft.use_state(None)   # Feedback when creating a new connection

    node_ctrls = ft.use_memo(
        lambda: [
            NodeView(
                node, 
                source, 
                target, 
                set_source, 
                set_target,
                set_feedback_start_position,
                set_feedback_end_position,
                plot_chart.delete_node,
                plot_chart.create_edge,
            ) for node in plot_chart.nodes.values()
        ],
        dependencies=plot_chart.nodes
    )

    edge_ctrls = ft.use_memo(
        lambda: [
            EdgeView(
                plot_chart.nodes.get(edge.source),
                plot_chart.nodes.get(edge.target),
                plot_chart.view_mode
            ) for edge in plot_chart.edges
        ],
        dependencies=[plot_chart.edges, plot_chart.view_mode]
    )

    # Stack that holdes our nodes and edges
    node_stack = ft.Stack(node_ctrls, width=FIXED_STACK_WIDTH, height=FIXED_STACK_HEIGHT)
    edge_stack = ft.Stack(edge_ctrls, width=FIXED_STACK_WIDTH, height=FIXED_STACK_HEIGHT)

    # Canvas to show the feedback line when creating a new edges
    feedback_canvas = cv.Canvas(
        expand=True,
        shapes=[
            cv.Line(
                feedback_start_position[0], feedback_start_position[1], 
                feedback_end_position[0], feedback_end_position[1], 
                ft.Paint("#FFFFFF", stroke_width=3, style="stroke")
            ) 
        ] if feedback_start_position and feedback_end_position else None
    )

    #sidebar_notes_label.margin = None
    sidebar_body_ctrls = [RelevantCharactersSearchBar(plot_chart, story)]
        
    # Add our nodes and edges to the stack/canvas
    #for node_data in plot_chart.data.get('nodes', []):
        #plot_chart.node_stack.controls.append(plot_chart.Node(plot_chart, node_data))

    # Go through and draw our edges on the canvas
    #for edge in plot_chart.data.get('edges', []):
        #plot_chart.edge_stack.controls.append(plot_chart.Edge(plot_chart, edge))

    # Interactive viewer to hold the stack for UI manipulation
    iv = ft.InteractiveViewer(
        content=ft.Stack(
            width=FIXED_STACK_WIDTH, 
            height=FIXED_STACK_HEIGHT,
            controls=[      # Hold the edge canvas and node stack
                shad.ContextMenu(
                    ft.GestureDetector(
                        ft.Container(
                                image=ft.DecorationImage("flow_chart_background.png", repeat=ft.ImageRepeat.REPEAT),
                                border=ft.Border.all(2, ft.Colors.OUTLINE_VARIANT),
                                expand=True, border_radius=4, width=FIXED_STACK_WIDTH, height=FIXED_STACK_HEIGHT, ignore_interactions=True
                            ),
                        width=FIXED_STACK_WIDTH, height=FIXED_STACK_HEIGHT,
                        on_hover=set_position,
                        hover_interval=40,
                        data="right_click"
                    ),
                    get_new_node_menu_options(),
                    expand=True,
                    open_on_tap=False
                ),
                ft.TransparentPointer(edge_stack),
                node_stack, 
                # Feedback line for new connections as they are being made
                ft.Container(
                    expand=True, 
                    ignore_interactions=True,
                    content=feedback_canvas,
                )
            ]
        ),
        expand=3, 
        constrained=False,
        scale_factor=800, boundary_margin=1500,
        min_scale=0.02, max_scale=3.0,
    )

    # Set our mounted function
    ft.on_mounted(lambda: did_mount(plot_chart))
    sidebar_width, set_sidebar_width = ft.use_state(0)

    # Set up our main conent
    return WidgetView(
        plot_chart,
        ft.Stack([
            iv,
            Sidebar(
                plot_chart, 
                story, 
                sidebar_width, 
                body_ctrls=sidebar_body_ctrls
            )
        ], expand=True, alignment=ft.Alignment.CENTER_RIGHT),
        padding=0,
        on_size_change=lambda e: set_sidebar_width(e.width/4),
        size_change_interval=50,
    )

# Upon first creation, alert users how to add widgets to the stack
def did_mount(plot_chart: PlotChart):
    if ft.context.page.route == "/tutorial":
            return
    if plot_chart.has_shown_new_widget_toast == False:
        ft.context.page.show_dialog(shad.Toast("Right click the plot chart background to add new events.", duration=ft.Duration(seconds=8)))
        plot_chart.has_shown_new_widget_toast = True