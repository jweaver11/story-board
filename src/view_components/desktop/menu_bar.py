''' 
Class for our menubar, which will hold our file options, drawing controls, and setting shortcut
'''

import flet as ft
from contexts.contexts import AppContext, SettingsContext, StoryContext
from models.views.story import Story
from styles.text_fields import TextField
from flet_color_pickers import ColorPicker
from view_components.desktop.cloud_button import CloudButton
import math
import flet.canvas as cv
import os
import json
import asyncio
import shutil
import stat
from contexts.constants import STORIES_DIRECTORY_PATH
from utils import google_drive
import flet_shadcn_ui as shad
from styles.tooltip import Tooltip
from contexts.settings import settings_dlg
from styles.highlight_button import HighlightButton
from utils.check_unique import check_story_unique
from typing import Callable, Optional, cast
from utils.dialogs import new_story_dlg, open_story_dlg, rename_story_dlg, delete_story_dlg


@ft.component
def MenuBar():

    app = ft.use_context(AppContext)
    settings = ft.use_context(SettingsContext)
    story = ft.use_context(StoryContext)

    # State for the open dialog
    show_open_dlg, set_show_open_dlg = ft.use_state(False)
    can_open, set_can_open = ft.use_state(False)    # Whether we have selected a story or not
    selected_story = ft.use_ref(None)   # The story we have selected
    ft.use_dialog(open_story_dlg(ft.context.page, app, set_show_open_dlg, can_open, set_can_open, selected_story) if show_open_dlg else None)

    # Build the settings dialog
    show_settings_dlg, set_show_settings_dlg = ft.use_state(False)
    ft.use_dialog(settings_dlg(app, settings, set_show_settings_dlg, story) if show_settings_dlg else None)

    async def handle_settings_clicked(e=None):
        ''' Goes to the settings page '''
        if ft.context.page.route == "/tutorial":
            return ft.context.page.show_dialog(shad.Toast("Action not possible during tutorial", variant=shad.ToastVariant.DESTRUCTIVE))
        set_show_settings_dlg(True)
        

    # Create our menu bar with submenu items
    file_options = shad.ContextMenu(
        open_on_tap=True,
        #margin=ft.Margin.only(left=10),
        content=HighlightButton(content=ft.Icon(ft.Icons.MENU_OUTLINED, ft.Colors.PRIMARY), use_padding=True),
            
        items=[      # The options shown inside of our button
            shad.MenuItem(
                "Create Story",
                ft.Icon(ft.Icons.ADD_CIRCLE_OUTLINE_ROUNDED, ft.Colors.PRIMARY, size=20),
                on_click=lambda: ft.context.page.show_dialog(new_story_dlg(ft.context.page, app)),
            ),
            shad.MenuItem(
                "Open Story",
                leading=ft.Icon(ft.Icons.FOLDER_OPEN_OUTLINED, ft.Colors.PRIMARY, size=20),
                on_click=lambda: set_show_open_dlg(True),
            ),
            shad.MenuItem(
                "Rename Story",
                leading=ft.Icon(ft.Icons.EDIT_OUTLINED, ft.Colors.PRIMARY, size=20),
                disabled=story is None,
                on_click=lambda: ft.context.page.show_dialog(rename_story_dlg(ft.context.page, app, story)) if story is not None else lambda: None,
            ),
            shad.MenuItem(
                "Settings",
                leading=ft.Icon(ft.Icons.SETTINGS_OUTLINED, ft.Colors.PRIMARY, size=20),
                on_click=handle_settings_clicked,
            ),
            shad.MenuItem(
                "Delete Story", 
                leading=ft.Icon(ft.Icons.DELETE_OUTLINED, ft.Colors.ERROR, size=20),
                disabled=story is None,
                on_click=lambda: ft.context.page.show_dialog(delete_story_dlg(ft.context.page, app, story)) if story is not None else lambda: None,
            ),
        ],
    )

    settings_button = HighlightButton(content=ft.Icon(ft.Icons.SETTINGS_OUTLINED, ft.Colors.PRIMARY), use_padding=True, on_tap=handle_settings_clicked)

    return ft.Container(
        bgcolor=ft.Colors.SURFACE, 
        content=ft.Row(
            spacing=0, 
            visible=not ft.context.page.platform.is_mobile(),
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            margin=ft.Margin.only(left=6),
            controls=[
                file_options,    # File options button
                ft.Row([        # Row that has alpha text, info button, and settings button
                    ft.Text(
                        "Alpha", color=ft.Colors.PRIMARY, weight=ft.FontWeight.BOLD, 
                        tooltip=Tooltip("Storyboard is currently in alpha. Bugs are expected. More features coming soon! \nJoin the Discord (Settings -> Resources) to suggest your features and report bugs")
                    ),  # Feedback button
                    ft.Icon(
                        ft.Icons.INFO_OUTLINED, color=ft.Colors.PRIMARY, scale=.5, 
                        tooltip=Tooltip("Storyboard is currently in alpha. Bugs are expected. More features coming soon! \nJoin the Discord (Settings -> Resources) to suggest your features and report bugs")
                    ),
                    CloudButton(app),
                    settings_button,   # Settings button
                ], tight=True, spacing=0, )
            ]
        )
    )