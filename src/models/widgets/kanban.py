"""Kanban board widget."""

import uuid
from models.app import app
import flet as ft
import flet_shadcn_ui as shad
import asyncio
from models.views.story import Story
from models.widget import Widget
from styles.colors import colors
from styles.highlight_button import HighlightButton
import math
from styles.tooltip import Tooltip

BOARD_BG_COLOR = ft.Colors.SURFACE
CARD_BG_COLOR = ft.Colors.SURFACE_CONTAINER_HIGH
BOARD_WIDTH = 300


class Kanban(Widget):
    def __init__(self, title: str, directory_path: str, story: Story, data: dict = {}, is_new: bool = False):
        super().__init__(title=title, directory_path=directory_path, story=story, data=data, is_new=is_new)

        if self.is_new:
            self.data.update({
                'tag': "kanban",
                'color': app.settings.get('widget_defaults', {}).get('kanban', {}).get('color', 'primary'),
                'board_data': [
                    {
                        'column_title': '', 
                        'color': 'primary',
                        'cards': [
                            {'value': '', 'strikethrough': False}
                        ],
                    }
                ],
            })

    def build(self):
        super().build()

        def textfield_border(color=ft.Colors.TRANSPARENT, focused_color=ft.Colors.PRIMARY):
            return {
                ft.ControlState.DEFAULT: ft.UnderlineInputBorder(
                    side=ft.BorderSide(width=2, color=color, stroke_align=ft.BorderSideStrokeAlign.OUTSIDE), #border_radius=0,
                ),
                ft.ControlState.FOCUSED: ft.UnderlineInputBorder(
                    side=ft.BorderSide(color=focused_color, width=2), #border_radius=0,
                ),
            }

        boards = self.data.setdefault('board_data', [])

        def new_card_data():
            return {'value': '', 'strikethrough': False}

        def save():
            self.update_data(board_data=boards)

        def reorder(e, items):
            if e.old_index is None or e.new_index is None:
                raise ValueError("Reorder event is missing an index")
            if e.old_index == e.new_index:
                return
            items.insert(e.new_index, items.pop(e.old_index))
            e.control.controls.insert(e.new_index, e.control.controls.pop(e.old_index))
            save()
            e.control.update()

        def identity_index(items, item):
            return next(index for index, value in enumerate(items) if value is item)

        def color_popover(set_color, board: dict):
            def close(e=None):
                popover.open = False
                popover.update()

            def toggle(e):
                popover.open = not popover.open
                popover.update()

            def select(e):
                set_color(e.control.data)
                close()

            popover = shad.Popover(
                shad.MenuItem(
                    leading=ft.Icon(ft.Icons.COLOR_LENS_OUTLINED, board.get('color', ft.Colors.OUTLINE), size=20),
                    content=ft.Row(
                        [ft.Text("Color"), ft.Icon(ft.Icons.ARROW_RIGHT, ft.Colors.OUTLINE, size=16)],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    on_click=toggle, close_on_click=False,
                ),
                ft.Column([
                    shad.MenuItem(
                        content=ft.Icon(ft.Icons.CIRCLE, color=color, size=20),
                        on_click=select, close_on_click=True, data=color, tooltip=color,
                    ) for color in colors
                ], tight=True, spacing=0, width=100, height=240, scroll=ft.ScrollMode.AUTO),
                on_dismiss=close,
            )
            return popover

        def build_board(board: dict):
            cards = board.setdefault('cards', [])

            def build_card(card):
                def save_value(e):
                    card['value'] = e.control.value
                    save()

                def toggle_strikethrough(e):
                    card['strikethrough'] = not card.get('strikethrough', False)
                    decoration = ft.TextDecoration.LINE_THROUGH if card['strikethrough'] else ft.TextDecoration.NONE
                    value_field.text_style.decoration = decoration
                    done_chip.selected = card['strikethrough']
                    save()
                    value_field.update()
                    done_chip.update()

                def delete_card(e):
                    index = identity_index(cards, card)
                    cards.pop(index)
                    card_list.controls.pop(index)
                    save()
                    card_list.update()

                decoration = ft.TextDecoration.LINE_THROUGH if card.get('strikethrough', False) else ft.TextDecoration.NONE
                value_field = ft.TextField(
                    value=card.get('value', ''), hint_text="Describe your task",
                    dense=True, multiline=True, capitalization=ft.TextCapitalization.SENTENCES,
                    text_style=ft.TextStyle(size=14, weight=ft.FontWeight.BOLD, decoration=decoration, decoration_thickness=2),
                    border=textfield_border(),
                    on_change=save_value, expand=True,
                    content_padding=ft.Padding.symmetric(horizontal=0, vertical=10),
                    margin=ft.Margin.only(right=8),
                    
                )
                done_chip = ft.Chip(
                    label="Done", padding=0,
                    selected=card.get('strikethrough', False),
                    on_select=toggle_strikethrough,
                    tooltip=Tooltip("Mark Done"),
                    selected_color=ft.Colors.SURFACE,
                    visual_density=ft.VisualDensity.COMPACT,
                )
                delete_chip = ft.Chip(
                    padding=0,
                    label=ft.Icon(ft.Icons.DELETE_OUTLINE, ft.Colors.ERROR, size=16),
                    on_click=delete_card,
                    tooltip=Tooltip("Delete card"),
                    visual_density=ft.VisualDensity.COMPACT,
                )
                card_control = ft.Container(
                    ft.Row(
                        spacing=0,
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
                    key=str(uuid.uuid4()),
                    border_radius=8, 
                    margin=ft.Margin.symmetric(vertical=5, horizontal=0),
                )
                return card_control

            async def add_card(e):
                card = new_card_data()
                cards.append(card)
                card_list.controls.append(build_card(card))
                save()
                card_list.update()
                await asyncio.sleep(0.05)
                await card_list.parent.scroll_to(offset=-1, duration=200)
                
            def delete_board(e):
                index = identity_index(boards, board)
                boards.pop(index)
                boards_lv.controls.pop(index)
                save()
                boards_lv.update()

            def set_board_color(color):
                nonlocal header_control
                board['color'] = color
                save()
                board_control.controls[0] = build_header_ctrl(board)
                card_list.footer.content.color = board.get('color', 'on_surface')
                board_control.controls[2].content.content.color = board.get('color', 'on_surface')
                board_control.update()

            def save_title(e):
                board['column_title'] = e.control.value
                save()

            def build_header_ctrl(board: dict) -> ft.Control:
                menu = shad.ContextMenu(
                    HighlightButton(ft.Icon(ft.Icons.MORE_HORIZ, board.get('color', 'on_surface')), use_padding=True),
                    [
                        color_popover(set_board_color, board),
                        shad.Separator(ft.Margin.symmetric(vertical=4)),
                        shad.MenuItem("Delete", ft.Icon(ft.Icons.DELETE_OUTLINE, ft.Colors.ERROR, 20), on_click=delete_board),
                    ],
                    open_on_tap=True,
                    tooltip=Tooltip("Column options"),
                )
    
                header_tf = ft.TextField(
                    value=board.get('column_title', ''), hint_text="Column title", expand=True,
                    dense=True, capitalization=ft.TextCapitalization.WORDS,
                    text_style=ft.TextStyle(weight=ft.FontWeight.W_600, size=16),
                    border=textfield_border(ft.Colors.OUTLINE_VARIANT, board.get('color', 'on_surface')),
                    on_change=save_title, 
                    multiline=True,
                    content_padding=ft.Padding.symmetric(horizontal=8, vertical=10),
                    cursor_color=board.get('color', 'on_surface'),
                    suffix_icon=menu
                )
                return ft.Container(
                    ft.Row([
                        header_tf,
                    ],),
                    border_radius=8,
                    #margin=ft.Margin.only(left=8)
                )

            card_list = ft.ReorderableListView(
                controls=[build_card(card) for card in cards],
                footer=shad.Button(
                    ft.Icon(ft.Icons.ADD_CIRCLE_OUTLINE_OUTLINED, board.get('color', 'on_surface')), 
                    bgcolor=CARD_BG_COLOR, hover_bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST, 
                    on_click=add_card, size=shad.ButtonSize.SM,
                    margin=ft.Margin.only(top=5),
                ),
                show_default_drag_handles=False,
                on_reorder=lambda e: reorder(e, cards),
                margin=ft.Margin.only(left=8, right=8, top=8, bottom=8),
                expand=True,
            )
            
            header_control = build_header_ctrl(board)
            
            board_control = ft.Column(
                spacing=0, 
                expand=True, 
                tight=True,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    header_control, 
                    ft.Column([card_list], expand=True, scroll=ft.ScrollMode.HIDDEN, tight=True),
                    ft.GestureDetector(
                        ft.ReorderableDragHandle(
                            ft.Icon(ft.Icons.DRAG_INDICATOR, board.get('color', 'on_surface'), rotate=math.pi / 2), 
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
                margin=ft.Margin.only(right=10, top=10, left=10), 
                key=str(uuid.uuid4()),
                border_radius=8,
            )

        async def add_board(e):
            board = {'column_title': '', 'cards': [new_card_data()], 'color': 'primary'}
            boards.append(board)
            boards_lv.controls.append(build_board(board))
            save()
            boards_lv.update()
            await asyncio.sleep(0.05)
            await self.content.controls[0].scroll_to(offset=-1, duration=200)

        is_mac = self.page.platform.is_apple()

        boards_lv = ft.ReorderableListView(
            controls=[build_board(board) for board in boards],
            horizontal=True, expand=True, show_default_drag_handles=False,
            on_reorder=lambda e: reorder(e, boards),
        )

        self.description_tf.bgcolor = ft.Colors.SURFACE
        self.description_tf.margin = ft.Margin.only(left=6, right=6)
        self.description_tf.label = "Scope"
        self.description_tf.hint_text = "What parts of your story this Kanban Board covers..."
        self.description_tf.hint_style = ft.TextStyle(italic=True)

        self.padding = ft.Padding.only(top=10, left=10, right=10, bottom=5)
        self.padding = ft.Padding.only(bottom=5)
        #self.bgcolor = ft.Colors.SURFACE_CONTAINER

        self.content = ft.Column([
            ft.Row(
                expand=True, 
                scroll=ft.Scrollbar(orientation=ft.ScrollbarOrientation.TOP), 
                spacing=0,
                controls=[
                    boards_lv,
                    shad.Button(
                        ft.Icon(ft.Icons.ADD_CIRCLE_OUTLINE_OUTLINED, ft.Colors.PRIMARY), 
                        bgcolor=ft.Colors.SURFACE, hover_bgcolor=ft.Colors.SURFACE_CONTAINER, 
                        on_click=add_board, size=shad.ButtonSize.SM,
                        margin=ft.Margin.only(top=10, right=10),
                        #rotate=math.pi / 2
                    )
                ], 
                
            ),
            ft.Row([self.description_tf]),
        ], expand=True)
