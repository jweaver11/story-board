import flet as ft
from models.widget import Widget
from styles.rail_folder import RailFolder
from styles.colors import colors
from styles.text_fields import TextField
import os
import asyncio
import math
import flet_shadcn_ui as shad
from styles.highlight_button import HighlightButton
from styles.icons import all_icons
from styles.text_styles import ContextMenuTextStyle

# Class for items within a tree view on the rail
@ft.component
def RailFile(widget: Widget):

    # Set our widget reference and tag
    tag = widget.tag

    icon = all_icons.get(tag)

    # Set our text style
    text_style = ft.TextStyle(
        size=14,
        color=ft.Colors.ON_SURFACE,
        weight=ft.FontWeight.W_500,
        overflow=ft.TextOverflow.ELLIPSIS,
    )

    # Get icon color from widget data if it exists
    icon_color = widget.color

    
    # Called when this item is right clicked
    def get_menu_options() -> list[ft.Control]:
        ''' Pops open a column of the menu options for this tree view item'''

        async def handle_rename(e=None):
            pass
            #edit_title_tf.visible = True
            #title_text.visible = False
            #update()
            #await edit_title_tf.focus()


        return [
            ft.Row([ft.Text(f"{widget.title}", style=ContextMenuTextStyle())], alignment=ft.MainAxisAlignment.CENTER, margin=ft.Margin.only(bottom=4)),
            ColorPopover(widget),
            shad.Separator(margin=ft.Margin.symmetric(vertical=4)),
            shad.MenuItem(
                leading=ft.Icon(ft.Icons.EDIT_OUTLINED, widget.color, size=20), 
                content="Rename", 
                on_click=handle_rename, 
            ),   
             
            shad.Separator(margin=ft.Margin.symmetric(vertical=4)),
            shad.MenuItem(
                leading=ft.Icon(ft.Icons.DELETE_OUTLINE_ROUNDED, ft.Colors.ERROR, size=20), content="Delete", 
                on_click=widget.delete_clicked, close_on_click=True, 
            ),   
        ]

        
    leading_control = ft.Icon(icon, color=icon_color, margin=ft.Margin.only(left=6))

    def hide_edit_title_tf(e=None):
        edit_title_tf.visible = False
        title_text.visible = True
        #update()

    edit_title_tf = ft.TextField(
        value=widget.title,
        visible=False, expand=True,
        on_blur=hide_edit_title_tf,
        on_submit=widget.submit_rename,
        bgcolor=ft.Colors.SURFACE_CONTAINER_HIGH,
        border=ft.OutlineInputBorder(side=ft.BorderSide(color=ft.Colors.TRANSPARENT), border_radius=4),
        dense=True, capitalization=ft.TextCapitalization.SENTENCES,
    )

    title_text = ft.Text(widget.title, style=text_style, expand=True, overflow=ft.TextOverflow.ELLIPSIS)

    

    highlighting, set_highlighting = ft.use_state(False)
    context_menu = shad.ContextMenu(   # CM for opening menu when right clicking title of expansion tile
        HighlightButton(ft.Icon(ft.Icons.MORE_HORIZ, ft.Colors.ON_SURFACE_VARIANT)),
        items=get_menu_options(),
        open_on_tap=True,
        opacity=1 if highlighting else 0,
        margin=ft.Margin.only(right=6)
    )

    return ft.GestureDetector(
        on_enter=lambda: set_highlighting(True),
        on_exit=lambda: set_highlighting(False),
        #on_tap = widget.show_widget,
        mouse_cursor = ft.MouseCursor.CLICK,
        content=ft.Draggable( 
            group="widgets",
            data=widget.id,
            content_feedback=ft.TextButton(
                ft.Row(
                    controls=[ft.Icon(icon, icon_color, expand=True), ft.Text(widget.title, style=text_style, expand=True)], 
                    expand=True
                )
            ),
            content=shad.ContextMenu(
                ft.Container(
                    ft.Row([
                        leading_control, 
                        title_text,
                        edit_title_tf,
                        context_menu
                    ], spacing=6),
                    border_radius=4,
                    on_click=widget.show_widget,
                    padding=ft.Padding.symmetric(vertical=2),
                    bgcolor=ft.Colors.with_opacity(0.1, ft.Colors.ON_SURFACE) if highlighting else None
                ),
                items=get_menu_options(),
                open_on_long_press=True if ft.context.page.platform.is_mobile() else False, 
            ),
            
        )
    )

@ft.component
def ColorPopover(widget):

    open, set_open = ft.use_state(False)
    return shad.Popover(
        shad.MenuItem(
            leading=ft.Icon(ft.Icons.COLOR_LENS_OUTLINED, widget.color, size=20),
            content=ft.Row([ft.Text("Color"), ft.Icon(ft.Icons.ARROW_RIGHT, ft.Colors.OUTLINE, size=16)], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            trailing=ft.Icons.ARROW_RIGHT,
            on_click=lambda: set_open(not open),
            close_on_click=False,
        ),
        ft.Column(widget.get_color_options(), tight=True, spacing=0, width=100, height=min(375, ft.context.page.height * 0.45), scroll=ft.ScrollMode.AUTO),
        open=open,
        on_dismiss=lambda: set_open(False)
    )