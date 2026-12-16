'''
Our plotline object that stores plot points, arcs, and time skips.
These objects is displayed in the plotlines widget, and store our mini widgets plot points, arcs, and time skips.
'''

import json
import os
import flet as ft
from models.views.story import Story
from models.widget import Widget, WidgetView, Sidebar, Description
import flet.canvas as cv
import asyncio 
import uuid
from contexts.constants import PLOTLINE_PADDING, PLOTLINE_WIDTH, PLOTLINE_HEIGHT, ICON_SIZES
from styles.colors import colors
from styles.text_fields import TextField, SingleLineTextField, SidebarTitleTextField
import flet_shadcn_ui as shad
from styles.text_styles import ContextMenuTextStyle
from dataclasses import dataclass, field
from styles.popovers import ColorPopover, IconPopover
from styles.search_bar import RelevantCharactersSearchBar
from styles.icons import all_icons, plot_point_icons
from styles.sidebar_notes import NotesColumn

# Class for markers on the plotline
@ft.observable
@dataclass
class Marker:
    left: int   # Our horizontal position on the plotline
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    title: str = "New Marker"  
    color: str = "primary"

    def set_color(self, color: str):
        self.color = color

# Class for plot points on the plotline
@ft.observable
@dataclass
class PlotPoint:
    left: int   # Our horizontal position on the plotline
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    title: str = "Plot Point"
    color: str = "primary"
    icon: str = "circle"    # Icon on the plotline
    icon_size: str = "small"  # Size of the icon on the plotline
    description: str = ""

    # ID's of relevant characters
    relevant_characters: list[str] = field(default_factory=list) 

    # Notes associated with the plot point
    notes: list[str] = field(default_factory=list)

    def set_color(self, color: str):
        self.color = color

    def set_icon(self, icon: str):
        self.icon = icon

    def add_relevant_character(self, char_id: str):
        if char_id not in self.relevant_characters:
            self.relevant_characters.append(char_id)

    def remove_relevant_character(self, char_id: str):
        if char_id in self.relevant_characters:
            self.relevant_characters.remove(char_id)

    def add_note(self, label: str=""):
            self.notes.append({'label': label, 'value': ''})
    
    def save_note(self, idx: int, value: str):
        if len(self.notes) > idx:
            self.notes[idx]['value'] = value

    def delete_note(self, idx: int):
        if len(self.notes) > idx:
            self.notes.pop(idx)
    
    
# Class for the plotline itself
@ft.observable
@dataclass
class Plotline(Widget):

    tag: str = "plotline"

    # Plotline labels and divisions
    time_label: str = "Years"
    start_label: str = "0"
    end_label: str = "10"
    show_division_labels: bool = True
    divisions: list[str] = field(default_factory=lambda: [str(i) for i in range(1, 10)])
    
    # Plot points and markers on the plotline
    plot_points: dict[str, PlotPoint] = field(default_factory=dict)  
    markers: dict[str, Marker] = field(default_factory=dict)  

    # ID of the currently visible plot point in the sidebar, if any
    visible_plot_point: str = ""    

    # ID's of relevant characters
    relevant_characters: list[str] = field(default_factory=list)  

    def __post_init__(self):
        self.markers = {
            marker_id: Marker(**marker_data) if isinstance(marker_data, dict) else marker_data
            for marker_id, marker_data in self.markers.items()
        }
        self.plot_points = {
            plot_point_id: PlotPoint(**plot_point_data) if isinstance(plot_point_data, dict) else plot_point_data
            for plot_point_id, plot_point_data in self.plot_points.items()
        }

    # Update the text value of one of our three labels
    def update_label(self, label_type: str, value: str):
        if label_type == "time_label":
            self.time_label = value
        elif label_type == "start_label":
            self.start_label = value
        elif label_type == "end_label":
            self.end_label = value

    # Add or remove divisions on the plotline
    def update_division_count(self, offset: int):
        # Adding
        if offset > 0:
            if len(self.divisions) < 30:
                self.divisions.append(str(len(self.divisions) + 1))
        # Removing
        else:
            if len(self.divisions) > 0:
                self.divisions.pop()

    # Create a new plot point on the plotline
    def create_plot_point(self, left: int):

        # Create the new sidebar
        new_plot_point = PlotPoint(left=left)
        self.plot_points[new_plot_point.id] = new_plot_point

        # Show the new plot point in the sidebar
        self.sidebar_visible = True
        self.visible_plot_point = new_plot_point.id

    # Creates a marker in data and a control on the event stack. Has no info for sidebar
    def create_marker(self, left: int):
        new_marker = Marker(left=left)
        self.markers[new_marker.id] = new_marker

    def delete_plot_point(self, plot_point_id: str):
        if plot_point_id in self.plot_points:
            self.plot_points.pop(plot_point_id)
            if plot_point_id == self.visible_plot_point:
                self.visible_plot_point = ""

    def delete_marker(self, marker_id: str):
        if marker_id in self.markers:
            self.markers.pop(marker_id)

    def show_plot_point(self, plot_point_id: str):
        if plot_point_id in self.plot_points:
            self.sidebar_visible = True
            self.visible_plot_point = plot_point_id

    def add_relevant_character(self, char_id: str):
        if char_id not in self.relevant_characters:
            self.relevant_characters.append(char_id)

    def remove_relevant_character(self, char_id: str):
        if char_id in self.relevant_characters:
            self.relevant_characters.remove(char_id)

@ft.component
def PlotPointSidebarHeader(plot_point: PlotPoint):
    return None

@ft.component
def PlotPointSidebarBody(plot_point: PlotPoint, story: Story) -> ft.Column:
    ''' Rebuilds any parts of our UI and information that may have changed when we update our data '''
    sidebar_column_ref = ft.use_ref(ft.Ref(ft.Column()))
    return ft.Column(
        scroll=ft.ScrollMode.HIDDEN, 
        expand=True, 
        spacing=0, 
        ref=sidebar_column_ref,
        controls=[
            RelevantCharactersSearchBar(plot_point, story),
            NotesColumn(plot_point, sidebar_column_ref)
        ], 
    )
    

@ft.component
def PlotPointSidebarFooter(plot_point: PlotPoint):
    return None

@ft.component
def MarkerView(marker: Marker, delete_marker: callable) -> ft.Column:
 
    # Move our marker when dragging it
    def move_marker(e: ft.DragUpdateEvent):
        # Calculate  new value
        new_left = left + e.local_delta.x
        # Clamp new value
        if new_left < PLOTLINE_PADDING:       
            new_left = PLOTLINE_PADDING
        elif new_left > PLOTLINE_WIDTH - PLOTLINE_PADDING: 
            new_left = PLOTLINE_WIDTH - PLOTLINE_PADDING
        # Set the new value
        set_left(new_left)

    # Save the position of the marker when done dragging
    def save_position(e=None):
        set_is_dragging(False)
        marker.__setattr__('left', left)

         
    # Get the context menu items for the marker
    def get_marker_menu_items() -> list[shad.MenuItem]:

        # Focus the textfield
        async def handle_rename(e: ft.Event):
            await rename_tf_ref.current.focus()
                
        return [
            ft.Row([ft.Text(f"{marker.title}", style=ContextMenuTextStyle())], alignment=ft.MainAxisAlignment.CENTER, margin=ft.Margin.only(bottom=4)),
            shad.MenuItem(
                on_click=handle_rename,
                content="Rename", 
                leading=ft.Icon(ft.Icons.EDIT_OUTLINED, marker.color, size=20),
                data=marker.id,
            ),
            shad.Separator(margin=ft.Margin.symmetric(vertical=4)),
            ColorPopover(marker, marker.color, marker.set_color),
            shad.Separator(margin=ft.Margin.symmetric(vertical=4)),
            shad.MenuItem(
                on_click=lambda: delete_marker(marker.id),
                content=f"Delete",
                leading=ft.Icon(ft.Icons.DELETE_OUTLINE_ROUNDED, ft.Colors.ERROR, size=20),
            ),
        ]
        
    # State management
    left, set_left = ft.use_state(marker.left)
    is_dragging, set_is_dragging = ft.use_state(False)
    highlighting, set_highlighting = ft.use_state(False)
    rename_tf_ref = ft.use_ref(ft.Ref(ft.TextField()))

    # Our container that is our plot point on the plotline, and contains our gesture detector for hovering and right clicking
    return ft.Column(
        horizontal_alignment=ft.CrossAxisAlignment.CENTER, 
        offset=ft.Offset(-0.5, 0),
        animate_position=ft.Animation(250, ft.AnimationCurve.FAST_LINEAR_TO_SLOW_EASE_IN),
        height=PLOTLINE_HEIGHT / 2,
        width=PLOTLINE_PADDING * 2,
        left=left,
        spacing=0,
        controls=[
            ft.TextField(
                marker.title, 
                color=ft.Colors.ON_SURFACE, 
                ref=rename_tf_ref,
                text_style=ft.TextStyle(
                    weight=ft.FontWeight.BOLD, 
                    overflow=ft.TextOverflow.ELLIPSIS, 
                ),
                text_align=ft.TextAlign.CENTER,
                content_padding=ft.Padding.all(0),
                on_change=lambda e: marker.__setattr__('title', e.control.value), 
                dense=True, capitalization=ft.TextCapitalization.SENTENCES, 
                bgcolor=ft.Colors.TRANSPARENT, 
                border=ft.OutlineInputBorder(side=ft.BorderSide(color=ft.Colors.TRANSPARENT), border_radius=4),
                multiline=True,
                width=PLOTLINE_PADDING * 2
            ), 
            ft.Container(
                width=10, 
                expand=True,
                shadow=ft.BoxShadow(0, 30, marker.color) if highlighting or is_dragging else None,
                clip_behavior=ft.ClipBehavior.HARD_EDGE,
                content=cv.Canvas(
                    width=10, 
                    opacity=.7,
                    expand=True,   
                    content=ft.GestureDetector(
                        on_enter=lambda: set_highlighting(True),
                        on_exit=lambda: set_highlighting(False),
                        on_pan_start=lambda: set_is_dragging(True),
                        on_pan_end=save_position,
                        on_pan_update=move_marker,
                        expand=True, drag_interval=20,
                        mouse_cursor=ft.MouseCursor.RESIZE_LEFT_RIGHT,
                        content=shad.ContextMenu(ft.Container(expand=True), get_marker_menu_items()),
                    ),
                    shapes=[
                        cv.Line(
                            5, 0, 5, PLOTLINE_HEIGHT, 
                            paint=ft.Paint(
                                marker.color,
                                stroke_dash_pattern=[10, 10],
                                stroke_width=3
                            ) 
                        ),
                    ]
                ),
                
            )
        ]
    )


@ft.component
def PlotPointView(plot_point: PlotPoint, show_plot_point: callable, delete_plot_point: callable):

    print("PlotPointView")

    plot_point_menu_items = ft.use_memo(
        lambda: [
            ft.Row([ft.Text(f"{plot_point.title}", style=ContextMenuTextStyle())], alignment=ft.MainAxisAlignment.CENTER, margin=ft.Margin.only(bottom=4)),
            shad.MenuItem(
                leading=ft.Icon(ft.Icons.INFO_OUTLINE, plot_point.color, size=20),
                content="Show Info",
                on_click=lambda: show_plot_point(plot_point.id),
            ),
            shad.Separator(ft.Margin.symmetric(vertical=4)),
            ColorPopover(plot_point, plot_point.color, plot_point.set_color),
            IconPopover(plot_point, plot_point.icon, plot_point.color, starting_icons=plot_point_icons, set_icon=plot_point.set_icon),
            shad.Separator(margin=ft.Margin.symmetric(vertical=4)),
            shad.MenuItem(
                on_click=lambda: delete_plot_point(plot_point.id),
                content=f"Delete",
                leading=ft.Icon(ft.Icons.DELETE_OUTLINE_ROUNDED, ft.Colors.ERROR, size=20),
            ),
        ],
        dependencies=[plot_point.color, plot_point.icon, plot_point.title]
    )

    def move_plot_point(e: ft.DragUpdateEvent):
        ''' Changes our x position on the slider, and saves it to our data dictionary, but not to our file yet '''

        # Calculate new left and clamp. Apply updates
        new_left = left + e.local_delta.x

        # Clamp position within the plotline boundaries
        if new_left < PLOTLINE_PADDING:       
            new_left = PLOTLINE_PADDING
        elif new_left > PLOTLINE_WIDTH - PLOTLINE_PADDING: 
            new_left = PLOTLINE_WIDTH - PLOTLINE_PADDING
        set_left(new_left)

    def start_drag(e=None):
        set_highlighting(True)
        set_is_dragging(True)

    def drag_end(e=None):
        set_is_dragging(False)
        plot_point.__setattr__('left', left)

    # State management
    left, set_left = ft.use_state(plot_point.left)    
    highlighting, set_highlighting = ft.use_state(False)
    is_dragging, set_is_dragging = ft.use_state(False)

    # Create our icon with the right color and size
    
    icon = ft.Icon(
        all_icons.get(plot_point.icon, ft.Icons.LOCATION_PIN), plot_point.color, expand=False, 
        size=ICON_SIZES.get(plot_point.icon_size, 30),
        animate_size=ft.Animation(200, ft.AnimationCurve.FAST_LINEAR_TO_SLOW_EASE_IN),
    )

    title_tf = ft.TextField(
        value=plot_point.title, 
        bgcolor=ft.Colors.TRANSPARENT, 
        text_style=ft.TextStyle(size=16, weight=ft.FontWeight.BOLD),
        border=ft.OutlineInputBorder(side=ft.BorderSide(color=ft.Colors.TRANSPARENT), border_radius=4),
        multiline=True, 
        dense=True, width=150,
        on_change=lambda e: plot_point.__setattr__('title', e.control.value),
        capitalization=ft.TextCapitalization.SENTENCES,
        label_style=ft.TextStyle(weight=ft.FontWeight.BOLD, italic=True, size=16, color=ft.Colors.PRIMARY),
        content_padding=ft.Padding.all(0),
        text_align=ft.TextAlign.CENTER
    )

    description_tf = ft.TextField(
        value=plot_point.description, 
        bgcolor=ft.Colors.TRANSPARENT, 
        text_style=ft.TextStyle(size=12, color=ft.Colors.ON_SURFACE_VARIANT),
        border=ft.OutlineInputBorder(side=ft.BorderSide(color=ft.Colors.TRANSPARENT), border_radius=4),
        multiline=True, dense=True, width=150,
        on_change=lambda e: plot_point.__setattr__('description', e.control.value),
        capitalization=ft.TextCapitalization.SENTENCES,
        content_padding=ft.Padding.all(0),
        text_align=ft.TextAlign.CENTER
    )   

    plot_point_ctrl = ft.Container(
        ft.GestureDetector(
            icon, 
            on_enter=lambda: set_highlighting(True), 
            on_exit=lambda: set_highlighting(False), 
            on_pan_start=start_drag, 
            on_pan_update=move_plot_point, 
            on_pan_end=drag_end,
            on_tap=lambda: show_plot_point(plot_point.id),
            mouse_cursor=ft.MouseCursor.CLICK,
            drag_interval=20
        ),
        shape=ft.BoxShape.CIRCLE, 
        shadow=ft.BoxShadow(2, 20, plot_point.color) if highlighting or is_dragging else None
    )

    # Our container that is our plot point on the plotline, and contains our gesture detector for hovering and right clicking
    return ft.Column(
        spacing=0, 
        horizontal_alignment=ft.CrossAxisAlignment.CENTER, 
        alignment=ft.MainAxisAlignment.START,
        left=left,
        offset=ft.Offset(-0.5, 0),
        tight=True,
        top=PLOTLINE_HEIGHT / 2 - ICON_SIZES.get(plot_point.icon_size) / 2,
        animate_position=ft.Animation(250, ft.AnimationCurve.FAST_LINEAR_TO_SLOW_EASE_IN),
        controls=[
            shad.ContextMenu(
                plot_point_ctrl,
                plot_point_menu_items,
            ),
            ft.Container(width=1, bgcolor=ft.Colors.ON_SURFACE_VARIANT, height=PLOTLINE_HEIGHT / 8, margin=ft.Margin.only(top=10)),
            title_tf,
            description_tf
        ]
    )
                

@ft.component                  
def PlotlineView(plotline: Plotline, story: Story):

    print("PlotlineView")

    # Returns the menu options for creating new events or interacting with the plotline
    def get_new_event_menu_options(plotline: Plotline, show_info: callable) -> list[ft.Control]:        

        return [
            ft.Row([ft.Text(f"{plotline.title}", style=ContextMenuTextStyle())], alignment=ft.MainAxisAlignment.CENTER, margin=ft.Margin.only(bottom=4)),

            shad.MenuItem(
                leading=ft.Icon(ft.Icons.CIRCLE_OUTLINED, ft.Colors.PRIMARY, size=20), content="New Plot Point",
                on_click=lambda: plotline.create_plot_point(new_item_position.current.x), 
                close_on_click=True,
                tooltip="Mark important, short term events as plot points in your story",
            ),
            shad.MenuItem(
                leading=ft.Icon(ft.Icons.FLAG_OUTLINED, ft.Colors.PRIMARY, size=20),
                content="New Marker",
                on_click=lambda: plotline.create_marker(new_item_position.current.x), 
                close_on_click=True,
                tooltip="Create simple markers on the plotline for events or notes to help visualize the flow of your story",
            ),
            shad.Separator(margin=ft.Margin.symmetric(vertical=4)),
            shad.MenuItem(
                "Show Info",
                leading=ft.Icon(ft.Icons.INFO_OUTLINE, ft.Colors.PRIMARY, size=20),
                on_click=lambda: show_info(),
                close_on_click=True,
                tooltip="Show this map's info in the sidebar"
            ),
            shad.MenuItem(
                "Show Labels",
                leading=ft.Icon(ft.Icons.FORMAT_SIZE_OUTLINED, ft.Colors.PRIMARY, size=20),
                on_click=lambda: plotline.__setattr__('show_division_labels', not plotline.show_division_labels),
                tooltip="Whether to show each divisions label or not"
            ),
            shad.MenuItem(
                "Division",
                leading=ft.Icon(ft.Icons.REMOVE_OUTLINED, ft.Colors.ERROR, size=20),
                close_on_click=False,
                on_click=lambda: plotline.update_division_count(-1), data="remove",
            ),
            shad.MenuItem(
                "Division",
                leading=ft.Icon(ft.Icons.ADD_OUTLINED, ft.Colors.PRIMARY, size=20),
                close_on_click=False,
                on_click=lambda: plotline.update_division_count(1), data="add",
            ),
            shad.Separator(margin=ft.Margin.symmetric(vertical=4)),
            ColorPopover(plotline),
        ]

    # Called for any size changes to our plotline canvas
    def draw_plotline_canvas() -> list[cv.Path]:
        ''' Redraws our plotline on the canvas when it is resized. Does it on startup as well '''

        # Returns a textfield of our division
        def create_division_ctrl(idx: int, value: str, x: int) -> ft.TextField:
            def update_value(e: ft.Event[ft.TextField]):
                if idx < len(plotline.divisions):
                    plotline.divisions[idx] = e.control.value

            return ft.TextField(
                value, width=PLOTLINE_PADDING, dense=True, left=x, top=PLOTLINE_HEIGHT // 2 - 20,
                on_blur=update_value, text_align=ft.TextAlign.CENTER, offset=ft.Offset(-0.5, -1),
                text_style=ft.TextStyle(14, weight=ft.FontWeight.BOLD, overflow=ft.TextOverflow.ELLIPSIS),
                content_padding=ft.Padding.all(0), 
                capitalization=ft.TextCapitalization.SENTENCES,
                bgcolor=ft.Colors.TRANSPARENT,
                border=ft.OutlineInputBorder(side=ft.BorderSide(color=ft.Colors.TRANSPARENT), border_radius=4),
            )
                
        # Draw our plotline on the canvas with its two end markers ------------------------------------------------
        plotline_shapes = [
            cv.Path(
                elements=[
                    # Left vertical end marker
                    cv.Path.MoveTo(PLOTLINE_PADDING, PLOTLINE_HEIGHT // 2 + (PLOTLINE_PADDING / 2)),
                    cv.Path.LineTo(PLOTLINE_PADDING, PLOTLINE_HEIGHT // 2 - (PLOTLINE_PADDING / 2)),

                    # Horizontal line
                    cv.Path.MoveTo(PLOTLINE_PADDING, PLOTLINE_HEIGHT // 2),
                    cv.Path.LineTo(PLOTLINE_WIDTH - PLOTLINE_PADDING, PLOTLINE_HEIGHT // 2),

                    # Right vertical end marker
                    cv.Path.MoveTo(PLOTLINE_WIDTH - PLOTLINE_PADDING, PLOTLINE_HEIGHT // 2 + (PLOTLINE_PADDING / 2)),
                    cv.Path.LineTo(PLOTLINE_WIDTH - PLOTLINE_PADDING, PLOTLINE_HEIGHT // 2 - (PLOTLINE_PADDING / 2)),
                ],
                paint=ft.Paint(stroke_width=4, style="stroke", color=f"{plotline.color}")
            ),
        ]

        # Draw our divisions on the plotline -----------------------------------------------------------------
        num_divisions = len(plotline.divisions)  # Total number of divisions

        # Calculate spacing between divisions within the padded bounds
        division_spacing = (PLOTLINE_WIDTH - (PLOTLINE_PADDING * 2)) / (num_divisions + 1) if num_divisions > 0 else 0

        # Create a path for our divisions
        divisions_path = cv.Path(
            elements=[],
            paint=ft.Paint(stroke_width=2, style="stroke", color=f"{plotline.color}")
        )

        # Go through our number of divisions and add markers to the path
        for i in range(num_divisions):

            # Add the vertical marker for each label, offset from the left padding
            x = PLOTLINE_PADDING + (i + 1) * division_spacing
            divisions_path.elements.append(cv.Path.MoveTo(x, PLOTLINE_HEIGHT // 2 + 10))
            divisions_path.elements.append(cv.Path.LineTo(x, PLOTLINE_HEIGHT // 2 - 10))  

            # If we are showing the labels, draw them here
            if plotline.show_division_labels:
                pass
                divisions_stack.controls.append(create_division_ctrl(i, plotline.divisions[i], x))

        # Add our divisions path to the canvas
        plotline_shapes.append(divisions_path)
        return plotline_shapes

    # Hides our plot point if we're showing one in the sidebar and shows our plotlines sidebar info
    def show_plotline_info(e=None):
        plotline.visible_plot_point = ""
        plotline.__setattr__("sidebar_visible", True)

    # Set the position for new items
    def set_position(e: ft.HoverEvent):
        new_item_position.current = e.local_position

    # State management
    highlight_plotline, set_highlight_plotline = ft.use_state(False)
    new_item_position = ft.use_ref(None)
    

    # Controller for highlighting, setting position for new items, and right clicking for our context menu
    plotline_controller = ft.GestureDetector(
        on_enter=lambda: set_highlight_plotline(True),
        on_exit=lambda: set_highlight_plotline(False),
        on_hover=set_position,
        on_tap=show_plotline_info,
        hover_interval=20,
        margin=ft.Margin.symmetric(horizontal=PLOTLINE_PADDING),
        width=PLOTLINE_WIDTH,
        height=PLOTLINE_PADDING,
        mouse_cursor=ft.MouseCursor.CLICK,
        content=shad.ContextMenu(
            items=get_new_event_menu_options(plotline, show_plotline_info),
            open_on_tap=True, 
            expand=True,
            content=ft.Container(
                expand=True, ignore_interactions=True, 
                shadow=ft.BoxShadow(20, 40, ft.Colors.with_opacity(0.15, plotline.color)) if highlight_plotline else None,
            ),
        )
    )

    marker_ctrls = ft.use_memo(
        lambda: [MarkerView(marker, plotline.delete_marker) for marker in plotline.markers.values()],
        dependencies=[plotline.markers]
    )
    plot_point_ctrls = ft.use_memo(
        lambda: [PlotPointView(plot_point, plotline.show_plot_point, plotline.delete_plot_point) for plot_point in plotline.plot_points.values()],
        dependencies=[plotline.plot_points]
    )

    # Stacks to hold markers, plot points, and divisions text controls
    marker_stack = ft.Stack(marker_ctrls, expand=True, alignment=ft.Alignment.CENTER, width=PLOTLINE_WIDTH, height=PLOTLINE_HEIGHT,)
    plot_point_stack = ft.Stack(plot_point_ctrls, expand=True, alignment=ft.Alignment.CENTER, width=PLOTLINE_WIDTH, height=PLOTLINE_HEIGHT,)
    divisions_stack = ft.Stack([], expand=True, alignment=ft.Alignment.CENTER, width=PLOTLINE_WIDTH, height=PLOTLINE_HEIGHT,)
        
    # Our canvas that draws the plotline background and divisions lines
    plotline_canvas = cv.Canvas(
        width=PLOTLINE_WIDTH, 
        height=PLOTLINE_HEIGHT,
        shapes=draw_plotline_canvas()
    )
    
    # Add plot points last
    #for plot_point_data in plot_points_data_list:    
        #plot_point_stack.controls.append(PlotPoint(plotline, plot_point_data))

    #sidebar_body_ctrls = ft.use_memo(
        #lambda: RelevantCharactersSearchBar(plotline, story.get_widget_by_id),
        #dependencies=[plotline]
    #)

    # Lazy build our sidebar controls if we are showing a plot point in the sidebar or not
    sidebar_body_ctrls = [RelevantCharactersSearchBar(plotline, story)] if not plotline.visible_plot_point else []  # Normal plotline sidebar
    header = ft.Row([SidebarTitleTextField(
        value=plotline.plot_points.get(plotline.visible_plot_point).title,
        on_blur=lambda e: plotline.plot_points.get(plotline.visible_plot_point).__setattr__('title', e.control.value)
    )]) if plotline.visible_plot_point else None
    body = PlotPointSidebarBody(plotline.plot_points.get(plotline.visible_plot_point), story) if plotline.visible_plot_point else None  # Plot point sidebar
    footer = ft.Row([Description(plotline.plot_points.get(plotline.visible_plot_point))]) if plotline.visible_plot_point else None

    start_label = ft.TextField(
        value=plotline.start_label, dense=True,
        capitalization=ft.TextCapitalization.SENTENCES,
        bgcolor=ft.Colors.TRANSPARENT,
        on_blur=lambda: plotline.update_label('start_label', start_label.value),
        content_padding=ft.Padding.all(0),
        border=ft.OutlineInputBorder(side=ft.BorderSide(color=ft.Colors.TRANSPARENT), border_radius=4),
        data='start_label', visible=plotline.show_division_labels,
        text_align=ft.TextAlign.CENTER,
        left=PLOTLINE_PADDING,
        top=PLOTLINE_HEIGHT / 2 - PLOTLINE_PADDING,
        offset=ft.Offset(-0.5, 0),
        width=PLOTLINE_PADDING * 2, 
        text_style=ft.TextStyle(size=18, weight=ft.FontWeight.BOLD, overflow=ft.TextOverflow.ELLIPSIS),
    )

    end_label = ft.TextField(
        value=plotline.end_label, dense=True,
        capitalization=ft.TextCapitalization.SENTENCES,
        bgcolor=ft.Colors.TRANSPARENT,
        on_blur=lambda: plotline.update_label('end_label', end_label.value),
        content_padding=ft.Padding.all(0),
        border=ft.OutlineInputBorder(side=ft.BorderSide(color=ft.Colors.TRANSPARENT), border_radius=4),
        data='end_label', visible=plotline.show_division_labels,
        text_align=ft.TextAlign.CENTER,
        left=PLOTLINE_WIDTH - PLOTLINE_PADDING,
        top=PLOTLINE_HEIGHT / 2 - PLOTLINE_PADDING,
        offset=ft.Offset(-0.5, 0),
        width=PLOTLINE_PADDING * 2, 
        text_style=ft.TextStyle(size=18, weight=ft.FontWeight.BOLD, overflow=ft.TextOverflow.ELLIPSIS),
    )

    time_label = ft.TextField(
        value=plotline.time_label, dense=True,
        capitalization=ft.TextCapitalization.SENTENCES,
        bgcolor=ft.Colors.TRANSPARENT,
        on_blur=lambda: plotline.update_label('time_label', time_label.value), 
        visible=plotline.show_division_labels,
        border=ft.OutlineInputBorder(side=ft.BorderSide(color=ft.Colors.TRANSPARENT), border_radius=4),
        data='time_label',
        text_align=ft.TextAlign.CENTER,
        left=PLOTLINE_WIDTH / 2,
        top=PLOTLINE_HEIGHT - PLOTLINE_PADDING,
        offset=ft.Offset(-0.5, 0),
        text_style=ft.TextStyle(size=24, weight=ft.FontWeight.BOLD, overflow=ft.TextOverflow.ELLIPSIS),
    )

    # Holds our drawing so we can interact with it, zoom, pan, etc.
    iv = ft.InteractiveViewer(
        content=ft.Stack([
            ft.Container(   # Background image
                image=ft.DecorationImage("flow_chart_background.png", repeat=ft.ImageRepeat.REPEAT),
                width=PLOTLINE_WIDTH, height=PLOTLINE_HEIGHT,
                border=ft.Border.all(2, ft.Colors.OUTLINE_VARIANT),
                border_radius=4
            ),

            # Canvas holding the plotline shapes that draw the plotline and divisions
            plotline_canvas,   

            # Simple container for highlighting the plotline when hovering over it
            plotline_controller,

            # Start, time, and end labels for timeline
            start_label,
            time_label,
            end_label,

            # Markers and plot point stacks
            marker_stack,
            plot_point_stack,
            divisions_stack,

        ], width=PLOTLINE_WIDTH, height=PLOTLINE_HEIGHT, alignment=ft.Alignment.CENTER),
        constrained=False, expand=True,
        scale_factor=800, boundary_margin=1500,
        min_scale=0.02, max_scale=3.0,
    )


    ft.on_mounted(lambda: did_mount(plotline))

    # Sidebars width
    sidebar_width, set_sidebar_width = ft.use_state(0)

    return WidgetView(
        plotline,
        ft.Stack([
            iv,
            Sidebar(
                plotline, 
                sidebar_width, 
                body_ctrls=sidebar_body_ctrls,
                header=header,
                body=body,
                footer=footer,
            )
        ], expand=True, alignment=ft.Alignment.CENTER_RIGHT),
        padding=0,
        on_size_change=lambda e: set_sidebar_width(e.width/4),
        size_change_interval=50,
    )
            
    

# Upon first creation, alert users how to add widgets to the stack
def did_mount(plotline: Plotline):
    if ft.context.page.route == "/tutorial":
        return
    if plotline.has_shown_new_widget_toast == False:
        ft.context.page.show_dialog(shad.Toast("Click the plotline to add new plot points and markers.", duration=ft.Duration(seconds=8)))
        plotline.has_shown_new_widget_toast = True






    