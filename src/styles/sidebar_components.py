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
    def create_tie_ctrl(char: str) -> ft.Row:

        character = story.get_widget_by_id(char)
        if not character:
            print("Could not find characer in create_rel_char_ctrl")
            return ft.Container()  # Return an empty container if character not found

        return ft.Container( 
            ft.Row([
                ft.Text(character.title, weight=ft.FontWeight.W_600, overflow=ft.TextOverflow.ELLIPSIS),   # Char name
                ft.IconButton(      # Remove button
                    ft.Icons.CLOSE, ft.Colors.ERROR, 
                    tooltip=Tooltip(f"Untie {character.title} from this {str(obj.tag).split('_')[0].capitalize()}"),
                    mouse_cursor=ft.MouseCursor.CLICK,
                    on_click=lambda: obj.remove_tie(char),
                    data=char, 
                )
                ], spacing=0, margin=ft.Margin.only(left=8), tight=True
            ),
            bgcolor=ft.Colors.SURFACE_CONTAINER_HIGH, 
            border_radius=4,
            padding=ft.Padding.only(left=6),
        )
        

    # Pass in the characters you want
    def create_search_bar_ctrls(characters: dict):
        return [
            ft.ListTile(
                title=char_name,
                data=char_id,
                on_click=handle_adding_ties,
            ) for char_id, char_name in characters.items()
        ] 

    # Adds the character to data and a control to the column
    async def handle_adding_ties(e: ft.Event[ft.IconButton]):
        new_char_id = e.control.data
        obj.add_tie(new_char_id)
        await close_search_bar()

    # Handles when we type in search bar to filter our characters list
    async def handle_change(e: ft.Event[ft.SearchBar]):
        nonlocal ties_search_bar, excluded_widgets
        set_search_bar_value(e.control.value)
        query = e.control.value.strip().lower()
        set_excluded_widgets({k: v for k, v in all_excluded_widgets.items() if v.lower().startswith(query)} if query else all_excluded_widgets)
        
    # Opens search bar and populates correct controls
    async def open_search_bar(e=None):
        reset_search_bar()
        await ties_search_bar.open_view()

    # Reset the value of the search bar
    def reset_search_bar(e=None):
        set_excluded_widgets(all_excluded_widgets)
        set_search_bar_value("")

    # When closing search bar, reset it and close the view
    async def close_search_bar(e=None):
        reset_search_bar()
        await ties_search_bar.close_view()

    # Stable list of all excluded characters used for query's
    all_excluded_widgets = {
        widget.id: widget.title
        for widget in story.widgets.values() if widget.id not in obj.ties and widget.id != obj.id
    }

    # Characters not currently relevant to this plotline
    excluded_widgets, set_excluded_widgets = ft.use_state({
        widget.id: widget.title
        for widget in story.widgets.values() if widget.id not in obj.ties and widget.id != obj.id
    })

    # Build UI to display all ties in our data
    ties_row = ft.Row(
        [create_tie_ctrl(char) for char in obj.ties],
        wrap=True, margin=ft.Margin.only(bottom=10)
    )  

    search_bar_value, set_search_bar_value = ft.use_state("")

    # Search bar for adding ties
    ties_search_bar = ft.SearchBar(
        value=search_bar_value, view_elevation=4,
        controls=create_search_bar_ctrls(excluded_widgets), 
        bar_padding=ft.Padding.only(left=6, right=6),
        divider_color=ft.Colors.PRIMARY,
        bar_bgcolor=ft.Colors.SURFACE_CONTAINER_HIGH,
        bar_hint_text="Search character names here",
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
                    ft.Icon(ft.Icons.INFO_OUTLINE, ft.Colors.OUTLINE, 16)
                ]
            ),
            ties_row,
            ties_search_bar,
        ] 
    )     