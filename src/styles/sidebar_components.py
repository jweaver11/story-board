''' Sidebar components used by'''

import flet as ft
import asyncio
from styles.text_fields import TextField
from models.views.story import Story
from styles.tooltip import Tooltip
from dataclasses import dataclass
import flet_shadcn_ui as shad


@ft.component
def Notes(obj: dataclass):

    return ft.Row([
        ft.TextField(
            value=obj.notes,
            on_blur=lambda e: obj.__setattr__('notes', e.control.value),
            min_height=80,
            expand=True,
            border=ft.OutlineInputBorder(side=ft.BorderSide(width=2, color=ft.Colors.OUTLINE_VARIANT), border_radius=4),
            multiline=True,
            dense=True,
            min_lines=4
        )
    ])


@ft.component
def TiesSearchBar(obj: dataclass, story: Story) -> ft.Column:
    ''' Search bar for adding ties to an element. obj must have a ties list, add_tie, and remove_tie functions'''

    # Create a control for the tie in data, with a remove button
    def create_tie_ctrl(obj_id: str) -> ft.Row:

        o = story.get_folder_by_id(obj_id)
        if not o:
            o = story.get_widget_by_id(obj_id)

        return ft.Container( 
            ft.Row([
                ft.Text(o.title if hasattr(o, "title") else o.name, weight=ft.FontWeight.W_600, overflow=ft.TextOverflow.ELLIPSIS),   # Object name
                ft.IconButton(      # Remove button
                    ft.Icons.CLOSE, ft.Colors.ERROR, 
                    tooltip=Tooltip(f"Untie {o.title if hasattr(o, 'title') else o.name} from this {str(obj.tag).split('_')[0].capitalize()}"),
                    mouse_cursor=ft.MouseCursor.CLICK,
                    on_click=lambda: story.remove_tie(obj.id, obj_id),
                    data=obj_id, 
                )
                ], spacing=0, margin=ft.Margin.only(left=8), tight=True
            ),
            bgcolor=ft.Colors.SURFACE_CONTAINER_HIGH, 
            border_radius=4,
            padding=ft.Padding.only(left=6),
        )
        

    # Pass in the widgets you want
    def create_search_bar_ctrls(objects: dict):
        return [
            ft.ListTile(
                title=o_name,
                data=o_id,
                on_click=handle_adding_ties,
            ) for o_id, o_name in objects.items()
        ] 

    # Adds the widget to data and a control to the column
    async def handle_adding_ties(e: ft.Event[ft.IconButton]):
        new_obj_id = e.control.data
        story.add_tie(obj.id, new_obj_id)
        await close_search_bar()

    # Handles when we type in search bar to filter our widgets list
    async def handle_change(e: ft.Event[ft.SearchBar]):
        nonlocal ties_search_bar, excluded_objects
        set_search_bar_value(e.control.value)
        query = e.control.value.strip().lower()
        set_excluded_objects({k: v for k, v in all_excluded_objects.items() if v.lower().startswith(query)} if query else all_excluded_objects)
        
    # Opens search bar and populates correct controls
    async def open_search_bar(e=None):
        reset_search_bar()
        await ties_search_bar.open_view()

    # Reset the value of the search bar
    def reset_search_bar(e=None):
        set_excluded_objects(build_excluded_objects())
        set_search_bar_value("")

    # When closing search bar, reset it and close the view
    async def close_search_bar(e=None):
        reset_search_bar()
        await ties_search_bar.close_view()

    # Stable list of all excluded widgets and folders used for query's, excluding this widget and the base folder. 'id': 'title/name'
    all_excluded_objects: dict[str, str] = {
        widget.id: widget.title
        for widget in story.widgets.values() if widget.id != obj.id
    } | {folder_id: folder.name for folder_id, folder in story.folders.items() if folder_id != 'base'}

    # These are the remaining excluded objects after removing those tied to this widget
    def build_excluded_objects():
        eo = all_excluded_objects.copy()
        for id in eo.copy().keys():
            for tie in story.ties:
                if tie[0] == obj.id and tie[1] == id or tie[1] == obj.id and tie[0] == id:
                    eo.pop(id, None)
        return eo
        

    # Widgets and folders not currently tied to this widget
    excluded_objects, set_excluded_objects = ft.use_state(build_excluded_objects)

    tie_ctrls = []
    for tie in story.ties:
        if tie[0] == obj.id:
            tie_ctrls.append(create_tie_ctrl(tie[1]))
        elif tie[1] == obj.id:
            tie_ctrls.append(create_tie_ctrl(tie[0]))

    # Build UI to display all ties in our data
    ties_row = ft.Row(
        tie_ctrls,
        wrap=True, margin=ft.Margin.only(bottom=10)
    )  

    search_bar_value, set_search_bar_value = ft.use_state("")

    # Search bar for adding ties
    ties_search_bar = ft.SearchBar(
        value=search_bar_value, view_elevation=4,
        controls=create_search_bar_ctrls(excluded_objects), 
        bar_padding=ft.Padding.only(left=6, right=6),
        divider_color=ft.Colors.PRIMARY,
        bar_bgcolor=ft.Colors.SURFACE_CONTAINER_HIGH,
        bar_hint_text="Search Story elements...",
        bar_shape=ft.RoundedRectangleBorder(radius=4),
        view_shape=ft.RoundedRectangleBorder(radius=4),
        bar_size_constraints=ft.BoxConstraints(min_height=40, max_height=50, max_width=400),
        on_tap=open_search_bar,
        on_tap_outside_bar=close_search_bar,
        on_change=handle_change,
        on_blur=reset_search_bar,
        capitalization=ft.TextCapitalization.WORDS,
    )

    return ft.Column(
        tight=True,
        spacing=0,
        controls=[
            ft.Row(
                margin=ft.Margin.only(bottom=4),
                tooltip=Tooltip("Tie this widget to other widgets in your story, such as characters to items."),
                controls=[
                    ft.Text(f"Ties", style=ft.TextStyle(weight=ft.FontWeight.W_600, size=16)), 
                    ft.Icon(ft.Icons.INFO_OUTLINE, ft.Colors.OUTLINE, 16, visible=not story.app.is_mobile)
                ]
            ),
            ties_row,
            ties_search_bar,
        ] 
    )     