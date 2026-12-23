'''
UI styling for the main workspace area of appliction that holds our widgets (tabs)
Returns our container with our formatting areas inside the workspace area.
The stories 'mast_stack' holds our 'master_row', which contains our five pins: top, left, main, right, and bottom.
Overtop that, we append our drag targets when we start dragging a widget (tab). Thats why its a stack
'''

import flet as ft
from models.views.story import Story
from models.widget import Widget
import json
from styles.colors import dark_gradient
import asyncio
import os
import flet_shadcn_ui as shad
from copy import deepcopy
from styles.icons import all_icons
from contexts.contexts import StoryContext
from models.widgets.note import NoteView
from models.widgets.manuscript import ManuscriptView
from models.widgets.template import TemplateView
from models.widgets.bar_chart import BarChartView
from models.widgets.relationship_map import RelationshipMapView
from models.widgets.kanban import KanbanView
from models.widgets.radar_chart import RadarChartView
from models.widgets.plotline import PlotlineView
from models.widgets.map import MapView
from models.widgets.plot_chart import PlotChartView
from models.widgets.web_view import WebViewView


# Return the appropriate view for a given widget based on its tag
def get_widget_view(widget: Widget, story: Story):
    tag = widget.tag if widget else None
    match tag:
        case 'manuscript':
            return ManuscriptView(widget, story)
        case 'note':
            return NoteView(widget, story)
        case 'bar_chart':
            return BarChartView(widget, story)
        case 'relationship_map':
            return RelationshipMapView(widget, story)
        case 'kanban':
            return KanbanView(widget, story)
        case 'radar_chart':
            return RadarChartView(widget, story)
        case 'plotline':
            return PlotlineView(widget, story) 
        case 'map':
            return MapView(widget, story)
        case 'plot_chart':
            return PlotChartView(widget, story)
        case 'web_view':
            return WebViewView(widget, story)
        case _:
            return TemplateView(widget, story)
      

# Placeholder tab control for when there are no widgets in the workspace
def create_placeholder_tab_ctrl() -> ft.Tab:
    return ft.Tab(" ")

# Placeholder tab view for when there are no widgets in the workspace
def create_placeholder_tab_view() -> ft.Container:
    return ft.Container(
        ft.Text("Select or create a widget to get started", theme_style=ft.TextThemeStyle.TITLE_LARGE, color=ft.Colors.ON_SURFACE_VARIANT), 
        expand=True, alignment=ft.Alignment.CENTER
    )

# Creates a new tab control for the given widget
@ft.component
def Tab(widget: Widget, hide_widget: callable) -> ft.Tab:

    # Set our icon based on what type of widget we have
    icon = all_icons.get(widget.icon)

    # Set the icon contrl
    tab_icon = ft.Icon(icon, color=widget.color)  

    # Title of the text in the tab
    tab_title = ft.Text(
        widget.title, weight=ft.FontWeight.BOLD, size=16, 
        color=ft.Colors.ON_SURFACE, overflow=ft.TextOverflow.ELLIPSIS, expand=True
    )

    # Button to remove the widget from the workspace
    hide_widget_button = ft.IconButton(    # Hide widget button on right side of tab
        scale=0.8,
        on_click=hide_widget,    # Calls remove_widget_from_workspace. Just keep it this way for consistency with other widget actions
        icon=ft.Icons.CLOSE_ROUNDED,
        icon_color=ft.Colors.OUTLINE,
        tooltip="Hide",
        mouse_cursor=ft.MouseCursor.CLICK,
        data=widget.id
    )
        
    # Set the tab itself
    tab = ft.Tab(ft.Row([tab_icon, tab_title, hide_widget_button]), data=widget.id) 
    return tab

@ft.component
def WorkspaceTabBar(active_widget: Widget | None, workspace_widgets: list[Widget], hide_widget: callable):

    tab_controls = ft.use_memo(
        lambda: [Tab(widget, hide_widget) for widget in workspace_widgets] if workspace_widgets else [create_placeholder_tab_ctrl()],
        [tuple(id(widget) for widget in workspace_widgets)]
    )

    return ft.TabBar(
        tabs=tab_controls,
        scrollable=True,
        indicator_color=active_widget.color if active_widget else ft.Colors.TRANSPARENT,
        divider_height=2,
        enable_feedback=False,
        label_padding=ft.Padding.only(left=6),
        width=0 if not workspace_widgets else None
    )

def build_views_list(workspace_widgets: list[Widget], story: Story) -> list[ft.Control]:
    ''' Returns an empty container for each widget except the visible one, which it returns the widget view for'''

    views = []

    for i, widget in enumerate(workspace_widgets):
        if i != story.workspace_selected_index:
            views.append(ft.Container(ft.ProgressRing(width=50, height=50), expand=True, alignment=ft.Alignment.CENTER))  # Empty container for non-visible widgets
        else:
            views.append(get_widget_view(widget, story))

    if not views:
        views.append(create_placeholder_tab_view())

    return views

# Our workspace object that is stored in our story object
@ft.component
def Workspace(story: Story, visible: bool=True):

    #print("Workspace")
    
    # Sets our new selected index when we change tabs and updates the tab bar indicator color to match the new selected tab
    async def tab_change(e: ft.Event):
        ''' Set our new '''
        await asyncio.sleep(0.1)    # Wait for animation to finish before setting data to new tab
        story.workspace_selected_index = int(e.data)

    # Sanitize the widgets if deleted, renamed, stale files
    for w_id in story.visible_widgets.copy():
        if not story.get_widget_by_id(w_id):
            story.visible_widgets.remove(w_id)
            story.notify()

    # Clamp select index
    if story.workspace_selected_index >= len(story.visible_widgets):
        story.workspace_selected_index = max(0, len(story.visible_widgets) - 1)

    # Grab only the visible widgets and sort them by their index
    widget_identities = tuple(id(story.get_widget_by_id(w_id)) for w_id in story.visible_widgets)
    workspace_widgets = ft.use_memo(
        lambda: [story.get_widget_by_id(w_id) for w_id in story.visible_widgets],
        [story.visible_widgets, widget_identities],
    )    
        
    # Build at tab bar with tabs for each widget
    active_widget = workspace_widgets[story.workspace_selected_index] if workspace_widgets and len(workspace_widgets) > story.workspace_selected_index else None
    tab_bar = WorkspaceTabBar(active_widget, workspace_widgets, story.hide_widget, key=f"{story.id}:workspace_tab_bar")

    widget_views = ft.use_memo(
        #lambda: build_views_list(workspace_widgets, story),    # More performative builds
        lambda: [get_widget_view(widget, story) for widget in workspace_widgets] if workspace_widgets else [create_placeholder_tab_view()],
        dependencies=[story.visible_widgets, widget_identities, story.workspace_selected_index]
    )

    # Build our tab view that holds each widget
    tab_view = ft.TabBarView(
        controls=widget_views,     # Adds each widget
        expand=True
    )

    # Build our tabs control
    tabs = ft.Tabs(
        expand=True, 
        length=len(workspace_widgets) if workspace_widgets else 1,
        selected_index=story.workspace_selected_index,  
        on_change=tab_change,
        animation_duration=100,
        key=f"{story.id}:workspace_tabs",
        content=ft.Column(
            expand=True, spacing=0,
            controls=[
                tab_bar,
                tab_view
            ]
        ),
    )    


    return ft.Container(
        expand=True, 
        gradient=dark_gradient,
        border_radius=6,
        border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
        margin=ft.Margin.only(bottom=6, right=6),
        visible=visible,
        content=tabs,
        key=f"{story.id}:workspace_container"
    )