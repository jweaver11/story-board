''' Sidebar components used by'''

import flet as ft
import asyncio
from styles.text_fields import TextField
from models.views.story import Story
from styles.tooltip import Tooltip
from dataclasses import dataclass

# Our notes label and collumn that holds our sidebar
@ft.component
def NotesColumn(obj, sidebar_column_ref: ft.Ref[ft.Column]) -> ft.Column:

    # Handles hiding our new note button and focusing our new note textfield
    async def handle_new_note_clicked(e=None):
        set_adding_note(True)
        await asyncio.sleep(0.05)
        await new_note_tf_ref.current.focus()

    # Create a new note in data, then add it to the column
    async def save_new_note(e: ft.Event[ft.TextField]):
        obj.add_note(label=e.control.value)
        await asyncio.sleep(0.05)
        await sidebar_column_ref.current.scroll_to(offset=-1, duration=200)

    # Hide tf and show button
    def handle_new_note_blur(e=None):
        set_adding_note(False)
        set_new_note_value("")

    adding_note, set_adding_note = ft.use_state(False)
    new_note_value, set_new_note_value = ft.use_state("")

    # Refs
    new_note_tf_ref = ft.use_ref(ft.Ref(ft.TextField()))
    

    sidebar_notes_label = ft.Row([
        ft.Text("Notes", style=ft.TextStyle(weight=ft.FontWeight.W_500, size=16)),
        ft.IconButton(
            ft.Icons.NEW_LABEL_OUTLINED, ft.Colors.PRIMARY, 
            tooltip="Add Note",
            on_click=handle_new_note_clicked,
            mouse_cursor="click",
            visible=not adding_note
        ),
        ft.TextField(
            value=new_note_value,
            visible=adding_note,
            on_submit=save_new_note, 
            expand=True,
            ref=new_note_tf_ref,
            on_blur=handle_new_note_blur, 
            margin=ft.Margin.only(left=4),
            bgcolor=ft.Colors.SURFACE_CONTAINER_HIGH,
            dense=True, capitalization=ft.TextCapitalization.SENTENCES,
            border=ft.OutlineInputBorder(side=ft.BorderSide(color=ft.Colors.TRANSPARENT), border_radius=4),
            label="New Note Label", label_style=ft.TextStyle(weight=ft.FontWeight.BOLD, italic=True, size=16, color=ft.Colors.PRIMARY)
        )
    ], spacing=0)



    return ft.Column(
        spacing=0,
        controls=[  
        sidebar_notes_label,
        *[Note(obj, idx, value) for idx, value in enumerate(obj.notes)], 
    ]
    )

# Returns a textfield of the note control
@ft.component
def Note(obj, note_idx: int, note_data: dict) -> TextField:
    return TextField(
        note_data.get('value', ''), label=note_data.get('label', ''), data=note_idx, expand=True, 
        on_blur=lambda e: obj.save_note(note_idx, e.control.value), 
        capitalization=ft.TextCapitalization.SENTENCES, multiline=True, dense=True,
        margin=ft.Margin.only(bottom=10),
        suffix_icon=ft.IconButton(
            ft.Icons.DELETE_OUTLINED, 
            ft.Colors.ERROR, 
            on_click=lambda: obj.delete_note(note_idx), 
            mouse_cursor=ft.MouseCursor.CLICK,
            style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8)),
        )
    )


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
            ft.Text(f"Ties", style=ft.TextStyle(weight=ft.FontWeight.W_600, size=16), margin=ft.Margin.only(bottom=4)), 
            ties_row,
            ties_search_bar,
        ] 
    )     