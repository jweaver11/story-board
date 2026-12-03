import flet as ft
from models.widget import Widget
from styles.menu_item import MenuItemButton, MenuDivider, MenuPopupMenuButton
from styles.rail_folder import RailFolder
from models.app import app
from styles.colors import colors
from styles.text_fields import TextField
import os
import asyncio
import math
from styles.snack_bar import SnackBar
import flet_shadcn_ui as shad
from styles.highlight_button import HighlightButton
from styles.icons import widget_icons
from styles.text_styles import ContextMenuTextStyle

# Class for items within a tree view on the rail
class RailFile(ft.GestureDetector):

    def __init__(
        self, 
        widget: Widget, 
    ):
        
        
        # Set our widget reference and tag
        self.widget = widget
        tag = widget.data.get('tag', 'error')

        self.icon = widget_icons.get(tag)

        # Set our text style
        self.text_style = ft.TextStyle(
            size=14,
            color=ft.Colors.ON_SURFACE,
            weight=ft.FontWeight.W_500,
            overflow=ft.TextOverflow.ELLIPSIS,
        )

        # Get icon color from widget data if it exists
        self.icon_color = widget.data.get('color', 'primary')

        # Parent constructor
        super().__init__(
            on_enter = self._highlight,
            on_exit = self._stop_highlight,
            on_tap = self.widget.show_widget,
            #on_secondary_tap = lambda: self.widget.story.open_context_menu(self.get_menu_options()),
            mouse_cursor = ft.MouseCursor.CLICK,
        )

    
    # Called when this item is right clicked
    def get_menu_options(self) -> list[ft.Control]:
        ''' Pops open a column of the menu options for this tree view item'''

        async def handle_rename(e=None):
            self.edit_title_tf.visible = True
            self.title_text.visible = False
            self.update()
            await self.edit_title_tf.focus()

        file_path = os.path.join(
            self.widget.data.get('directory_path', ''),
            f"{self.widget.data.get('id', '')}.json",
        )

        def toggle_color_popover(e=None):
            color_popover.open = not color_popover.open
            color_popover.update()

        

        return [
            ft.Row([ft.Text(f"{self.widget.data.get('title', '')}", style=ContextMenuTextStyle())], alignment=ft.MainAxisAlignment.CENTER, margin=ft.Margin.only(bottom=4)),
            color_popover := shad.Popover(
                shad.MenuItem(
                    leading=ft.Icon(ft.Icons.COLOR_LENS_OUTLINED, self.widget.data.get('color', 'primary'), size=20),
                    content=ft.Row([ft.Text("Color"), ft.Icon(ft.Icons.ARROW_RIGHT, ft.Colors.OUTLINE, size=16)], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                    trailing=ft.Icons.ARROW_RIGHT,
                    on_click=toggle_color_popover,
                    close_on_click=False,
                ),
                ft.Column(self.widget.get_color_options(), tight=True, spacing=0, width=100, height=min(375, ft.context.page.height * 0.45), scroll=ft.ScrollMode.AUTO),
            ), 
            shad.Separator(margin=ft.Margin.symmetric(vertical=4)),
            shad.MenuItem(
                leading=ft.Icon(ft.Icons.EDIT_OUTLINED, self.widget.data.get('color', 'primary'), size=20), 
                content="Rename", 
                on_click=handle_rename, 
            ),   
            shad.MenuItem(
                leading=ft.Icon(ft.Icons.FILE_DOWNLOAD_OUTLINED, self.widget.data.get('color', 'primary'), size=20), 
                content="Export", data=file_path,
                on_click=self.widget.story.handle_export,
                visible=self.widget.data.get('tag', '') == 'canvas' or self.widget.data.get('tag', '') == 'manuscript',
            ),   
            shad.Separator(margin=ft.Margin.symmetric(vertical=4)),
            shad.MenuItem(
                leading=ft.Icon(ft.Icons.DELETE_OUTLINE_ROUNDED, ft.Colors.ERROR, size=20), content="Delete", 
                on_click=self.widget.delete_clicked, close_on_click=True, 
            ),   
        ]

        # Old menu styling
        return [
            MenuPopupMenuButton(
                content=ft.Row([
                    ft.Icon(ft.Icons.COLOR_LENS_OUTLINED, self.widget.data.get('color', 'primary'), size=20),
                    ft.Text("Color", expand=True), 
                    ft.Icon(ft.Icons.ARROW_RIGHT, ft.Colors.OUTLINE, size=16)
                ]),
                items=[ft.PopupMenuItem("Red"), ft.PopupMenuItem("Green"), ft.PopupMenuItem("Blue")]
            ),
            MenuDivider(),
            MenuItemButton(
                leading=ft.Icon(ft.Icons.EDIT_OUTLINED, self.widget.data.get('color', 'primary'), size=20), 
                content=f"Rename {self.widget.data.get('title')}", 
                on_click=handle_rename, 
            ),
                        
            MenuDivider(),
            MenuItemButton(
                leading=ft.Icon(ft.Icons.FILE_DOWNLOAD_OUTLINED, self.widget.data.get('color', 'primary'), size=20), 
                content=f"Export {self.widget.data.get('title')}", data=file_path,
                on_click=self.widget.story.handle_export,
                visible=self.widget.data.get('tag', '') == 'canvas' or self.widget.data.get('tag', '') == 'manuscript',
            ),
            MenuDivider(visible=self.widget.data.get('tag', '') == 'canvas' or self.widget.data.get('tag', '') == 'manuscript'),
            MenuItemButton(
                leading=ft.Icon(ft.Icons.DELETE_OUTLINE_ROUNDED, ft.Colors.ERROR, size=20), 
                content=f"Delete {self.widget.data.get('title')}", 
                on_click=self.widget.delete_clicked, 
            ),
        ]

    # Called when hovering mouse over a tree view item
    async def _highlight(self, e=None):
        self.content.content.content.bgcolor = ft.Colors.with_opacity(0.1, ft.Colors.ON_SURFACE)
        self.context_menu.opacity = 1
        self.update()

    # Called when stopping hover over a tree view item
    async def _stop_highlight(self, e=None):
        self.content.content.content.bgcolor = ft.Colors.TRANSPARENT
        self.context_menu.opacity = 0
        self.update()


    # Called to reload our tree view file display
    def build(self):

        
        leading_control = ft.Icon(self.icon, color=self.icon_color, margin=ft.Margin.only(left=6))

        def hide_edit_title_tf(e=None):
            self.edit_title_tf.visible = False
            self.title_text.visible = True
            self.update()

        self.edit_title_tf = ft.TextField(
            value=self.widget.data.get('title', 'untitled'),
            visible=False, expand=True,
            on_blur=hide_edit_title_tf,
            on_submit=self.widget.submit_rename,
            bgcolor=ft.Colors.SURFACE_CONTAINER_HIGH,
            border=ft.OutlineInputBorder(side=ft.BorderSide(color=ft.Colors.TRANSPARENT), border_radius=4),
            dense=True, capitalization=ft.TextCapitalization.SENTENCES,
        )

        self.title_text = ft.Text(self.widget.data.get('title', 'untitled'), style=self.text_style, expand=True, overflow=ft.TextOverflow.ELLIPSIS)

        self.context_menu = shad.ContextMenu(   # CM for opening menu when right clicking title of expansion tile
            HighlightButton(ft.Icon(ft.Icons.MORE_HORIZ, ft.Colors.ON_SURFACE_VARIANT)),
            items=self.get_menu_options(),
            open_on_tap=True,
            opacity=0,
            margin=ft.Margin.only(right=6)
        )

        self.content = ft.Draggable( 
            group="widgets",
            data=self.widget.data.get('id', ""),
            content_feedback=ft.TextButton(ft.Row([ft.Icon(self.icon, self.icon_color, expand=True), ft.Text(self.widget.data.get('title', 'untitled'), style=self.text_style, expand=True)], expand=True)),
            content=shad.ContextMenu(
                ft.Container(
                    ft.Row([
                        leading_control, 
                        self.title_text,
                        self.edit_title_tf,
                        self.context_menu
                    ], spacing=6),
                    border_radius=4,
                    on_click=self.widget.show_widget,
                    padding=ft.Padding.symmetric(vertical=2),
                ),
                items=self.get_menu_options(),
                open_on_long_press=True if ft.context.page.platform.is_mobile() else False, 
            ),
            
    )