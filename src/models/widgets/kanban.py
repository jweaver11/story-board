"""Kanban board widget."""

import uuid
import flet as ft
import flet_shadcn_ui as shad
import asyncio
from models.views.story import Story
from models.widget import Widget, WidgetView, Description
from styles.highlight_button import HighlightButton
import math
from styles.tooltip import Tooltip
from dataclasses import dataclass, field
from styles.popovers import ColorPopover

BOARD_BG_COLOR = ft.Colors.SURFACE
CARD_BG_COLOR = ft.Colors.SURFACE_CONTAINER_HIGH
BOARD_WIDTH = 300

@ft.observable
@dataclass
class Card:
    value: str = ''
    strikethrough: bool = False

@ft.observable
@dataclass
class Board:
    cards: list[Card] = field(default_factory=lambda: [Card()])
    title: str = ''
    color: str = 'white'

    def __post_init__(self):
        self.cards = [
            Card(**card) if isinstance(card, dict) else card
            for card in self.cards
        ]
    
    def add_card(self):
        self.cards.append(Card())

    def delete_card(self, idx: int):
        self.cards.pop(idx)

    def reorder_card(self, e: ft.OnReorderEvent):
        if e.old_index == e.new_index:
            return
        cards = list(self.cards)
        cards.insert(e.new_index, cards.pop(e.old_index))
        self.cards[:] = cards

    def set_color(self, color: str):
        self.color = color

@ft.observable
@dataclass
class Kanban(Widget):

    tag: str = "kanban"
    boards: list[Board] = field(default_factory=lambda: [Board(title="To Do"), Board(title="In Progress"), Board(title="Done")])

    # Load our board data into card objects
    def __post_init__(self):
        self.boards = [
            Board(**board) if isinstance(board, dict) else board
            for board in self.boards
        ]

    def add_board(self):
        self.boards.append(Board())

    def delete_board(self, idx: int):
        self.boards.pop(idx)

    def reorder_board(self, e: ft.OnReorderEvent):
        if e.old_index == e.new_index:
            return
        boards = list(self.boards)
        boards.insert(e.new_index, boards.pop(e.old_index))
        self.boards[:] = boards
        
@ft.component
def CardView(card: Card, idx: int, delete_card: callable):

    print("CardView")
    
    card_key = ft.use_ref(lambda: str(uuid.uuid4()))

    is_mac = ft.context.page.platform.is_apple()

    decoration = ft.TextDecoration.LINE_THROUGH if card.strikethrough else ft.TextDecoration.NONE
    value_field = ft.TextField(
        value=card.value, hint_text="Describe your task",
        dense=True, multiline=True, capitalization=ft.TextCapitalization.SENTENCES,
        text_style=ft.TextStyle(size=14, weight=ft.FontWeight.BOLD, decoration=decoration, decoration_thickness=2),
        border=textfield_border(),
        on_blur=lambda e: card.__setattr__('value', e.control.value), 
        expand=True,
        content_padding=ft.Padding.symmetric(horizontal=0, vertical=10),
        margin=ft.Margin.only(right=8),
        
    )
    done_chip = ft.Chip(
        label="Done", padding=0,
        selected=card.strikethrough,
        on_select=lambda: card.__setattr__('strikethrough', not card.strikethrough),
        tooltip=Tooltip("Mark Done"),
        selected_color=ft.Colors.SURFACE,
        visual_density=ft.VisualDensity.COMPACT,
    )
    delete_chip = ft.Chip(
        padding=0,
        label=ft.Icon(ft.Icons.DELETE_OUTLINE, ft.Colors.ERROR, size=16),
        on_click=lambda: delete_card(idx),
        tooltip=Tooltip("Delete card"),
        visual_density=ft.VisualDensity.COMPACT,
    )
    card_control = ft.Container(
        ft.Row(
            spacing=4,
            expand=True,
            controls=[
                ft.GestureDetector(
                    ft.ReorderableDragHandle(ft.Icon(ft.Icons.DRAG_INDICATOR, ft.Colors.OUTLINE), ft.MouseCursor.GRAB if is_mac else None),
                    mouse_cursor=ft.MouseCursor.RESIZE_UP_DOWN
                ),
                ft.Column([
                    value_field,
                    ft.Row(
                        spacing=4, 
                        margin=ft.Margin.only(bottom=4, right=8), 
                        alignment=ft.MainAxisAlignment.END,
                        controls=[
                            done_chip, 
                            delete_chip
                        ],
                    ),
                ], spacing=6, tight=True, expand=True, horizontal_alignment=ft.CrossAxisAlignment.STRETCH),
            ]
        ),
        bgcolor=CARD_BG_COLOR,
        border_radius=6, 
        margin=ft.Margin.symmetric(vertical=3, horizontal=0),
    )
    return card_control

@ft.component
def BoardHeader(idx: int, board: Board, delete_board: callable) -> ft.Control:
    menu = shad.ContextMenu(
        HighlightButton(ft.Icon(ft.Icons.MORE_HORIZ, board.color), use_padding=True),
        [
            ColorPopover(board, board.color, board.set_color),
            shad.Separator(ft.Margin.symmetric(vertical=4)),
            shad.MenuItem(
                "Delete",
                ft.Icon(ft.Icons.DELETE_OUTLINE, ft.Colors.ERROR, 20),
                on_click=lambda: delete_board(idx)
            ),
        ],
        open_on_tap=True,
        tooltip=Tooltip("Column options"),
    )

    header_tf = ft.TextField(
        value=board.title, hint_text="Column title", expand=True,
        dense=True, capitalization=ft.TextCapitalization.WORDS,
        text_style=ft.TextStyle(weight=ft.FontWeight.W_600, size=16, color=ft.Colors.ON_SURFACE_VARIANT),
        border=textfield_border(ft.Colors.TRANSPARENT, board.color),
        on_blur=lambda e: board.__setattr__('title', e.control.value),
        multiline=True,
        content_padding=ft.Padding.symmetric(horizontal=8, vertical=10),
        cursor_color=board.color,
        suffix_icon=menu,
        margin=ft.Margin.symmetric(horizontal=8)
    )
    return ft.Container(
        ft.Row([
            header_tf,
        ],),
        border_radius=8,
        margin=ft.Margin.only(top=4),
    )

@ft.component
def BoardView(idx: int, board: Board, delete_board: callable):

    print("BoardView")

    # Adds a card with scrolling to bottom
    async def add_card(e=None):
        board.add_card()
        yield
        await asyncio.sleep(0.05)
        await card_list_ref.current.scroll_to(-1, duration=200)

    is_mac = ft.context.page.platform.is_apple()
    
    card_ctrls = ft.use_memo(
        lambda: [
            CardView(card, idx, board.delete_card, key=id(card))  
            for idx, card in enumerate(board.cards)
        ],
        dependencies=[board.cards]
    )

    card_list_ref = ft.use_ref(ft.Ref(ft.ReorderableListView()))
    card_list = ft.ReorderableListView(
        controls=[*card_ctrls],
        footer=shad.Button(
            ft.Icon(ft.Icons.ADD_CIRCLE_OUTLINE_OUTLINED, board.color), 
            bgcolor=CARD_BG_COLOR, hover_bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST, 
            on_click=add_card, size=shad.ButtonSize.SM,
            margin=ft.Margin.only(top=3),
        ),
        show_default_drag_handles=False,
        on_reorder=board.reorder_card,
        margin=ft.Margin.only(left=8, right=8, top=4, bottom=8),
        expand=True,
        ref=card_list_ref,
        #scroll=None
    )

    #card_list.scroll
    
    header_control = BoardHeader(idx, board, delete_board)
    
    board_control = ft.Column(
        spacing=0, 
        expand=True, 
        tight=True,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        controls=[
            header_control, 
            card_list,
            ft.GestureDetector(
                ft.ReorderableDragHandle(
                    ft.Icon(ft.Icons.DRAG_INDICATOR, board.color, rotate=math.pi / 2), 
                    ft.MouseCursor.GRAB if is_mac else None
                ),
                mouse_cursor=ft.MouseCursor.RESIZE_LEFT_RIGHT,
            ),
            ft.Container(height=6),    # Spacer
        ], 
    )
        
        
    return ft.Container(
        board_control,
        width=BOARD_WIDTH, 
        bgcolor=BOARD_BG_COLOR, 
        margin=ft.Margin.only(top=10, left=10), 
        border_radius=8,
    )

@ft.component
def KanbanView(kanban: Kanban, story: Story):

    print("KanbanView")

    async def add_board(e=None):
        kanban.add_board()
        yield
        await asyncio.sleep(0.05)
        await board_row_ref.current.scroll_to(offset=-1, duration=200)

    board_ctrls = [
        BoardView(idx, board, kanban.delete_board, key=id(board)) 
        for idx, board in enumerate(kanban.boards)
    ]

    boards_lv = ft.ReorderableListView(
        controls=board_ctrls,
        horizontal=True, expand=True, show_default_drag_handles=False,
        on_reorder=kanban.reorder_board,
    )

    board_row_ref = ft.use_ref(ft.Ref(ft.Row()))

    #kanban.padding = ft.Padding.only(top=10, left=10, right=10, bottom=5)
    #kanban.bgcolor = ft.Colors.SURFACE_CONTAINER

    return WidgetView(
        kanban,
        ft.Column([
            ft.Row(
                expand=True, 
                scroll=ft.Scrollbar(True, orientation=ft.ScrollbarOrientation.TOP), 
                spacing=0,
                ref=board_row_ref,
                controls=[
                    boards_lv,
                    shad.Button(
                        ft.Icon(ft.Icons.ADD_CIRCLE_OUTLINE_OUTLINED, ft.Colors.PRIMARY), 
                        bgcolor=ft.Colors.SURFACE, hover_bgcolor=ft.Colors.SURFACE_CONTAINER, 
                        on_click=add_board, 
                        size=shad.ButtonSize.SM,
                        margin=ft.Margin.only(top=10, right=10, left=10),
                        #rotate=math.pi / 2
                    )
                ], 
            ),
            ft.Row([
                Description(
                    kanban, 
                    bgcolor=ft.Colors.SURFACE,
                    margin=ft.Margin.only(left=6, right=6),
                    label="Scope",
                    hint_text="What parts of your story this Kanban Board covers...",
                    hint_style=ft.TextStyle(italic=True)
                )
            ]),
        ], expand=True),
        padding=ft.Padding.only(bottom=5)
    )

def textfield_border(color=ft.Colors.TRANSPARENT, focused_color=ft.Colors.PRIMARY) -> dict:
    return {
        ft.ControlState.DEFAULT: ft.UnderlineInputBorder(
            side=ft.BorderSide(width=2, color=color, stroke_align=ft.BorderSideStrokeAlign.OUTSIDE), #border_radius=0,
        ),
        ft.ControlState.FOCUSED: ft.UnderlineInputBorder(
            side=ft.BorderSide(color=focused_color, width=2), #border_radius=0,
        ),
    }


# TODO: Scroll to methods