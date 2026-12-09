''' Class for the Notes widget. Displays as its own tab for easy access to pinning '''

import flet as ft
from models.views.story import Story
from models.widget import Widget, ColorPopover, WidgetView
from styles.text_fields import TextField, UnderlinedTextField, NoLabelTextField
import asyncio
from styles.colors import colors
import flet_shadcn_ui as shad
from styles.highlight_button import HighlightButton
import math
from dataclasses import dataclass, field, fields

CARD_SIZES = ("Small", "Medium", "Large")

# Notes contain cards (note cards) with a label, body, color, and strikethrough option
@ft.observable
@dataclass
class Card:
    label: str = ''
    body: str = ''
    color: str = 'white'
    strikethrough: bool = False

@ft.observable
@dataclass
class Note(Widget):

    tag: str = "note"
    card_size: str = "medium"
    cards: list[dict] = field(default_factory=lambda: [Card()])

    # Load our card data into card objects
    def __post_init__(self):
        self.cards = [
            Card(**card) if isinstance(card, dict) else card
            for card in self.cards
        ]

    def create_card(self):
        self.cards.append(Card())

    # Delete a card from the list
    def delete_card(self, idx: int):
        if 0 <= idx < len(self.cards):
            del self.cards[idx]

    # Move a card up or down in the list
    def move_card(self, idx: int, offset: int):
        cards = self.cards
        target = idx + offset
        if offset == 0 or not 0 <= idx < len(cards) or not 0 <= target < len(cards):
            return

        cards[idx], cards[target] = cards[target], cards[idx]
        self.cards = cards

    def get_card_options(self, idx: int, card: Card) -> list[ft.Control]:
        ''' Pops open a column of the menu options for this tree view item'''

        def set_color(new_color: str):
            card.color = new_color

        return [
            ColorPopover(self, icon_color=card.color, set_color=set_color),
            #shad.Separator(margin=ft.Margin.symmetric(vertical=4)),
            SizePopover(self, card.color),
            shad.Separator(margin=ft.Margin.symmetric(vertical=4)),
            shad.MenuItem(
                leading=ft.Icon(ft.Icons.ARROW_RIGHT_ALT_OUTLINED, card.color, 20, rotate=math.pi),
                content="Move Left",
                on_click=lambda: self.move_card(idx, -1),
            ),
            shad.MenuItem(
                leading=ft.Icon(ft.Icons.ARROW_RIGHT_ALT_OUTLINED, card.color, 20),
                content="Move Right",
                on_click=lambda: self.move_card(idx, 1),
            ),
            shad.MenuItem(
                leading=ft.Icon(ft.Icons.FORMAT_STRIKETHROUGH_OUTLINED, size=20, color=card.color),
                content="Mark Done" if card.strikethrough == False else "Mark Undone",
                on_click=lambda: card.__setattr__('strikethrough', not card.strikethrough),
            ),
            
            shad.Separator(margin=ft.Margin.symmetric(vertical=4)),
            shad.MenuItem(
                leading=ft.Icon(ft.Icons.DELETE_OUTLINE_OUTLINED, size=20, color=ft.Colors.ERROR),
                content="Delete Card",
                on_click=lambda: self.delete_card(idx),
            ),
        ]

@ft.component
def CardView(card_size: str, idx: int, card: Card, note: Note) -> ft.Card:

    # Memoize the menu items for the card to avoid unnecessary recalculations
    menu_items = ft.use_memo(lambda: note.get_card_options(idx, card), [idx, card, card.color, card.strikethrough])

    match card_size:
        case "small":
            pixel_size = 300
        case "medium":
            pixel_size = 400
        case "large":
            pixel_size = 500
        case _:
            pixel_size = 400

    # Top textfield for the label
    label_tf = ft.TextField(
        value=card.label, expand=True,
        dense=True, multiline=True, width=pixel_size,
        border=ft.OutlineInputBorder(side=ft.BorderSide(color=ft.Colors.TRANSPARENT)),
        capitalization=ft.TextCapitalization.SENTENCES,
        text_style=ft.TextStyle(size=14, weight=ft.FontWeight.BOLD, decoration=ft.TextDecoration.LINE_THROUGH if card.strikethrough else ft.TextDecoration.NONE, decoration_thickness=2),
        on_blur=lambda e: card.__setattr__('label', e.control.value)
    )
    options_btn = shad.ContextMenu(
        HighlightButton(
            ft.Icon(ft.Icons.MORE_HORIZ, ft.Colors.ON_SURFACE_VARIANT),
            use_padding=True
        ),
        menu_items,
        open_on_tap=True
    )

    # Bottom textfield for the body of the card
    body_tf = ft.TextField(
        dense=True,
        border=ft.OutlineInputBorder(side=ft.BorderSide(color=ft.Colors.TRANSPARENT)),
        text_style=ft.TextStyle(size=14, decoration=ft.TextDecoration.LINE_THROUGH if card.strikethrough else ft.TextDecoration.NONE, decoration_thickness=2),
        multiline=True,
        capitalization=ft.TextCapitalization.SENTENCES,
        value=card.body, expand=True, 
        on_blur=lambda e: card.__setattr__('body', e.control.value), 
    )  


    card_ctrl = ft.Card(
        ft.Container(
            ft.Column([
                ft.Row([label_tf, options_btn], spacing=0),
                ft.Divider(ft.Colors.with_opacity(0.5, ft.Colors.OUTLINE), 2, leading_indent=10, trailing_indent=10),
                body_tf
            ], spacing=0, expand=True),
            bgcolor=ft.Colors.with_opacity(0.05, card.color),
            #border=ft.Border.all(1, ft.Colors.with_opacity(0.2, color)),
            border_radius=4,
            data=idx
        ),
        bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
        height=pixel_size * 0.75, width=pixel_size,
        shape=ft.RoundedRectangleBorder(radius=8),
        data=idx
    )
    return card_ctrl


@ft.component
def NoteView(note: Note):
    ''' Reloads/Rebuilds our widget based on current data '''

    # Create the new card and scroll to it
    async def handle_create_card(e=None):
        note.create_card()
        await asyncio.sleep(0.05)
        await column_ref.current.scroll_to(offset=-1, duration=200)
        
    # Column to hold our cards textfields
    card_row = ft.Row(
        controls=[
            *[CardView(note.card_size, idx, card, note) for idx, card in enumerate(note.cards)],
            shad.Button(
                ft.Icon(ft.Icons.ADD_CIRCLE_OUTLINE_OUTLINED, ft.Colors.PRIMARY), 
                bgcolor=ft.Colors.SURFACE, hover_bgcolor=ft.Colors.SURFACE_CONTAINER, 
                on_click=handle_create_card, size=shad.ButtonSize.SM
            )
        ], 
        wrap=True, alignment=ft.MainAxisAlignment.START, expand=True,
    )

    # Create a reference so we can scroll down to the newly added card
    column_ref = ft.use_ref(ft.Ref(ft.Column()))

    return WidgetView(
        ft.Column([card_row], ref=column_ref, expand=True, alignment=ft.MainAxisAlignment.START, scroll=ft.ScrollMode.AUTO)
    )

@ft.component
def SizePopover(note: Note, card_color: str):

    def set_size(size: str):
        set_open(False)
        note.__setattr__('card_size', size)

    open, set_open = ft.use_state(False)

    return shad.Popover(
        shad.MenuItem(
            leading=ft.Icon(ft.Icons.OPEN_IN_FULL_OUTLINED, card_color, size=20),
            content=ft.Row([ft.Text("Card Size"), ft.Icon(ft.Icons.ARROW_RIGHT, ft.Colors.OUTLINE, size=16)], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            trailing=ft.Icons.ARROW_RIGHT,
            on_click=lambda e=None: set_open(not open),
            close_on_click=False,
        ),
        ft.Column([
            shad.MenuItem(
                content=str(size),
                on_click=lambda e: set_size(e.control.data.lower()), 
                data=size,
                expand=True
            ) for size in CARD_SIZES
        ], tight=True, spacing=0, width=100),
        open=open,
        on_dismiss=lambda: set_open(False)
    )
