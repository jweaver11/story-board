import flet as ft
from models.views.story import Story
from styles.tooltip import Tooltip

@ft.component
def RelevantCharactersSearchBar(obj, story: Story) -> ft.Column:
    ''' Search bar for adding relevant characters to the plotline, or plot point'''

    print("RelevantCharactersSearchBar")

    # Create a control for the relevant character in data, with a remove button
    def create_relevant_character_ctrl(char: str) -> ft.Row:

        character = story.get_widget_by_id(char)
        if not character:
            print("Could not find characer in create_rel_char_ctrl")
            return ft.Container()  # Return an empty container if character not found

        return ft.Container( 
            ft.Row([
                ft.Text(character.title, weight=ft.FontWeight.W_600, overflow=ft.TextOverflow.ELLIPSIS),   # Char name
                ft.IconButton(      # Remove button
                    ft.Icons.CLOSE, ft.Colors.ERROR, 
                    tooltip=Tooltip(f"Remove {character.title} from relevant characters for this plotline"),
                    mouse_cursor=ft.MouseCursor.CLICK,
                    on_click=lambda: obj.remove_relevant_character(char),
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
                on_click=handle_adding_relevant_characters,
            ) for char_id, char_name in characters.items()
        ] 

    # Adds the character to data and a control to the column
    async def handle_adding_relevant_characters(e: ft.Event[ft.IconButton]):
        new_char_id = e.control.data
        obj.add_relevant_character(new_char_id)
        await close_search_bar()

    # Handles when we type in search bar to filter our characters list
    async def handle_change(e: ft.Event[ft.SearchBar]):
        nonlocal character_search_bar, excluded_characters
        set_search_bar_value(e.control.value)
        query = e.control.value.strip().lower()
        set_excluded_characters({k: v for k, v in all_excluded_characters.items() if v.lower().startswith(query)} if query else all_excluded_characters)
        
    # Opens search bar and populates correct controls
    async def open_search_bar(e=None):
        reset_search_bar()
        await character_search_bar.open_view()

    # Reset the value of the search bar
    def reset_search_bar(e=None):
        set_excluded_characters(all_excluded_characters)
        set_search_bar_value("")

    # When closing search bar, reset it and close the view
    async def close_search_bar(e=None):
        reset_search_bar()
        await character_search_bar.close_view()

    # Stable list of all excluded characters used for query's
    all_excluded_characters = {
        widget.id: widget.title
        for widget in story.widgets.values() if widget.tag == 'character' and widget.id not in obj.relevant_characters
    }

    # Characters not currently relevant to this plotline
    excluded_characters, set_excluded_characters = ft.use_state({
        widget.id: widget.title
        for widget in story.widgets.values() if widget.tag == 'character' and widget.id not in obj.relevant_characters
    })

    # Build UI to display all relevant characters in our data
    relevant_characters_row = ft.Row(
        [create_relevant_character_ctrl(char) for char in obj.relevant_characters],
        wrap=True, margin=ft.Margin.only(bottom=10)
    )  

    search_bar_value, set_search_bar_value = ft.use_state("")

    # Search bar for adding relevant characters
    character_search_bar = ft.SearchBar(
        value=search_bar_value, view_elevation=4,
        controls=create_search_bar_ctrls(excluded_characters), 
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
            ft.Text(f"Relevant Characters", style=ft.TextStyle(weight=ft.FontWeight.W_600, size=16), margin=ft.Margin.only(bottom=4)), 
            relevant_characters_row,
            character_search_bar,
        ] 
    )     