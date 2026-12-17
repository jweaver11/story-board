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

    def get_edges(self) -> list[Edge]:
        return self.edges

    def create_edge(self, source: str, target: str):
        new_edge = Edge(source=source, target=target)
        self.edges.append(new_edge)
        print("Created edge")

    def delete_node(self, node_id: str):
        if node_id in self.nodes:
            del self.nodes[node_id]
            self.sever_edges(node_id)

    def delete_edge(self, edge: Edge):
        if edge in self.edges:
            self.edges.remove(edge)
            print("Deleted Edge")

    def sever_edges(self, node_id: str):
        for edge in self.edges[:]:
            if edge.source == node_id or edge.target == node_id:
                self.edges.remove(edge)

    def add_relevant_character(self, char_id: str):
        if char_id not in self.relevant_characters:
            self.relevant_characters.append(char_id)

    def remove_relevant_character(self, char_id: str):
        if char_id in self.relevant_characters:
            self.relevant_characters.remove(char_id)      

def node_menu_items(label: str, id: str, sever_edges: callable, delete_node: callable) -> list[ft.control]:
    return [
        ft.Row([ft.Text(f"{label}", style=ContextMenuTextStyle())], alignment=ft.MainAxisAlignment.CENTER, margin=ft.Margin.only(bottom=4)),
        shad.MenuItem(
            on_click=lambda: sever_edges(id),
            content="Sever", 
            leading=ft.Icon(ft.Icons.LINK_OFF_OUTLINED, ft.Colors.PRIMARY, size=20),
        ),
        shad.Separator(margin=ft.Margin.symmetric(vertical=4)),
        shad.MenuItem(
            on_click=lambda: delete_node(id),
            content="Delete",
            leading=ft.Icon(ft.Icons.DELETE_OUTLINE_ROUNDED, ft.Colors.ERROR, size=20),
        )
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
    # The node this connector sits in, and which side its on
    node: Node,
    side: str,

    # State
    source: str,
    target: str,
    set_source: callable,
    set_target: callable,

    # State feedbacks that reflect the UI
    set_feedback_start_position: callable,
    set_feedback_end_position: callable,

    # Data access functions
    get_edges: callable,
    create_edge: callable,
    delete_edge: callable,
):

    # Creates our new edge (link) between nodes
    def create_new_edge(e=None):

        # Reset highlighting and feedback positions
        set_highlighting(False)
        set_feedback_start_position(None)
        set_feedback_end_position(None)
        
        # If its an incomplete edge (we didn't end on another node), reset and exit
        if not source or not target:
            print("source", source, "target", target)
            set_source(None)
            set_target(None)
            print("Incomplete edge, resetting")
            return  
        
        # Don't allow connections to self
        if source == target:    
            set_source(None)
            set_target(None)
            print("Cannot connect node to itself")
            return  

        # Check if an edge already exists between the source and target nodes. If it does, remove it
        for edge in get_edges():
            if edge.source == source and edge.target == target or edge.source == target and edge.target == source:
                delete_edge(edge)
                set_source(None)
                set_target(None)
                return

        # Otherwise, create the edge and reset states
        create_edge(source, target)
        set_source(None)
        set_target(None)

    # Set our highlighting, and us as the target if there is a source
    def handle_enter_connector(e=None):      
        print("Entered connector")  
        if source:   
            print("Setting target to", node.id)
            set_target(node.id)
        set_highlighting(True)

    # Stop highlighting and clear the target
    def handle_exit_connector(e=None):
        set_target(None)
        print("Setting target to None")
        set_highlighting(False)

    # Set our source to this node and set the feedback points
    def start_new_edge(e=None):
        set_source(node.id)
        print("Setting source to", node.id)
        fsp.current = (node.left + (FEEDBACK_OFFSET_X if side == "right" else -FEEDBACK_OFFSET_X), node.top)
        fep.current = (node.left + (FEEDBACK_OFFSET_X if side == "right" else -FEEDBACK_OFFSET_X), node.top)
        set_feedback_start_position((fsp.current[0], fsp.current[1]))
        
    # Update the visual feedback to follow our mouse as we drag to create a new edge
    def _update_line(e: ft.PointerEvent):
        fep.current = (fep.current[0] + e.local_delta.x, fep.current[1] + e.local_delta.y)
        set_feedback_end_position((fep.current[0], fep.current[1]))

    # State
    highlighting, set_highlighting = ft.use_state(False)

    # Feedback start and end positions for connection lines that we can track
    fsp = ft.use_ref(None)
    fep = ft.use_ref(None)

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
            shadow=ft.BoxShadow(10, 20, ft.Colors.with_opacity(0.25, ft.Colors.WHITE)) if highlighting else None
        ), 
        mouse_cursor=ft.MouseCursor.PRECISE,
        on_enter=handle_enter_connector,  
        on_exit=handle_exit_connector, 
        on_pan_start=start_new_edge,   
        on_pan_update=_update_line,   
        on_pan_end=create_new_edge,  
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
    sever_edges: callable,
    delete_node: callable,
    get_edges: callable,
    create_edge: callable,
    delete_edge: callable,

) -> ft.Stack:

    #print("NodeView")

    # Moves the node on the stack and updates the drawing that connects the edges
    def move_node(e: ft.DragUpdateEvent):
        
        # Update us visually
        new_left = left + e.local_delta.x
        new_top = top + e.local_delta.y

        # Clamp
        new_left = clamp_position(new_left, FIXED_STACK_WIDTH, NODE_WIDTH // 2 + STACK_CUSHION)
        new_top = clamp_position(new_top, FIXED_STACK_HEIGHT, NODE_HEIGHT // 2 + STACK_CUSHION)

        # Set and update actual node data to trigger any edge views to update
        set_left(new_left)
        set_top(new_top)
        node.left = new_left
        node.top = new_top

    def handle_enter_node(e=None):
        ''' Highlight the node when mouse enters it and set it correctly '''
        print("Entered node")
        print("Source:", source)
        print("Target:", target)
        if source:
            set_target(node.id)
            print("Setting target to", node.id)
        set_highlighting(True)

    def handle_exit_node(e=None):
        ''' Remove the highlight from the node when mouse exits it, and unmark us as a target '''
        if target == node.id:
            set_target(None)
            print("Setting target to None")
        set_highlighting(False)
                
    # State
    left, set_left = ft.use_state(node.left)
    top, set_top = ft.use_state(node.top)
    highlighting, set_highlighting = ft.use_state(False)
    is_dragging, set_is_dragging = ft.use_state(False)
    is_mac = ft.context.page.platform.is_apple()

    # Text field for editing the node's description
    description_ctrl = SmallTextField(
        node.description,
        on_change=lambda e: node.__setattr__('description', e.control.value),
        expand=True
    )

    # Label of the node
    label_tf = NoLabelTextField(
        value=node.label,
        on_blur=lambda e: node.__setattr__('label', e.control.value),
        text_align=ft.TextAlign.CENTER,
        margin=ft.Margin.only(top=12),
    )

    # Container to highlight and style when hovering this node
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

    # Handle for dragging our node on the stack to move its
    drag_handle = ft.GestureDetector(    
        ft.Icon(ft.Icons.REMOVE, ft.Colors.OUTLINE),
        on_pan_start=lambda: set_is_dragging(True),
        on_pan_update=move_node,
        on_pan_end=lambda: set_is_dragging(False),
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
            items=node_menu_items(node.label, node.id, sever_edges, delete_node),
            content=ft.Stack(   # Stack to hold our connectors and node
                alignment=ft.Alignment.CENTER, 
                clip_behavior=ft.ClipBehavior.NONE,
                controls=[
                    highlight_ctrl,
                    drag_handle,
                    # Add the connectors on each side that add/remove edges
                    NodeConnector(
                        node, 
                        "left",
                        source, 
                        target, 
                        set_source, 
                        set_target, 
                        set_feedback_start_position, 
                        set_feedback_end_position, 
                        get_edges,
                        create_edge,
                        delete_edge,
                    ),
                    NodeConnector(
                        node, 
                        "right",
                        source, 
                        target, 
                        set_source, 
                        set_target, 
                        set_feedback_start_position, 
                        set_feedback_end_position, 
                        get_edges,
                        create_edge,
                        delete_edge,
                    ),
                ]
            ),
        )
    )

@ft.component
def PlotChartView(plot_chart: PlotChart, story: Story):

    #print("PlotChartView")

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
    source, set_source = ft.use_state(None)   # Source widget id for establishing new connection
    target, set_target = ft.use_state(None)   # Target widget id for establishing new connection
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
                plot_chart.sever_edges,
                plot_chart.delete_node,
                plot_chart.get_edges,
                plot_chart.create_edge,
                plot_chart.delete_edge,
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
        dependencies=(plot_chart.edges, plot_chart.view_mode)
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