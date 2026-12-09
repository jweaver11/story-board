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
from models.isolated_controls.row import IsolatedRow
from models.isolated_controls.column import IsolatedColumn
from models.isolated_controls.tab_bar_view import IsolatedTabBarView
import asyncio
import os
import flet_shadcn_ui as shad
from copy import deepcopy
from styles.icons import all_icons
from contexts.contexts import StoryContext
from models.widgets.note import NoteView

# Return the appropriate view for a given widget based on its tag
def get_widget_view(widget: Widget):
    tag = widget.tag
    match tag:
        case "note":
            return NoteView(widget)
        case _:
            return ft.Text(f"Unknown widget type: {tag}")

# Placeholder tab control for when there are no widgets in the workspace
def create_placeholder_tab_ctrl() -> ft.Tab:
    return ft.Tab(" <- Add Widget")

# Placeholder tab view for when there are no widgets in the workspace
def create_placeholder_tab_view() -> ft.Container:
    return ft.Container(
        ft.Text(" ", theme_style=ft.TextThemeStyle.TITLE_LARGE), 
        expand=True, alignment=ft.Alignment.CENTER
    )

# Creates a new tab control for the given widget
@ft.component
def create_widget_tab_ctrl(widget: Widget, hide_widget: callable) -> ft.Tab:

    # Set our icon based on what type of widget we have
    icon = all_icons.get(widget.tag)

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
        on_click=lambda: hide_widget(widget.id),    # Calls remove_widget_from_workspace. Just keep it this way for consistency with other widget actions
        icon=ft.Icons.CLOSE_ROUNDED,
        icon_color=ft.Colors.OUTLINE,
        tooltip="Hide",
        mouse_cursor=ft.MouseCursor.CLICK,
    )
        
    # Set the tab itself
    tab = ft.Tab(ft.Row([tab_icon, tab_title, hide_widget_button]), data=widget.id) 
    return tab

# Our workspace object that is stored in our story object
@ft.component
def Workspace(visible_widgets: list[Widget], selected_idx: int, hide_widget: callable):
    
    

        
    # Sets a passed in widget as the active widget in the workspace, focusing its tab and handling data changes
    async def focus_widget(widget_id: str):
        return
        
        new_idx = next((i for i, tab in enumerate(tab_bar.tabs) if tab.data == widget_id), -1)
        if new_idx == -1:
            return
        
        await tabs.move_to(new_idx, animation_duration=100)  # Select the new widget tab
        story.update_data(**{'workspace_selected_index': new_idx})


    # Handles a click event on a tab in the workspace
    async def save_widget(e: ft.Event):
        """Save the active widget before Flet switches to another tab."""
        return
        widget = story.get_active_widget()
        if not widget:
            print("Error finding active widget in save_widget")
            return
        await widget.save_file()
        
            
    
    # Sets our new selected index when we change tabs and updates the tab bar indicator color to match the new selected tab
    async def tab_change(e: ft.Event):
        ''' Set our new '''
        return

        # Save new selected index
        new_selected_index = int(e.data)
        story.update_data(**{'workspace_selected_index': new_selected_index})

        # Set the new selected index and indicator color, then update
        tabs.selected_index = new_selected_index
        new_active_widget = tab_view.controls[new_selected_index]
        if not new_active_widget:
            print("Error: New active widget not found in tab change")
            return
        story.set_active_widget_id(new_active_widget.id)
        tab_bar.indicator_color = new_active_widget.color

        #selected_index = tabs.selected_index
        if 0 <= new_selected_index < len(tab_view.controls):
            if hasattr(new_active_widget, 'transform_iv') and new_active_widget.iv is not None:
                return
                await new_active_widget.transform_iv()

    # Saves the active widget on certain calls
    async def save_active_widget():
        return
        widget = get_active_widget()
       
        if widget and hasattr(widget, 'save_file'):
            await widget.save_file()



    story: Story = ft.use_context(StoryContext)

    # Grab only the visible widgets and sort them by their index
    visible_widgets: list = [story.get_widget_by_id(w_id) for w_id in visible_widgets]

    # Handle the selected index for errors, and grab the right indicator color for the tab ba
    #if selected_idx <= 0:
        #if len(visible_widgets) <= 0:
            #indicator_color = ft.Colors.PRIMARY
        #else:
            #indicator_color = visible_widgets[selected_idx].data.get('color', ft.Colors.PRIMARY)
    #else:
        #indicator_color = visible_widgets[selected_idx].data.get('color', ft.Colors.PRIMARY)
        

    # Build at tab bar with tabs for each widget
    tab_bar = ft.TabBar(
        tabs=[create_widget_tab_ctrl(widget, hide_widget) for widget in visible_widgets] if visible_widgets else [create_placeholder_tab_ctrl()],    
        scrollable=True, 
        #indicator_color=indicator_color, 
        divider_height=2,
        enable_feedback=False, 
        on_click=save_widget,
        label_padding=ft.Padding.only(left=6), #padding=ft.Padding.all(20)
        #divider_color=ft.Colors.TRANSPARENT
    )

    # Build our tab view that holds each widget
    tab_view = ft.TabBarView(
        controls=[get_widget_view(widget) for widget in visible_widgets] if visible_widgets else [create_placeholder_tab_view()],     # Adds each widget
        expand=True
    )

    # Build our tabs control
    tabs = ft.Tabs(
        expand=True, 
        length=len(visible_widgets) if visible_widgets else 1,
        selected_index=selected_idx,  
        on_change=tab_change,
        animation_duration=100,
        content=ft.Column(
            expand=True, spacing=0,
            controls=[
                tab_bar,
                tab_view
            ]
        ),
    )    

    # If we're empty, skip all logic
    if len(visible_widgets) <= 0:
        tab_bar.tabs.append(create_placeholder_tab_ctrl())
        tab_view.controls.append(create_placeholder_tab_view())
        tabs.length = len(tab_bar.tabs)
        tabs.selected_index = 0
        return

    return ft.Container(
        expand=True, 
        gradient=dark_gradient,
        border_radius=6,
        border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
        margin=ft.Margin.only(bottom=6, right=6),
        content=tabs
    )