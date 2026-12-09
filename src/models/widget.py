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
from utils.safe_string_checker import return_safe_name
from dataclasses import dataclass, field, fields, asdict, is_dataclass
from utils.delete_file import delete_file
from contexts.contexts import StoryContext
from utils.check_unique import get_filename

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
    notes: list = field(default_factory=list)                # Several widgets have notes{'label': str(), 'value': str()}
    images: list = field(default_factory=lambda: ["", "", "", "", ""])     # images of this widget. Only template uses it, but Connection Maps view them as well
    created_at: float = field(default_factory=lambda: time.time())
    has_shown_new_widget_toast: bool = False     # Certain widgets have info toasts to show when first created
    
    # If we need a save or not
    dirty: bool = True

    # The miniwidget currently visible in the sidebar
    visible_mw_id: str = ""

    # State tracking for widgets
    w: int = 0
    h: int = 0

    # Marks us dirty whenever a change happens
    def __setattr__(self, name, value):
        # super() here resolves to object (ft.observable copies this method into a mixed class), so call Observable explicitly to notify subscribers
        ft.Observable.__setattr__(self, name, value)
        if name != "dirty":
            self.dirty = True


    # Writes our current data to the correct json file if we are dirty
    async def save_file(self):
        if self.dirty:
            print("Saving widget to file: ", self.title)

            file_path = os.path.join(self.directory_path, get_filename(self.title, self.tag))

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
                
            except Exception as e:
                print(f"Error saving widget {self.title} to file: {e}")
            finally:
                self.dirty = False

    

    async def rename(self, new_name: str):
        # Called when submitting our textfield.
        ''' Checks that we're unique and renames the widget if so. on_blur is auto called after this, so we handle that as well '''   
        ft.context.page.pop_dialog()
        story = ft.use_context(StoryContext)

        # Check no widgets of that type and directory path with the new name exist
        for widget in story.widgets.values():
            if widget.get_filename() == self.get_filename(test_title=new_name):
                ft.context.page.show_dialog(shad.Toast(f"A widget with the name '{new_name}' already exists in the current folder.", variant=shad.ToastVariant.DESTRUCTIVE))
                return
        
        # If we delete the old file successfully, update the title and save to new file
        if await delete_file(self.get_filename()):
            self.title = new_name
            await self.save_file()  # Force a file save to its new home straight away
        
    def is_name_free(self, title: str, directory: str) -> bool:
        ''' True if no other widget with our tag and this safe title lives in the directory (same filename). Shows a toast if not '''
        from utils.check_unique import check_widget_unique
        story = ft.use_context(StoryContext)
        if check_widget_unique(story, title, self.id, self.tag, directory):
            return True
        tag = str(self.tag).replace('_', ' ')
        ft.context.page.show_dialog(shad.Toast(f"A {tag} named '{title}' already exists in that folder", variant=shad.ToastVariant.DESTRUCTIVE))
        return False

    # Called when moving widget files
    async def move_file(self, new_directory: str) -> bool:
        ''' Deletes our old file and updates our directory, then saves the new file there '''

        # If didn't move, don't run logic
        if new_directory == self.data.get('directory_path', ''):
            return False

        # The destination may already hold a widget with our tag and name
        if not self.is_name_free(self.data.get('title', ''), new_directory):
            return False

        ft.context.page.show_dialog(shad.Toast(f"Moving {self.data.get('title', '')}..."))

        # Delete our old file
        if await self.delete_file():
 
            # If it was successful, update our directory path and key, then save our new file
            
            self.update_data(**{'directory_path': new_directory})
            await self.save_file()

            # Reload the rail to apply changes
            self.story.tree_view_rail.reload_rail()
            ft.context.page.pop_dialog()
            return True
        else:
            ft.context.page.show_dialog(shad.Toast(f"Failed to move {self.data.get('title', '')}"))
            return False
        
    # Called when mouse hovers over the tab part of the widget
    def set_mouse_coords(self, e: ft.PointerEvent):
        ''' Updates our mouse x/y state for opening menu at mouse position '''
        self.story.mouse_x = e.global_position.x
        self.story.mouse_y = e.global_position.y

    # Called when our widget resizes so we can track size 
    async def _set_size(self, e: ft.LayoutSizeChangeEvent[ft.Container]):
        self.w = e.width
        self.h = e.height
        await self._set_sidebar_size()  # Adjusts our sidebar size

    # Called when the interactive viewer finishes a scale interaction
    async def handle_iv_transform(self, e: ft.ScaleEndEvent[ft.InteractiveViewer]):
        transform = await e.control.get_transform()
        self.update_data(**{
            'interactive_viewer': {
                'scale': transform.scale,
                'translation_x': transform.translation_x,
                'translation_y': transform.translation_y
            }
        })
    
       
    # Called to hide the widget from the workspace
    async def hide_widget(self, e=None):
        ''' Hides this widget from the workspace but keeps it in the story and rail '''

        # Remove us from the stories visible widgets list
        if self.data.get('id', '') in self.story.data.get('visible_widgets', []):
            self.story.data.get('visible_widgets', []).remove(self.data.get('id'))
            
            # Widgets that must be rendered on the page to save
            if self.data.get('tag', '') == "manuscript":        # or self.data.get('tag', '') == "canvas" or self.data.get('tag', '') == "map" or self.data.get('tag', '') == "canvas_board":    
                await self.save_file() 
                #if self.data.get('tag', '') == "canvas_board":
                    #self.canvases_list.clear()  # Remove stale canvas references
            await self.story.workspace.remove_widget_from_workspace(self)
    
    
    # Called when the delete button is clicked in the menu options
    def delete_clicked(self, e=None):
        ''' Deletes this file from the story '''

        async def _delete_confirmed(_=None):
            ''' Deletes the widget after confirmation '''
            
            if await self.delete_file():
                self.story.widgets.pop(self.data.get('id', ''), None)   # Remove ourselves from the story's widgets
                
            self.story.tree_view_rail.reload_rail()    # Reload the rail to reflect the deletion

            if self.data.get('id') in self.story.data.get('visible_widgets', []):
                await self.story.workspace.remove_widget_from_workspace(self)  # Remove ourselves from the workspace if we were visible

            ft.context.page.pop_dialog()

        # Append an overlay to confirm the deletion
        dlg = shad.Dialog(
            title=f"Are you sure you want to delete {self.data.get('title', '')} forever? This cannot be undone!",
            actions=[
                shad.Button("Cancel", on_click=lambda: ft.context.page.pop_dialog(), color=ft.Colors.ERROR, variant=shad.ButtonVariant.OUTLINE, size=shad.ButtonSize.SM),
                shad.Button(f"Delete '{self.data.get('title', '')}'", on_click=_delete_confirmed, variant=shad.ButtonVariant.DESTRUCTIVE, size=shad.ButtonSize.SM),
            ]
        )

        ft.context.page.show_dialog(dlg)
        

    # Called when mouse hovers over the map
    async def _get_coords(self, e: ft.PointerEvent):
        ''' Sets our coordinate positions for menus and passing in new items '''
        self.story.mouse_x = e.global_position.x
        self.story.mouse_y = e.global_position.y
        self.l = e.local_position.x
        self.t = e.local_position.y

    # Calls undo or redo task on the widget, if it has those functions
    async def undo_task(self):
        return
    async def redo_task(self):
        return

    async def handle_export(self) -> bytes:
        ''' Returns a screenshot of the widget as bytes. Only widgets that have a canvas or image can return a screenshot '''

        # Build a copy of us to show in the dialog, since we may be hidden
        copy_widget = self.story.rebuild_widget(self)
        copy_widget.visible = True
        copy_widget.width = self.w if self.w > 0 else ft.context.page.width
        copy_widget.height = self.h if self.h > 0 else ft.context.page.height

        dlg = ft.AlertDialog(
            title=ft.Text("Export Screenshot", weight=ft.FontWeight.BOLD),
            content=ft.InteractiveViewer(ft.Container(copy_widget, ignore_interactions=True), expand=True, constrained=False),
            actions=[
                ft.TextButton("Close", on_click=lambda: ft.context.page.pop_dialog(), style=ft.ButtonStyle(mouse_cursor="click")),
                ft.TextButton("Export", style=ft.ButtonStyle(mouse_cursor="click", color=ft.Colors.PRIMARY)),
            ]
        )

        ft.context.page.show_dialog(dlg)

    def track_size(self, e: ft.LayoutSizeChangeEvent):
        self.w = e.width
        self.h = e.height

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
        ink=True, border_radius=4, bgcolor=ft.Colors.SURFACE,
        shadow=ft.BoxShadow(0, 1, ft.Colors.SURFACE),
        padding=ft.Padding.symmetric(horizontal=0, vertical=0),
        height=40
    )

# Called in constructor to build our sidebar controls
@ft.component
def Sidebar(widget: Widget, ctrls: list=[]):

    print("Sidebar")

    # Handles hiding our new note button and focusing our new note textfield
    async def handle_new_note_clicked(e=None):
        set_adding_note(True)
        await asyncio.sleep(0.05)
        await new_note_tf_ref.current.focus()

    # Create a new note in data, then add it to the column
    async def save_new_note(e: ft.Event[ft.TextField]):
        widget.add_note(label=e.control.value)
        await asyncio.sleep(0.05)
        await sidebar_notes_column_ref.current.scroll_to(offset=-1, duration=200)

    # Saves the value of the note
    def save_note_content(e: ft.Event[ft.TextField]):
        note_idx = e.control.data
        widget.save_note(note_idx, e.control.value)
        
    # Returns a textfield of the note control
    @ft.component
    def create_new_note_ctrl(note_idx: int, note_data: dict) -> TextField:
        return TextField(
            note_data.get('value', ''), label=note_data.get('label', ''), data=note_idx, expand=True, on_blur=save_note_content, 
            capitalization=ft.TextCapitalization.SENTENCES, multiline=True, dense=True,
            suffix_icon=ft.IconButton(ft.Icons.DELETE_OUTLINED, ft.Colors.ERROR, on_click=delete_note, mouse_cursor=ft.MouseCursor.CLICK)
        )

    # Deletes the note from data and then the column and updates the indices
    def delete_note(e: ft.Event):
        note_idx = e.control.parent.data
        widget.delete_note(note_idx)

    # Hide tf and show button
    def handle_new_note_blur(e=None):
        set_adding_note(False)
        set_new_note_value("")

    
    adding_note, set_adding_note = ft.use_state(False)
    new_note_value, set_new_note_value = ft.use_state("")

    # Refs
    new_note_tf_ref = ft.use_ref(ft.Ref(ft.TextField()))
    sidebar_notes_column_ref = ft.use_ref(ft.Ref(ft.Column()))
    
    # Header that is shared by all widgets using the sidebar. Gives them a title, open settings button, and close button
    sidebar_header = ft.Row(
        spacing=0,
        controls=[
            SidebarTitleTextField(
                value=widget.title,
                on_blur=lambda e: widget.__setattr__("title", e.control.value), 
            )
        ]
    )


    # Footer in the sidebar to hold the description textfield and any other controls that need to be at the bottom of the sidebar
    sidebar_footer = ft.Row([Description(widget)])

    # The label for Notes with a new note button and textfield
    sidebar_notes_label = ft.Row([
        ft.Text("Notes", style=ft.TextStyle(weight=ft.FontWeight.BOLD, size=16), selectable=True),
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
    ], spacing=0, margin=ft.Margin.only(top=10))

    

    sidebar_notes_column = ft.Column(
        [create_new_note_ctrl(idx, value) for idx, value in enumerate(widget.notes)], 
        ref=sidebar_notes_column_ref
    )

    # Where we build the different content in each sidebar
    sidebar_body = ft.Column([*ctrls, sidebar_notes_label, sidebar_notes_column], scroll=ft.ScrollMode.AUTO, expand=True, spacing=0,)

    
    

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
                width=0 if not widget.sidebar_visible else widget.w / 4,
                #on_size_change=resize_sidebar,
                size_change_interval=50,
                animate=ft.Animation(500, ft.AnimationCurve.FAST_LINEAR_TO_SLOW_EASE_IN),
                content=ft.Column([     # Holds our header seperated by the body
                    sidebar_header, 
                    ft.Divider(),
                    sidebar_body,
                    sidebar_footer
                ], expand=True, spacing=0)
            )
        ]
    )

@ft.component
def Description(widget: Widget):
    # Description textfield we use in the sidebar
    return ft.TextField(
        value=widget.description, 
        label="Description",
        bgcolor=ft.Colors.SURFACE_CONTAINER_HIGH,
        margin=ft.Margin.only(top=4),
        border=ft.OutlineInputBorder(side=ft.BorderSide(color=ft.Colors.TRANSPARENT), border_radius=4),
        multiline=True, dense=True, expand=True, 
        on_blur=lambda e: widget.__setattr__('description', e.control.value),
        capitalization=ft.TextCapitalization.SENTENCES,
        label_style=ft.TextStyle(weight=ft.FontWeight.BOLD, italic=True, size=16, color=ft.Colors.PRIMARY) 
    )   

    # Builds functionality for widget
@ft.component
def build(self):

    return

    # Events to handle this shid
    #ft.on_mounted()    # Function to run when a component is mounted
    #ft.on_unmounted()  # Function to run when a component is unmounted
    #ft.on_updated()    # Function to run when a component is updated
    #ft.use_callback()  # Memoizing a callback function so we don't recreate it unneccessarily
    #ft.use_memo()      # Returns same value between renders unless there is a change
    #ft.use_ref()       # Give us a mutable persistant value without re-rendering
    #ft.use_effect()     # Run side functions when component mounts


        
@ft.component
def WidgetView(widget: Widget, content: ft.Control, **kwargs):
    return ft.Container(
        content=content,
        padding=kwargs.get('padding', 10),
        on_size_change=widget.track_size,
        size_change_interval=50,
    )


@ft.component
def ColorPopover(widget: Widget, icon_color: str='', set_color: callable=None):

    def get_color_options() -> list[ft.Control]:
        ''' Returns a list of all available colors for icon changing '''

        def handle_set_color(e: ft.Event[shad.MenuItem]):
            set_open(False) # Close the popover when a color is selected
            if not set_color:
                widget.__setattr__('color', e.control.data) # Default to change the widgets color
            else:
                set_color(e.control.data)   # Run the provided set_color callback if available

        # List for our colors when formatted
        color_controls = [] 

        # Create our controls for our color options
        for color in colors:
            color_controls.append(
                shad.MenuItem(
                    content=ft.Icon(ft.Icons.CIRCLE, color=color, size=20),
                    on_click=handle_set_color, 
                    data=color,
                )
            )

        return color_controls

    open, set_open = ft.use_state(False)

    return shad.Popover(
        shad.MenuItem(
            leading=ft.Icon(ft.Icons.COLOR_LENS_OUTLINED, icon_color if icon_color else widget.color, size=20),
            content=ft.Row([ft.Text("Color"), ft.Icon(ft.Icons.ARROW_RIGHT, ft.Colors.OUTLINE, size=16)], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            trailing=ft.Icons.ARROW_RIGHT,
            on_click=lambda: set_open(not open),
            close_on_click=False,
        ),
        ft.Column(get_color_options(), tight=True, spacing=0, width=100, height=min(375, ft.context.page.height * 0.45), scroll=ft.ScrollMode.AUTO),
        open=open,
        on_dismiss=lambda: set_open(False)
    )