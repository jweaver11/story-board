# Charts for a story

''' Class for the Item widget. Displays as its own tab for easy access to pinning '''

import flet as ft
from models.views.story import Story
from models.widget import Widget, WidgetView, Sidebar
from utils.sanitize import sanitize
from styles.text_fields import TextField
import flet_charts as fch
from styles.colors import colors
import math
import flet_shadcn_ui as shad
from styles.highlight_button import HighlightButton
from dataclasses import dataclass, field


    
@ft.observable
@dataclass
class BarChart(Widget):

    tag: str = "bar_chart"
    icon: str = "bar_chart"

    # Chart metadata
    left_axis_title: str = "Left Axis"
    bottom_axis_title: str = "Bottom Axis"
    max_y: int = 20

    # App settings for default
    show_labels: bool = True
    rod_shape: str = "rounded"
    rod_width: int = 30
    rod_spacing: int = 10
    stack_rods: bool = False
    show_horizontal_grid_lines: bool = True
    show_vertical_grid_lines: bool = False
    
    # The data for the chart
    groups: list = field(default_factory=lambda: [default_group(10)])

    def create_group(self):
        self.groups.append(default_group(self.max_y / 2))
        self.notify()

    def delete_group(self, idx: int):
        if 0 <= idx < len(self.groups):
            self.groups.pop(idx)
            self.notify()

    def create_rod(self, group_idx: int):
        if 0 <= group_idx < len(self.groups):
            self.groups[group_idx]['rods'].append(default_rod(self.max_y / 2))
            self.notify()

    def update_group_expanded(self, group_idx: int, expanded: bool):
        if 0 <= group_idx < len(self.groups):
            self.groups[group_idx]['expanded'] = expanded
            self.notify()

    def delete_rod(self, group_idx: int, rod_idx: int):
        if 0 <= group_idx < len(self.groups):
            if 0 <= rod_idx < len(self.groups[group_idx]['rods']):
                self.groups[group_idx]['rods'].pop(rod_idx)
                self.notify()

    def update_rod_value(self, group_idx: int, rod_idx: int, new_value: int):
        if 0 <= group_idx < len(self.groups):
            if 0 <= rod_idx < len(self.groups[group_idx]['rods']):
                self.groups[group_idx]['rods'][rod_idx]['to_y'] = new_value
                self.notify()

    def update_rod_color(self, group_idx: int, rod_idx: int, new_color: str):
        if 0 <= group_idx < len(self.groups):
            if 0 <= rod_idx < len(self.groups[group_idx]['rods']):
                self.groups[group_idx]['rods'][rod_idx]['color'] = new_color
                self.notify()

    def update_axis_title(self, axis: str, new_title: str):
        if axis == "left":
            self.left_axis_title = new_title
        elif axis == "bottom":
            self.bottom_axis_title = new_title

    def update_group_label(self, group_idx: int, new_label: str):
        if 0 <= group_idx < len(self.groups):
            self.groups[group_idx]['name'] = new_label
            self.notify()

    def set_max_y(self, new_max_y: int):
        self.max_y = new_max_y

        # Clamp all rods that are too high to the new max_y
        for group in self.groups:
            for rod in group['rods']:
                if rod['to_y'] > self.max_y:
                    rod['to_y'] = self.max_y
        self.notify()

    def set_show_grid_lines(self, grid_type: str, show: bool):
        if grid_type == "vertical":
            self.show_vertical_grid_lines = show
        elif grid_type == "horizontal":
            self.show_horizontal_grid_lines = show

    def toggle_rod_shape(self):
        self.rod_shape = "rounded" if self.rod_shape == "square" else "square"

    def toggle_show_labels(self):
        self.show_labels = not self.show_labels

    def toggle_stack_rods(self):
        self.stack_rods = not self.stack_rods

    def set_rod_spacing(self, new_spacing: int):
        self.rod_spacing = new_spacing

    def set_rod_width(self, new_width: int):
        self.rod_width = new_width

# Default data for bar chart groups
def default_group(median_value: int=5) -> dict:
    return {
        'name': "Group Name", 
        'expanded': True,
        'rods': [
            default_rod(median_value)
        ]
    }

# Default data for a single rod
def default_rod(median_value: int=5) -> dict:
    return {'to_y': median_value, 'color': "primary"}

@ft.component
def SidebarRod(chart: BarChart, group_idx: int, rod_idx: int, rod: dict):
    # Set min and max
    
    max_value=chart.max_y

    return ft.Row([
        shad.ContextMenu(
            HighlightButton(ft.Icon(ft.Icons.COLOR_LENS_OUTLINED, rod.get('color', ft.Colors.PRIMARY)), use_padding=True), 
            [
                shad.MenuItem(
                    content=ft.Icon(ft.Icons.CIRCLE, color=color, size=20),
                    on_click=lambda e, c=color: chart.update_rod_color(group_idx, rod_idx, c), close_on_click=True, 
                    expand=True,
                ) for color in colors
            ],
            open_on_tap=True
        ),
        ft.Text(str(0), weight=ft.FontWeight.BOLD, theme_style=ft.TextThemeStyle.LABEL_LARGE),  # Display min value left of slider
        ft.Slider(      # Slider to adjust rod value
            value=rod.get('to_y', 0), 
            min=0,
            max=max_value, 
            active_color=rod.get('color', chart.color),
            label="{value}", 
            on_change=lambda e: chart.update_rod_value(group_idx, rod_idx, e.control.value),
            data=(group_idx, rod_idx),
            expand=True,
            divisions=max_value - 0 if max_value > 0 else None,
        ),
        ft.Text(str(max_value), weight=ft.FontWeight.BOLD, theme_style=ft.TextThemeStyle.LABEL_LARGE),  # Display max value right of slider
        HighlightButton(ft.Icon(ft.Icons.DELETE_OUTLINE_OUTLINED, ft.Colors.ERROR), use_padding=True, on_tap=lambda: chart.delete_rod(group_idx, rod_idx),)
    ], spacing=0)

@ft.component
def SidebarGroup(chart: BarChart, group_idx: int, group_data: dict) -> ft.ExpansionTile:
    # Set data from groups
    title=group_data.get('name', "Group")
    expanded=group_data.get('expanded', False)
    rods=[rod for rod in group_data.get('rods', [])]

    # Build expansion_tile functionality
    return ft.ExpansionTile(
        ft.Text(title, weight=ft.FontWeight.BOLD, theme_style=ft.TextThemeStyle.LABEL_LARGE),   # Group title
        trailing=ft.IconButton(     # Delete group button
            ft.Icons.DELETE_OUTLINE, ft.Colors.ERROR, 
            mouse_cursor=ft.MouseCursor.CLICK, on_click=lambda: chart.delete_group(group_idx)
        ),
        dense=True, tile_padding=ft.Padding.only(left=10, right=0), controls_padding=ft.Padding.only(right=10, left=10),
        bgcolor=ft.Colors.SURFACE_CONTAINER_HIGH, collapsed_bgcolor=ft.Colors.SURFACE_CONTAINER_HIGH,
        shape=ft.RoundedRectangleBorder(radius=4), collapsed_shape=ft.RoundedRectangleBorder(radius=4),
        expanded=expanded,
        on_change=lambda e: chart.update_group_expanded(group_idx, e.control.expanded),
        controls=[
            ft.Divider(2, 2),   
            ft.Row([
                ft.Text("Rods", color=ft.Colors.ON_SURFACE_VARIANT, italic=True, weight=ft.FontWeight.BOLD, size=14),   # Label of Rods
                ft.IconButton(      # Add new rod button
                    ft.Icons.ADD_CIRCLE_OUTLINE_OUTLINED,
                    ft.Colors.PRIMARY,
                    style=ft.ButtonStyle(mouse_cursor=ft.MouseCursor.CLICK, text_style=ft.TextStyle(color=ft.Colors.ON_SURFACE_VARIANT, weight=ft.FontWeight.BOLD)), 
                    on_click=lambda: chart.create_rod(group_idx), 
                )
            ], spacing=0),
        ] + [SidebarRod(chart, group_idx, rod_idx, rod) for rod_idx, rod in enumerate(rods)],  # Rod controls
    )

# Label control for a group on the chart
@ft.component
def GroupLabel(chart: BarChart, idx: int, name: str) -> fch.ChartAxisLabel:
    return fch.ChartAxisLabel(
        idx,        # Requires value of index
        label=ft.TextField(     # Tf for editing the label
            value=name, dense=True, width=120, clip_behavior=ft.ClipBehavior.HARD_EDGE,
            data=idx, 
            content_padding=4,
            on_change=lambda e: chart.update_group_label(idx, e.control.value), 
            border=ft.OutlineInputBorder(side=ft.BorderSide(color=ft.Colors.TRANSPARENT), border_radius=4),
            text_align=ft.TextAlign.CENTER, 
            text_style=ft.TextStyle(size=14, weight=ft.FontWeight.W_500, overflow=ft.TextOverflow.ELLIPSIS), 
            bgcolor=ft.Colors.TRANSPARENT
        )
    )

# Creates a group control for the chart using index and data
@ft.component
def ChartGroup(chart: BarChart, idx: int, group_data: dict) -> fch.BarChartGroup:
    return fch.BarChartGroup(
        idx,        # Needs for alignment
        spacing=chart.rod_spacing,
        group_vertically=chart.stack_rods,
        rods=[
            fch.BarChartRod(
                from_y=0, to_y=rod.get('to_y', 0), 
                width=chart.rod_width,
                border_radius=None if chart.rod_shape == "rounded" else ft.BorderRadius.only(top_left=2, top_right=2),
                color=rod.get('color', chart.color),
            ) for rod in group_data.get('rods', [])
        ]
    )


@ft.component
def BarChartView(chart: BarChart, story: Story):
    ''' Main view for the bar chart widget'''

    # Our bar chart
    chart_ctrl = fch.BarChart(
        groups=[ChartGroup(chart, idx, group) for idx, group in enumerate(chart.groups)],
        #on_event=lambda e: print(e),   # For drag events in future

        # User customizable options
        max_y=chart.max_y,
        left_axis=fch.ChartAxis(
            ft.TextField(
                value=chart.left_axis_title, 
                on_change=lambda e: chart.update_axis_title("left", e.control.value), 
                border=ft.OutlineInputBorder(side=ft.BorderSide(color=ft.Colors.TRANSPARENT), border_radius=4),
                text_align=ft.TextAlign.CENTER, text_style=ft.TextStyle(size=18, weight=ft.FontWeight.BOLD), bgcolor=ft.Colors.TRANSPARENT
            ), 
            title_size=40, label_size=30,
            show_labels=chart.show_labels,
        ),
        bottom_axis=fch.ChartAxis(
            ft.TextField(
                value=chart.bottom_axis_title, 
                on_change=lambda e: chart.update_axis_title("bottom", e.control.value), 
                border=ft.OutlineInputBorder(side=ft.BorderSide(color=ft.Colors.TRANSPARENT), border_radius=4),
                text_align=ft.TextAlign.CENTER, text_style=ft.TextStyle(size=18, weight=ft.FontWeight.BOLD), bgcolor=ft.Colors.TRANSPARENT
            ),
            title_size=40, label_size=30,
            show_labels=chart.show_labels,
            labels=[GroupLabel(chart, idx, group.get('name', f"Group {idx + 1}")) for idx, group in enumerate(chart.groups)]
        ),
        top_axis=fch.ChartAxis(ft.Text(""), labels=[fch.ChartAxisLabel(0, " ")]), # Invisible label for behavior purposes
        horizontal_grid_lines=fch.ChartGridLines() if chart.show_horizontal_grid_lines else None,
        vertical_grid_lines=fch.ChartGridLines() if chart.show_vertical_grid_lines else None,

        # Constants - user cannot change
        expand=3,
        interactive=True,
        animation=ft.Animation(500, ft.AnimationCurve.FAST_LINEAR_TO_SLOW_EASE_IN),
        border=ft.Border.only(
            left=ft.BorderSide(2, ft.Colors.OUTLINE_VARIANT),
            bottom=ft.BorderSide(2, ft.Colors.OUTLINE_VARIANT),
        ),
    )
    

    # Header controls for sidebar    
    header_ctrls = [
        shad.ContextMenu(
            HighlightButton(ft.Icon(ft.Icons.SETTINGS_OUTLINED, ft.Colors.PRIMARY), use_padding=True),
            [
                # Toggle stacked rods
                shad.Switch(
                    value=chart.stack_rods, 
                    label="Stack Rods", on_change=lambda: chart.toggle_stack_rods(), margin=ft.Margin.all(10)
                ),
                # Toggle rounded rods
                shad.Switch(
                    value=True if chart.rod_shape == "rounded" else False, 
                    label="Rounded Rods", on_change=lambda: chart.toggle_rod_shape(), margin=ft.Margin.only(bottom=10, left=10, right=10)
                ),
                # Toggle axis labels
                shad.Switch(
                    value=chart.show_labels, 
                    label="Show Axis Labels", on_change=lambda: chart.toggle_show_labels(), margin=ft.Margin.only(bottom=10, left=10, right=10)
                ),
                # Toggle horizontal grid lines
                shad.Switch(
                    value=chart.show_horizontal_grid_lines, 
                    label="Show Horizontal Grid Lines", on_change=lambda e: chart.set_show_grid_lines("horizontal", e.control.value), margin=ft.Margin.only(bottom=10, left=10, right=10)
                ),
                # Toggle vertical grid lines
                shad.Switch(
                    value=chart.show_vertical_grid_lines, 
                    label="Show Vertical Grid Lines", on_change=lambda e: chart.set_show_grid_lines("vertical", e.control.value), margin=ft.Margin.only(bottom=10, left=10, right=10)
                ),
                # Adjust max y value of the chart
                ft.TextField(
                    label="Max Y Value", value=str(chart.max_y), 
                    input_filter=ft.NumbersOnlyInputFilter(), data="max", on_blur=lambda e: chart.set_max_y(int(e.control.value)),
                    margin=ft.Margin.only(top=6, left=10, right=10), 
                    border=ft.OutlineInputBorder(side=ft.BorderSide(color=ft.Colors.OUTLINE_VARIANT), border_radius=4),
                    dense=True
                ),
                # Adjust Rod width
                ft.Row([
                    ft.Text("\t\tRod Width", theme_style=ft.TextThemeStyle.LABEL_LARGE),
                    ft.Slider(
                        value=chart.rod_width, min=10, max=100, 
                        label="{value}", expand=True, 
                        on_change=lambda e: chart.set_rod_width(e.control.value),
                    ),
                ], spacing=0),
                # Adjust rod spacing
                ft.Row([
                    ft.Text("\t\tRod Spacing", theme_style=ft.TextThemeStyle.LABEL_LARGE),
                    ft.Slider(
                        value=chart.rod_spacing, min=0, max=20,
                        label="{value}", expand=True, 
                        on_change=lambda e: chart.set_rod_spacing(e.control.value)
                    ),
                ], spacing=0),
            ],
            open_on_tap=True
        ),
    ]

    # Add a label and add groups button in the sidebar
    #chart.sidebar_notes_label.margin = None
    body_ctrls = [
        ft.Row([
            ft.Text(f"Groups", style=ft.TextStyle(weight=ft.FontWeight.BOLD, size=16)),
            ft.IconButton(      # Create group button
                ft.Icons.ADD_CIRCLE_OUTLINE_OUTLINED,
                ft.Colors.PRIMARY,
                mouse_cursor=ft.MouseCursor.CLICK,
                on_click=lambda: chart.create_group(),
            ),
        ], spacing=0),
        ft.Column(
            [SidebarGroup(chart, idx, group) for idx, group in enumerate(chart.groups)],
            expand=True, scroll="auto", #spacing=0,
        ),
        # Divider before notes
        ft.Divider(),
    ]

    sidebar_width, set_sidebar_width = ft.use_state(0)

    # Set up our main conent
    return WidgetView(
        ft.Row(
            spacing=0, expand=True, 
            alignment=ft.MainAxisAlignment.END, 
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Container(chart_ctrl, expand=3, padding=ft.Padding.only(bottom=20, left=20)),
                Sidebar(chart, story, sidebar_width, header_ctrls, body_ctrls), 
            ], 
        ),
        on_size_change=lambda e: set_sidebar_width(e.width / int(4 if not story.app.is_mobile else 3)),
        size_change_interval=50,

    ) 
    
    
