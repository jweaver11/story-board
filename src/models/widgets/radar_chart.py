# Charts for a story

''' Class for the Item widget. Displays as its own tab for easy access to pinning '''

import flet as ft
from models.views.story import Story
from models.widget import Widget, WidgetView, Description, Sidebar
from styles.text_fields import TextField
import flet_charts as fch
from styles.colors import colors
import math
import flet_shadcn_ui as shad
from styles.highlight_button import HighlightButton
from dataclasses import dataclass, field

@ft.observable
@dataclass
class Dataset:
    title: str = "Data Set 1"
    color: str = "primary"
    expanded: bool = False
    entries: list[int] = field(default_factory=lambda: [10, 10, 10, 10, 10])

    # Update the value of a specified entry in this dataset
    def set_entry(self, entry_idx: int, new_value: int, radar_chart: 'RadarChart'):
        if 0 <= entry_idx < len(self.entries):
            self.entries[entry_idx] = new_value
            radar_chart.notify()

    def set_color(self, new_color: str, radar_chart: 'RadarChart'):
        self.color = new_color
        radar_chart.notify()

    
@ft.observable
@dataclass
class RadarChart(Widget): 

    tag: str = "radar_chart"
    icon: str = "radar_chart"

    # Chart metadata
    min_value: int = 0
    max_value: int = 20
    round: bool = True
    show_tick_labels: bool = False
    rotate_node_titles: bool = True
    tick_count: int = 2

    # Nodes (each label) and the datasets with the values to each node. Num entries must == len(nodes)
    nodes: list[str] = field(default_factory=lambda: ["Node 1", "Node 2", "Node 3", "Node 4", "Node 5"])
    datasets: list[Dataset] = field(default_factory=lambda: [Dataset(entries=[10, 10, 10, 10, 10])])

    def __post_init__(self):
        self.datasets = [
            Dataset(**dataset) if isinstance(dataset, dict) else dataset 
            for dataset in self.datasets
        ]

    def add_dataset(self):
        mid_value = self.max_value // 2
        self.datasets.append(Dataset(entries=[mid_value for _ in self.nodes]))

    def delete_dataset(self, idx: int):
        if 0 <= idx < len(self.datasets):
            del self.datasets[idx]

    def add_node(self, node: str):
        self.nodes.append(node)
        median_value = (self.min_value + self.max_value) // 2
        for dataset in self.datasets:
            dataset.entries.append(median_value)

    def delete_node(self, idx: int):
        if 0 <= idx < len(self.nodes):
            del self.nodes[idx]
            for dataset in self.datasets:
                if 0 <= idx < len(dataset.entries):
                    del dataset.entries[idx]

    def set_node_title(self, node_idx: int, new_title: str):
        if 0 <= node_idx < len(self.nodes):
            self.nodes[node_idx] = new_title

    def update_tick_count(self, offset: int):
        self.tick_count += offset
        if self.tick_count < 1:
            self.tick_count = 1
        if self.tick_count > self.max_value:
            self.tick_count = self.max_value

    # Set the new minimum value for the radar chart
    def set_min_value(self, new_min: int):
        if new_min < self.max_value:    # Make sure the new min is less than the current max value
            self.min_value = new_min
            for ds in self.datasets:    # Make sure every entry is not below the new min value
                for i in range(len(ds.entries)):
                    if ds.entries[i] < self.min_value:
                        ds.entries[i] = self.min_value

    # Set the new max value for the radar chart
    def set_max_value(self, new_max: int):
        if new_max > self.min_value:    # Make sure its bigger than the min value
            self.max_value = new_max
            for ds in self.datasets:    # Make sure every entry does not exceed the new max value
                for i in range(len(ds.entries)):
                    if ds.entries[i] > self.max_value:
                        ds.entries[i] = self.max_value

# The SidebarEntry component creates a control for each entry in a dataset with a slider to adjust its value.
#@ft.component
def SidebarEntry(dataset: Dataset, entry_idx: int, value: int, radar_chart: RadarChart) -> ft.Row:
    return ft.Row([
        ft.Text(str(radar_chart.min_value), weight=ft.FontWeight.BOLD, theme_style=ft.TextThemeStyle.LABEL_LARGE),
        ft.Slider(
            value=value,
            min=radar_chart.min_value,
            max=radar_chart.max_value,
            label="{value}",
            active_color=dataset.color,
            #on_change=update_entry, 
            on_change=lambda e: dataset.set_entry(entry_idx, e.control.value, radar_chart),
            expand=True,
            divisions=radar_chart.max_value - radar_chart.min_value if radar_chart.max_value > radar_chart.min_value else None,
        ),
        ft.Text(str(radar_chart.max_value), weight=ft.FontWeight.BOLD, theme_style=ft.TextThemeStyle.LABEL_LARGE)
    ], spacing=0)

# Sidebar control for datasets which is an expansion tile holding the sidebar entries, color selector, etc.
@ft.component
def SidebarDataset(radar_chart: RadarChart, dataset: Dataset, idx: int) -> ft.ExpansionTile:

    color_cm = shad.ContextMenu(
        HighlightButton(ft.Icon(ft.Icons.COLOR_LENS_OUTLINED, dataset.color), is_round=True, use_padding=True), 
        [
            shad.MenuItem(
                content=ft.Icon(ft.Icons.CIRCLE, color=color, size=20),
                on_click=lambda e, c=color: dataset.set_color(c, radar_chart), close_on_click=True, 
                expand=True
            ) for color in colors
        ],
        open_on_tap=True
    )
    return ft.ExpansionTile(
        leading=color_cm,
        title=ft.Text(dataset.title, weight=ft.FontWeight.BOLD, theme_style=ft.TextThemeStyle.LABEL_LARGE),
        trailing=ft.IconButton(
            ft.Icons.DELETE_OUTLINE, ft.Colors.ERROR, 
            mouse_cursor=ft.MouseCursor.CLICK,
            on_click=lambda: radar_chart.delete_dataset(idx)
        ),
        dense=True, tile_padding=ft.Padding.only(left=10, right=10), controls_padding=ft.Padding.only(right=20, left=20),
        bgcolor=ft.Colors.SURFACE_CONTAINER_HIGH, collapsed_bgcolor=ft.Colors.SURFACE_CONTAINER_HIGH,
        shape=ft.RoundedRectangleBorder(radius=4), collapsed_shape=ft.RoundedRectangleBorder(radius=4),
        expanded=dataset.expanded,
        on_change=lambda e: dataset.__setattr__('expanded', e.data),
        controls=[
            SidebarEntry(dataset, i, entry, radar_chart)
            for i, entry in enumerate(dataset.entries)
        ],
        data=idx
    )

# Creates a control for our keys above our chart with a color indicator and editable title
@ft.component
def DatasetKey(dataset: Dataset) -> ft.Row:
    return ft.Row(
        tight=True, 
        spacing=6,
        margin=6,
        controls=[
            ft.Container(
                height=30, width=80, 
                border=ft.Border.all(2, dataset.color), 
                bgcolor=ft.Colors.with_opacity(0.2, dataset.color)
            ),
            ft.TextField(
                dataset.title, dense=True,
                border=ft.OutlineInputBorder(side=ft.BorderSide(color=ft.Colors.TRANSPARENT), border_radius=4),
                text_style=ft.TextStyle(size=14, weight=ft.FontWeight.BOLD),
                on_change=lambda e: dataset.__setattr__('title', e.control.value), 
                content_padding=4, capitalization=ft.TextCapitalization.SENTENCES,
                width=140, bgcolor=ft.Colors.TRANSPARENT, multiline=True
            ),
        ]
    )

# Creates the node control in the sidebar
@ft.component
def SidebarNode(radar_chart: RadarChart, title: str, idx: int) -> ft.TextField:
    return ft.TextField(
        value=title, 
        dense=True, data=idx, expand=True,
        on_change=lambda e: radar_chart.set_node_title(idx, e.control.value),
        content_padding=4,
        border=ft.OutlineInputBorder(side=ft.BorderSide(color=ft.Colors.TRANSPARENT), border_radius=4),
        text_style=ft.TextStyle(size=14, weight=ft.FontWeight.BOLD),
        bgcolor=ft.Colors.SURFACE_CONTAINER_HIGH,
        suffix=ft.IconButton(       #  Delete button
            ft.Icons.DELETE_OUTLINE, ft.Colors.ERROR, 
            mouse_cursor="click" if idx >= 3 else None, 
            data=idx,
            on_click=lambda: radar_chart.delete_node(idx) if idx >= 3 else None,
            opacity=1 if idx >= 3 else 0,
            disabled=idx < 3
        )    
    )

# Cant be a component, because chart needs to ctrl straight away
def DatasetView(dataset: Dataset) -> fch.RadarDataSet:
    return fch.RadarDataSet(
        fill_color=ft.Colors.with_opacity(0.2, dataset.color) if dataset.color != "transparent" else ft.Colors.TRANSPARENT, # Protect weird transparent bugs
        border_color=dataset.color,
        entry_radius=4,
        entries=[fch.RadarDataSetEntry(entry) for entry in dataset.entries],
    )

# The masterview for the radar charts
@ft.component
def RadarChartView(radar_chart: RadarChart, story: Story):
    
    # Build our dataset controls for the chart
    dataset_chart_ctrls = [
        DatasetView(ds)
        for ds in radar_chart.datasets
    ]

    # Add an invisible data set to protect chart layout. This chart takes up max/min values, so the visible datasets dont have too
    invisible_ds = fch.RadarDataSet(
        fill_color=ft.Colors.TRANSPARENT, 
        border_color=ft.Colors.TRANSPARENT,
        entry_radius=4,
        entries=[
            fch.RadarDataSetEntry(radar_chart.min_value if idx == 0 else radar_chart.max_value) for idx, _ in enumerate(radar_chart.nodes)
        ],
    )

    # The chart control
    chart = fch.RadarChart(
        data_sets=[
            invisible_ds,
            *dataset_chart_ctrls
        ],
        expand=3,
        #on_event=lambda e: print(e),
        #radar_border_side=ft.BorderSide(1, ft.Colors.OUTLINE),
        #border=ft.Border.all(1, ft.Colors.OUTLINE),
        titles=[fch.RadarChartTitle(title, None if radar_chart.rotate_node_titles else 360, 0.1) for title in radar_chart.nodes],
        center_min_value=True,
        tick_count=radar_chart.tick_count,
        ticks_text_style=ft.TextStyle(
            size=16, color=ft.Colors.TRANSPARENT, italic=True
        ) if not radar_chart.show_tick_labels else 
            ft.TextStyle(size=16, color=ft.Colors.PRIMARY, italic=True),
        title_text_style=ft.TextStyle(size=24, weight=ft.FontWeight.BOLD, color=ft.Colors.ON_SURFACE),
        animation=ft.Animation(500, ft.AnimationCurve.FAST_LINEAR_TO_SLOW_EASE_IN),
        title_position_percentage_offset=0.1,
        radar_shape=fch.RadarShape.CIRCLE if radar_chart.round else fch.RadarShape.POLYGON,
        interactive=True
    )    

    

    # Load our key controls for each dataset above the chart
    dataset_keys = ft.Row(
        [DatasetKey(ds) for ds in radar_chart.datasets], 
        alignment=ft.MainAxisAlignment.CENTER, wrap=True, margin=ft.Margin.only(top=10)
    )


    
    # Create sidebar column to hold our nodes and data_sets
    sidebar_dataset_column = ft.Column([SidebarDataset(radar_chart, ds, idx) for idx, ds in enumerate(radar_chart.datasets)])
    sidebar_nodes_column = ft.Column([SidebarNode(radar_chart, title, idx) for idx, title in enumerate(radar_chart.nodes)])         

    # Build the sidebar header controls
    sidebar_header_ctrls = [
        shad.ContextMenu(
            HighlightButton(ft.Icon(ft.Icons.SETTINGS_OUTLINED, ft.Colors.PRIMARY), is_round=True, use_padding=True),
            [
                shad.Switch(
                    label="Make Chart Round", value=radar_chart.round,
                    on_change=lambda: radar_chart.__setattr__('round', not radar_chart.round),
                    margin=ft.Margin.all(10)
                ),
                shad.Switch(
                    label="Show Interval Labels", value=radar_chart.show_tick_labels,
                    on_change=lambda: radar_chart.__setattr__('show_tick_labels', not radar_chart.show_tick_labels), 
                    margin=ft.Margin.only(bottom=10, left=10, right=10)
                ),
                shad.Switch(
                    label="Rotate Chart Nodes", value=radar_chart.rotate_node_titles,
                    on_change=lambda: radar_chart.__setattr__('rotate_node_titles', not radar_chart.rotate_node_titles), 
                    margin=ft.Margin.only(bottom=10, left=10)
                ),
                ft.Row([
                    ft.Text(
                        "\t\tInterval Count", style=ft.TextStyle(weight=ft.FontWeight.BOLD),
                        tooltip="Increase or Decrease the number of lines between the center and outer edge of the chart"
                    ),
                    ft.IconButton(
                        ft.Icons.REMOVE_OUTLINED, ft.Colors.ERROR, 
                        mouse_cursor=ft.MouseCursor.CLICK, on_click=lambda: radar_chart.update_tick_count(-1), data="subtract"
                    ),
                    ft.IconButton(
                        ft.Icons.ADD_OUTLINED, ft.Colors.PRIMARY, 
                        mouse_cursor=ft.MouseCursor.CLICK, on_click=lambda: radar_chart.update_tick_count(1), data="add"
                    ),
                ], spacing=0),
                ft.TextField(
                    value=str(radar_chart.min_value),
                    label="Min Value", expand=True,
                    on_blur=lambda e: radar_chart.set_min_value(int(e.control.value)),
                    data="min_value",
                    input_filter=ft.NumbersOnlyInputFilter(),
                    margin=ft.Margin.only(top=6, left=10, right=10), 
                    border=ft.OutlineInputBorder(side=ft.BorderSide(color=ft.Colors.OUTLINE_VARIANT), border_radius=4),
                    dense=True
                ),
                ft.TextField(
                    value=str(radar_chart.max_value),
                    label="Max Value", expand=True,
                    on_blur=lambda e: radar_chart.set_max_value(int(e.control.value)),
                    input_filter=ft.NumbersOnlyInputFilter(),
                    data="max_value",
                    margin=ft.Margin.only(top=6, left=10, right=10), 
                    border=ft.OutlineInputBorder(side=ft.BorderSide(color=ft.Colors.OUTLINE_VARIANT), border_radius=4),
                    dense=True
                )
            ],
            open_on_tap=True
        ),
    ]
    
    
    # Sidebar body controls we pass in
    sidebar_body_ctrls = [
        ft.Row([    # Label dataset
            ft.Text(f"Data Sets", style=ft.TextStyle(weight=ft.FontWeight.BOLD, size=16)), 
            ft.IconButton(      # Create new dataset button
                ft.Icons.ADD_CIRCLE_OUTLINE_OUTLINED,
                ft.Colors.PRIMARY,
                mouse_cursor=ft.MouseCursor.CLICK,
                on_click=radar_chart.add_dataset,
            ),
        ], spacing=0),
        sidebar_dataset_column, # Column to hold our sidebar dataset controls
        ft.Row([    # Label Nodes
            ft.Text(f"Nodes", style=ft.TextStyle(weight=ft.FontWeight.BOLD, size=16)),
            ft.IconButton(      # Create new node button
                ft.Icons.ADD_CIRCLE_OUTLINE_OUTLINED,
                ft.Colors.PRIMARY,
                on_click=lambda : radar_chart.add_node(f"Node {len(radar_chart.nodes) + 1}"),
                mouse_cursor=ft.MouseCursor.CLICK,
            ),
        ]),
        sidebar_nodes_column,
        ft.Container(height=10),    # Spacer
    ]       

    sidebar_width, set_sidebar_width = ft.use_state(0)

    #radar_chart.sidebar_notes_label.margin = None

    # Set up our main conent
    return WidgetView(
        ft.Row(
            spacing=0, expand=True, 
            alignment=ft.MainAxisAlignment.END, 
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Column([
                    dataset_keys,
                    chart,
                ], expand=3, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                Sidebar(radar_chart, story, sidebar_width, sidebar_header_ctrls, sidebar_body_ctrls)
            ]
        ),
        padding=0,
        on_size_change=lambda e: set_sidebar_width(e.width / int(4 if not story.app.is_mobile else 3)),
        size_change_interval=50,
    )
