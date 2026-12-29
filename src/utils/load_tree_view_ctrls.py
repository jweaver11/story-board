''' 
Loads all data in a directory and adds it to expansion tiles or to rail (column) for uniform look 
When called recursively, only the parent expansion tile argument is provided
When called initially when there is no parent dropdown, a column is provided instead
'''

import flet as ft
import os
import json
from models.views.story import Story, Folder
from view_components.desktop.rail_folder import RailFolder
from view_components.desktop.rail_file import RailFile
from view_components.mobile.mobile_rail_file import MobileRailFile
from view_components.mobile.mobile_rail_folder import MobileRailFolder
from dataclasses import dataclass


def sort_entries(sort_method: str, entrys: list) -> list:
    '''Sort folders or files by the selected rail sort method, preserving their controls.'''

    if sort_method not in (
        "alphabetical", "alphabetical_reversed",
        "color", "color_reversed",
        "creation_date", "creation_date_reversed",
    ):
        return entrys

    reverse = sort_method.endswith("_reversed")
    method = sort_method.removesuffix("_reversed")

    def sort_key(entry):

        if not entry.data:
            print("Entry has no data:", entry)
            return ""  # Return a default value if entry has no data

        if method == "alphabetical":
            return (entry.data.get('title') or '').lower()
        if method == "color":
            return (entry.data.get('color') or '').lower()
        return entry.data.get('created_at') or 0

    return sorted(entrys, key=sort_key, reverse=reverse)

def load_folder_ctrls(
    sort_method: str,   # Sort method we are using
    story: Story,    # Story reference for any story related data
    folder: Folder,  # The directory to load data from
    settings,    # Settings reference for any settings related data
    should_indent: bool=False,   # If we are not top most folder and should indent the controls
    is_mobile: bool=False,
) -> list[ft.Control]:

    #print("Loading folder ctrls for folder: ", folder.name)

    # Init list for sub folders and widgets
    folders: list[Folder] = []
    widgets: list[dataclass] = []

    folder_views: list[ft.Control] = []
    widget_views: list[ft.Control] = []

    # Go through this folders children and separate them into folders and widgets
    for child in folder.children:
        child_folder = story.get_folder_by_id(child)
        child_widget = story.get_widget_by_id(child)
        
        if child_folder:
            folders.append(child_folder)
        elif child_widget:
            widgets.append(child_widget)
        else:
            print("Unknown child type:", child)

    

    # Go through our sub folders first
    for sub_folder in folders:
        

        # Desktop
        if not is_mobile:
            
            folder_view = RailFolder(
                sub_folder,
                story,
                load_folder_ctrls,
                settings,
                sort_method,
                key=f"rail_folder_{sub_folder.id}",
            )
            sort_data = {'color': sub_folder.color, 'created_at': sub_folder.created_at, 'title': sub_folder.name}
            folder_view.data = sort_data
            
        # Mobile
        else:
            folder_view = MobileRailFolder(
                sub_folder,
                story,
                load_folder_ctrls,
                settings,
                sort_method,
                key=f"mobile_rail_folder_{sub_folder.id}",
            )
            sort_data = {'color': folder.color, 'created_at': folder.created_at, 'title': folder.name}
            folder_view.data = sort_data

        # Indent if not in base folder
        if should_indent:
            folder_view = ft.Row(
                data=sort_data,   # Set data for sorting
                spacing=0, 
                vertical_alignment=ft.CrossAxisAlignment.START,
                controls=[
                    ft.Container(bgcolor=ft.Colors.OUTLINE_VARIANT, width=2, height=29, clip_behavior=ft.ClipBehavior.NONE),
                    folder_view
                ]
            )

        folder_views.append(folder_view)

    # Now go through our files
    for widget in widgets:
        
        if not is_mobile:

            # Create the file item
            file = RailFile(
                widget,
                story.show_widget,
                story.rename_widget,
                story.delete_widget,
                key=f"rail_file_{widget.id}",
            )

            sort_data = {'color': widget.color, 'created_at': widget.created_at, 'title': widget.title}
            file.data = sort_data

            
        else:
            file = MobileRailFile(
                widget,
                story.show_widget,
                story.rename_widget,
                story.delete_widget,
                key=f"rail_file_{widget.id}",
            )
            sort_data = {'color': widget.color, 'created_at': widget.created_at, 'title': widget.title}
            file.data = sort_data

        if should_indent:
            file.expand = True
            file = ft.Row(
                spacing=0,
                data=sort_data,
                controls=[
                    ft.Container(bgcolor=ft.Colors.OUTLINE_VARIANT, width=2, height=29, clip_behavior=ft.ClipBehavior.NONE),
                    file
                ], 
            )

        widget_views.append(file)
    
    folder_views = sort_entries(sort_method, folder_views)
    widget_views = sort_entries(sort_method, widget_views)

    # Return the list of sorted controls
    return folder_views + widget_views
    