''' Class for the Notes widget. Displays as its own tab for easy access to pinning '''

import flet as ft
from models.views.story import Story
from models.widget import Widget, WidgetView, Sidebar
import asyncio
import flet_shadcn_ui as shad
from styles.highlight_button import HighlightButton
import math
from dataclasses import dataclass, field
from styles.popovers import ColorPopover, SizePopover
import contexts.constants as constants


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
    icon: str = "note"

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
        #self.cards = [*[card for card in self.cards]]

    # Delete a card from the list
    def delete_card(self, idx: int):
        if 0 <= idx < len(self.cards):
            del self.cards[idx]

    def set_card_size(self, size: str):
        self.card_size = size

    # Move a card up or down in the list
    def move_card(self, idx: int, offset: int):
        cards = self.cards
        target = idx + offset
        if offset == 0 or not 0 <= idx < len(cards) or not 0 <= target < len(cards):
            return

        cards[idx], cards[target] = cards[target], cards[idx]
        self.cards = cards

def get_card_options(note: Note, idx: int, card: Card) -> list[ft.Control]:
    ''' Pops open a column of the menu options for this tree view item'''

    def set_color(new_color: str):
        card.color = new_color

    return [
        ColorPopover(note, icon_color=card.color, set_color=set_color),
        SizePopover(note, card.color, note.set_card_size),
        shad.Separator(margin=ft.Margin.symmetric(vertical=4)),
        shad.MenuItem(
            leading=ft.Icon(ft.Icons.ARROW_RIGHT_ALT_OUTLINED, card.color, 20, rotate=math.pi),
            content="Move Left",
            disabled=idx == 0,
            on_click=lambda: note.move_card(idx, -1),
        ),
        shad.MenuItem(
            leading=ft.Icon(ft.Icons.ARROW_RIGHT_ALT_OUTLINED, card.color, 20),
            content="Move Right",
            disabled=idx >= len(note.cards) - 1,
            on_click=lambda: note.move_card(idx, 1),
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
            on_click=lambda: note.delete_card(idx),
        ),
    ]

@ft.component
def CardView(idx: int, card: Card, note: Note) -> ft.Card:

    # Memoize the menu items for the card to avoid unnecessary recalculations
   # menu_items = ft.use_memo(lambda: get_card_options(note, idx, card), [idx, card, card.color, card.strikethrough])

    match note.card_size:
        case "Small":
            pixel_size = 300
        case "Medium":
            pixel_size = 400
        case "Large":
            pixel_size = 500
        case "Beefy":
            pixel_size = 600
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
        get_card_options(note, idx, card),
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
def NoteView(note: Note, story: Story):
    ''' Reloads/Rebuilds our widget based on current data '''

    # Create the new card and scroll to it
    async def handle_create_card(e=None):
        note.create_card()
        yield
        await asyncio.sleep(0.05)
        await column_ref.current.scroll_to(offset=-1, duration=200)
        
    # Column to hold our cards textfields
    card_row = ft.Row(
        controls=[
            *[CardView(idx, card, note) for idx, card in enumerate(note.cards)],     # Don't memo, since any changes that trigger the note would rebuild anyway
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

    # Sidebars width
    sidebar_width, set_sidebar_width = ft.use_state(0)

    return WidgetView(
        ft.Row([
            ft.Column([card_row], ref=column_ref, expand=True, alignment=ft.MainAxisAlignment.START, scroll=ft.ScrollMode.HIDDEN, margin=ft.Margin.only(left=10, top=10, bottom=10),),
            Sidebar(note, story, width=sidebar_width)
        ], expand=True, spacing=0),
        padding=0,
        on_size_change=lambda e: set_sidebar_width(e.width / int(4 if not story.app.is_mobile else 3)),
        size_change_interval=50,
    ) 