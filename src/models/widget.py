'''
An extended flet Canvas that acts as a size aware container that is the parent class of all our story objects. 
A widget is essentially a tab Handles uniform UI, and has some functionality all objects need for easy data use.
Every widget has its own json file
Only Widgets create mini widgets
'''

import flet as ft
from models.views.story import Story
import os
import json
from styles.colors import dark_gradient
from styles.colors import colors
import flet.canvas as cv
import asyncio
import uuid
from styles.text_fields import TextField, SidebarTitleTextField
import time
import flet_shadcn_ui as shad
from utils.sanitize import sanitize
from dataclasses import dataclass, field, fields, asdict, is_dataclass
from utils.delete_file import delete_file
from contexts.contexts import StoryContext, SettingsContext
from utils.check_unique import get_filename
from styles.sidebar_notes import NotesColumn

@ft.observable
@dataclass
class Widget:

    title: str
    directory_path: str
    tag: str

    id: str = field(default_factory=lambda: str(uuid.uuid4()))

    description: str = ""
    color: str = "primary"                  
    sidebar_visible: bool = True               # Whether to show the sidebar. Widgets that use it set to True in their own data
    notes: list[str] = field(default_factory=list)                # Several widgets have notes{'label': str(), 'value': str()}
    images: list[str] = field(default_factory=lambda: ["", "", "", "", ""])     # images of this widget. Only template uses it, but Connection Maps view them as well
    created_at: float = field(default_factory=lambda: time.time())
    has_shown_new_widget_toast: bool = False     # Certain widgets have info toasts to show when first created
    
    # If we need a file write or note
    dirty: bool = True

    # Marks us dirty whenever a change happens
    def __setattr__(self, name, value):
        # super() here resolves to object (ft.observable copies this method into a mixed class), so call Observable explicitly to notify subscribers
        ft.Observable.__setattr__(self, name, value)
        if name != "dirty" and not name.startswith("_"):
            self.dirty = True


    # Writes our current data to the correct json file if we are dirty
    async def save_file(self) -> bool:
        if self.dirty:
            print("Saving widget to file: ", self.title)

            file_path = self.get_file_path()

            try:
                os.makedirs(self.directory_path, exist_ok=True)     # Make sure directory exists still
                # Convert our data to dict
                widget_data = {
                    widget_field.name: getattr(self, widget_field.name)
                    for widget_field in fields(self)
                }
                
                # Save our json data to the file
                with open(file_path, "w", encoding='utf-8') as f:   
                    def _to_json(o):    # Converts sub dataclasses to dict
                        if is_dataclass(o):
                            return {f_.name: getattr(o, f_.name) for f_ in fields(o)}
                        return str(o)
                    json.dump(widget_data, f, indent=4, default=_to_json)
                    self.dirty = False
                
            except Exception as e:
                print(f"Error saving widget {self.title} to file: {e}")
                return False

        return True

    def get_file_path(self) -> str:
        return os.path.join(self.directory_path, get_filename(self.title, self.tag))

        
    def is_name_free(self, title: str, directory: str) -> bool:
        ''' True if no other widget with our tag and this safe title lives in the directory (same filename). Shows a toast if not '''
        from utils.check_unique import check_widget_unique
        story = ft.use_context(StoryContext)
        if check_widget_unique(story, title, self.id, self.tag, directory):
            return True
        tag = str(self.tag).replace('_', ' ')
        ft.context.page.show_dialog(shad.Toast(f"A {tag} named '{title}' already exists in that folder", variant=shad.ToastVariant.DESTRUCTIVE))
        return False
    
    # Sets the first image that we use as a thumbnail as the passed in str
    def set_thumnail(self, img: str):
        self.images[0] = img
        self.notify()
        
    def add_note(self, label: str=""):
        self.notes.append({'label': label, 'value': ''})

    def save_note(self, idx: int, value: str):
        if len(self.notes) > idx:
            self.notes[idx]['value'] = value

    def delete_note(self, idx: int):
        if len(self.notes) > idx:
            self.notes.pop(idx)

@ft.component
def ToggleSidebarButton(widget: Widget):
    ''' Button to collapse/expand the sidebar for this widget'''
    return ft.Container(
        ft.Icon(
            ft.Icons.KEYBOARD_DOUBLE_ARROW_LEFT_ROUNDED if not widget.sidebar_visible else ft.Icons.KEYBOARD_DOUBLE_ARROW_RIGHT_ROUNDED,
            ft.Colors.PRIMARY, 
        ),
        on_click=lambda: widget.__setattr__("sidebar_visible", not widget.sidebar_visible),
        ink=True, 
        border_radius=ft.BorderRadius.only(top_left=6, bottom_left=6), 
        bgcolor=ft.Colors.SURFACE,
        shadow=ft.BoxShadow(0, 1, ft.Colors.SURFACE),
        padding=ft.Padding.symmetric(horizontal=0, vertical=0),
        height=40
    )

# Called in constructor to build our sidebar controls
@ft.component
def Sidebar(
    widget: Widget, 
    width: int=None, 

    # Widgets can pass in additional controls added to the header or body
    header_ctrls: list=[],  # Go to end of the header row
    body_ctrls: list=[],  # Go to end of the body column

    # If widget wants to override the header, body, and footer, they use these parameters
    header: ft.Control=None,
    body: ft.Control=None,
    footer: ft.Control=None,
):

    print("Sidebar")


    #async def rename(e=None):
        #await story.rename_widget(widget.id, edit_title_tf_ref.current.value)

    
    #edit_title_tf_ref = ft.use_ref(ft.Ref(ft.TextField()))
    
    # Header that is shared by all widgets using the sidebar. Gives them a title, open settings button, and close button
    sidebar_header = ft.Row(
        spacing=0,
        controls=[
            SidebarTitleTextField(
                value=widget.title,
                on_blur=lambda e: widget.__setattr__('title', e.control.value), 
                #ref=edit_title_tf_ref,
                #disabled=True
            ),
            #ft.Text(
                #value=widget.title,
                ##style=ft.TextStyle(weight=ft.FontWeight.W_600, size=24),
                #expand=True,
                #overflow=ft.TextOverflow.ELLIPSIS
            #),
            *header_ctrls
        ]
    )


    # Footer in the sidebar to hold the description textfield and any other controls that need to be at the bottom of the sidebar
    sidebar_footer = ft.Row([Description(widget)])

    sidebar_column_ref = ft.use_ref(ft.Ref(ft.Column()))

    # Where we build the different content in each sidebar
    sidebar_body = ft.Column([*body_ctrls, NotesColumn(widget, sidebar_column_ref)], scroll=ft.ScrollMode.HIDDEN, expand=True, spacing=0, ref=sidebar_column_ref)

    #ft.on_mounted(set_sidebar_size)
    

    # Container on right side of widgets to hold mini widgets or sidebar info
    return ft.Row(
        spacing=0,
        tight=True,
        controls=[
            ToggleSidebarButton(widget),
            ft.Container(
                padding=ft.Padding.all(10),
                shadow=ft.BoxShadow(0, 1, ft.Colors.SURFACE), 
                bgcolor=ft.Colors.SURFACE,
                border_radius=ft.BorderRadius.only(top_right=6, bottom_right=6),
                width=0 if not widget.sidebar_visible else width if width is not None else ft.context.page.width / 4,
                size_change_interval=50,
                animate=ft.Animation(500, ft.AnimationCurve.FAST_LINEAR_TO_SLOW_EASE_IN),
                content=ft.Column([     # Holds our header seperated by the body
                    header if header is not None else sidebar_header, 
                    ft.Divider(),
                    body if body is not None else sidebar_body,
                    footer if footer is not None else sidebar_footer
                ], expand=True, spacing=0)
            )
        ]
    )

@ft.component
def Description(widget: Widget, **kwargs):
    # Description textfield we use in the sidebar
    return ft.TextField(
        value=widget.description, 
        label=kwargs.get('label', "Description"),
        bgcolor=kwargs.get('bgcolor', ft.Colors.SURFACE_CONTAINER_HIGHEST),
        margin=kwargs.get('margin', ft.Margin.only(top=4)),
        border=ft.OutlineInputBorder(side=ft.BorderSide(color=ft.Colors.TRANSPARENT), border_radius=4),
        multiline=True, dense=True, expand=True, 
        on_blur=lambda e: widget.__setattr__('description', e.control.value),
        capitalization=ft.TextCapitalization.SENTENCES,
        label_style=ft.TextStyle(weight=ft.FontWeight.BOLD, italic=True, size=16, color=ft.Colors.PRIMARY) 
    )   

        
@ft.component
def WidgetView(widget: Widget, content: ft.Control, **kwargs):
    return ft.Container(
        content=content,
        expand=True,
        **kwargs
    )

    # Events to handle this shid
    #ft.on_mounted()    # Function to run when a component is mounted
    #ft.on_unmounted()  # Function to run when a component is unmounted
    #ft.on_updated()    # Function to run when a component is updated
    #ft.use_callback()  # Memoizing a callback function so we don't recreate it unneccessarily
    #ft.use_memo()      # Returns same value between renders unless there is a change
    #ft.use_ref()       # Give us a mutable persistant value without re-rendering
    #ft.use_effect()     # Run side functions when component mounts


