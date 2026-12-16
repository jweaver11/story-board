''' Sidebar components used by'''

import flet as ft
import asyncio
from styles.text_fields import TextField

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