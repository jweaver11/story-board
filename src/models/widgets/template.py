'''
Template widget for characters, worlds, and items.
'''

import base64
from copy import deepcopy

import flet as ft
import flet_shadcn_ui as shad

from models.dataclasses.templates import get_template
from models.views.story import Story
from models.widget import Widget, WidgetView, Description
from utils.sanitize import sanitize
from styles.tooltip import Tooltip
import asyncio
from styles.highlight_button import HighlightButton
import math
from styles.text_fields import SectionFieldTextField
from dataclasses import dataclass, field
from contexts.contexts import SettingsContext

IMAGES_SPACING = 20
IMAGES_SIZE = 250
IMAGES_ICON_SIZE = 150
MAX_IMAGES = 5

@ft.observable
@dataclass
class Template(Widget):

    tag: str # Default to character template
    selected_index: int = 0 # Which section we have selected

    sections: dict = field(default_factory=dict)

    # Build our section data if it doesn't already exist
    def load_template(self, settings):
        if not self.sections:
            data = deepcopy(settings.templates.get(self.tag, {}))
            self.sections = data


    def add_section(self, section_name: str):
        section_name = sanitize(section_name)
        if not section_name:
            ft.context.page.show_dialog(shad.Toast("Section name cannot be empty.", variant=shad.ToastVariant.DESTRUCTIVE))
            return
        if section_name not in self.sections:
            data = self.sections.copy()
            data[section_name] = {}
            self.sections = data
            self.selected_index = len(self.sections)    # Offset for overview tab
        else:
            ft.context.page.show_dialog(shad.Toast("Section name already exists.", variant=shad.ToastVariant.DESTRUCTIVE))

    def delete_section(self, section_name: str):
        if section_name in self.sections:
            data = list(self.sections.items()).copy()
            index = [i for i, (k, v) in enumerate(data) if k == section_name][0]
            data.pop(index)
            self.sections = dict(data)
            if self.selected_index > len(self.sections):
                self.selected_index = max(0, len(self.sections - 1))    # Offset overview tab

            # Adjust the selected index if the removed section was before the current selection
            if index < self.selected_index:
                self.selected_index = max(0, self.selected_index - 1)

    def rename_section(self, section_name: str, new_section_name: str):
        new_section_title = sanitize(new_section_name)
        if new_section_title and new_section_title != section_name and new_section_title not in self.sections:
            # Convert to list to before renaming to keep the order of sections intact
            data = list(self.sections.items()).copy()
            index = [i for i, (k, v) in enumerate(data) if k == section_name][0]
            data[index] = (new_section_title, data[index][1])
            self.sections = dict(data)
            ft.context.page.pop_dialog()
        else:
            ft.context.page.pop_dialog()
            ft.context.page.show_dialog(shad.Toast("Section name already exists or is invalid", variant=shad.ToastVariant.DESTRUCTIVE))

    def move_section(self, old_index: int, new_index: int):
        if 0 <= old_index < len(self.sections) and 0 <= new_index < len(self.sections):
            section_names = list(self.sections.keys())
            section_name = section_names.pop(old_index)
            section_names.insert(new_index, section_name)
            self.sections = {name: self.sections[name] for name in section_names}
            self.selected_index = new_index

        '''
        old_index = index - 1   # Offset for the overview tab
        new_index = old_index + e.control.data

        # Clamp new index to valid range - should be impossible but just in case
        if new_index < 0 or new_index >= tabs.length:
            return

        # Update the data
        section_items = list(template.sections.items())
        
        section_items[old_index], section_items[new_index] = section_items[new_index], section_items[old_index]
        
        new_sections = dict(section_items)
        
        template.data['sections'] = new_sections
        template.update_data(**{'sections': template.sections, 'selected_index': new_index + 1})
        tabs.selected_index = new_index + 1
        tab_buttons.selected_index = new_index + 1

        '''

    def add_field(self, section_name: str, field_name: str, value: str=""):
        field_name = sanitize(field_name) or ""
        if not field_name:  # Handle empty
            return
        if section_name not in self.sections:
            self.sections[section_name] = {}
        if field_name in self.sections[section_name]:
            return ft.context.page.show_dialog(shad.Toast("Field name already exists", variant=shad.ToastVariant.DESTRUCTIVE))
        self.sections[section_name][field_name] = value
        self.notify()

    def delete_field(self, section_name: str, field_name: str):
        if section_name in self.sections and field_name in self.sections[section_name]:
            del self.sections[section_name][field_name]
            self.notify()

    def update_field(self, section_name: str, field_name: str, value: str):
        if section_name in self.sections and field_name in self.sections[section_name]:
            self.sections[section_name][field_name] = value
            self.notify()

    # Resets our image in data and refreshes the images
    def clear_image(self, idx: int):
        self.images[idx] = ""
        #self.images = [img for img in self.images]
        self.notify()

    def set_image(self, idx: int, value: str):
        self.images[idx] = value
        #self.images = [img for img in self.images]
        self.notify()

# Returns a control for an image in the gallery
@ft.component
def Image(idx: int, src: str, set_image: callable, clear_image: callable, is_thumbnail: bool=False):
    ''' Returns a standardized control to set or clear an image, with the first one being the thumbnail image '''

    # Options when setting the image of a widget. Either upload, set a canvas, or clear image
    def set_image_options(index: int) -> list[ft.Control]:

        # Called when clicking our upload image button 
        async def upload_image(e: ft.Event):
            # Grab a file and upload it
            files = await ft.FilePicker().pick_files(
                allow_multiple=False, allowed_extensions=["jpg", "jpeg", "png", "webp", "jfif"],
                dialog_title="Select image"
            )
            if files:
                file_path = files[0].path
                try:
                    import base64
                    with open(file_path, "rb") as image_file:
                        encoded_string = base64.b64encode(image_file.read()).decode('utf-8')
                        set_image(index, f"{encoded_string}")
                except Exception as e:
                    print("Error uploading image: ", e)

        # Build the options
        return [
            
            shad.MenuItem(
                leading=ft.Icon(ft.Icons.IMAGE_SEARCH_OUTLINED, ft.Colors.PRIMARY, size=20),
                content="Upload Image",
                on_click=upload_image,
            ),
            shad.Separator(margin=ft.Margin.symmetric(vertical=4)),
            shad.MenuItem(
                leading=ft.Icon(ft.Icons.HIDE_IMAGE_OUTLINED, ft.Colors.ERROR, size=20),
                content="Clear Image",
                on_click=lambda: clear_image(index),
            )
        ]

    highlighting, set_highlighting = ft.use_state(False)

    return shad.ContextMenu(
        ft.GestureDetector(
            ft.Container(
                ft.Image(
                    src=src,
                    gapless_playback=True,
                    width=IMAGES_SIZE + IMAGES_SPACING if idx == 0 else IMAGES_SIZE / 2,
                    height=IMAGES_SIZE + IMAGES_SPACING if idx == 0 else IMAGES_SIZE / 2,
                    #fit=ft.BoxFit.COVER if is_thumbnail else ft.BoxFit.CONTAIN,
                    fit=ft.BoxFit.COVER,
                ) if src else ft.Icon(
                    ft.Icons.IMAGE_OUTLINED, 
                    ft.Colors.PRIMARY, 
                    size=IMAGES_ICON_SIZE if idx == 0 else IMAGES_ICON_SIZE / 2
                ), 
                clip_behavior=ft.ClipBehavior.ANTI_ALIAS, border_radius=8,
                width=IMAGES_SIZE + IMAGES_SPACING if idx == 0 else IMAGES_SIZE / 2,
                height=IMAGES_SIZE + IMAGES_SPACING if idx == 0 else IMAGES_SIZE / 2,
                bgcolor=ft.Colors.SURFACE_CONTAINER_LOW if highlighting else ft.Colors.SURFACE,
                #shape=ft.BoxShape.CIRCLE if is_thumbnail else ft.BoxShape.RECTANGLE
            ), 
            on_enter=lambda: set_highlighting(True), on_exit=lambda: set_highlighting(False), 
            mouse_cursor=ft.MouseCursor.CLICK,
            
        ), 
        set_image_options(idx),
        open_on_tap=True,
        tooltip="Upload an Image for this widget",
    )

# Builds our section ctrl for sections not in the overview tab
@ft.component
def Section(template: Template, section_name: str, section_data: dict) -> ft.Column:

    # Hides the new field text field and shows the new field button
    def hide_new_field_tf(e=None):
        new_field_tf.value = ""

    # Shows the new field text field for creating a new field within this section and hides the button
    async def new_field_clicked(e=None):
        set_show_new_field(True)
        await new_field_tf_ref.current.focus()

    show_new_field, set_show_new_field = ft.use_state(False)
    new_field_tf_ref = ft.use_ref(ft.Ref(ft.TextField()))

    # Button for creating a new field within this section
    new_field_button = ft.TextButton(
        "New Field", ft.Icon(ft.Icons.ADD_CIRCLE_OUTLINE_OUTLINED, ft.Colors.PRIMARY),
        style=ft.ButtonStyle(bgcolor=ft.Colors.SURFACE, shape=ft.RoundedRectangleBorder(radius=8), mouse_cursor=ft.MouseCursor.CLICK),
        on_click=new_field_clicked, 
        visible=not show_new_field,
    )

    # Text field for entering the name of the new field
    new_field_tf = ft.TextField(
        label="New Field Name", capitalization=ft.TextCapitalization.SENTENCES,
        visible=show_new_field, on_submit=lambda e: template.add_field(section_name, e.control.value), on_blur=lambda: set_show_new_field(False),
        dense=True, bgcolor=ft.Colors.SURFACE, data=section_name,
        ref=new_field_tf_ref,
    )

    section_row = ft.Row(
        [
            Field(template, section_name, field_name, field_value)
            for field_name, field_value in section_data.items()
        ] if section_data else [
            ft.Text("Click New Field to add fields to this section", italic=True, color=ft.Colors.ON_SURFACE_VARIANT)
        ],
        wrap=True, spacing=20, run_spacing=20, expand=True,
        vertical_alignment=ft.CrossAxisAlignment.START,
    )

    return ft.Column([section_row, new_field_button, new_field_tf], expand=True, scroll=ft.ScrollMode.HIDDEN, spacing=20) 

# Builds a normal field control for a section view not inside the overview tab
@ft.component
def Field(template: Template, section_name: str, field_name: str, field_value: str) -> ft.GestureDetector:

    show_delete_field, set_show_delete_field = ft.use_state(False)
    field_val, set_field_val = ft.use_state(field_value)

    # Delete button for removing the field
    delete_button = ft.IconButton(
        ft.Icons.DELETE_OUTLINE, ft.Colors.ERROR, 18,
        bgcolor=ft.Colors.SURFACE, height=26, width=30,
        on_click=lambda: template.delete_field(section_name, field_name),
        tooltip=Tooltip("Delete Field"), visible=show_delete_field,
        style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8), padding=ft.Padding.symmetric(vertical=4, horizontal=6), mouse_cursor=ft.MouseCursor.CLICK), 
    )

    # Textfield for the field value
    field_value_ctrl = SectionFieldTextField(
        value=field_val,
        on_change=lambda e: set_field_val(e.control.value),
        on_blur=lambda e: template.update_field(section_name, field_name, e.control.value),
        data=field_name,
    )

    # Gesture detector to show/hide delete button on hover
    return ft.GestureDetector(
        on_enter=lambda: set_show_delete_field(True), 
        on_exit=lambda: set_show_delete_field(False),
        data=field_name,
        content=ft.Column(
            spacing=4,
            controls=[
                ft.Row(
                    tight=True,
                    controls=[
                        ft.Text(field_name, size=18, weight=ft.FontWeight.BOLD),
                        delete_button,                   
                    ]
                ),
                field_value_ctrl
            ], 
        ),
    )

# Builds our field ctrl for the overview tab
@ft.component
def OverviewField(template: Template, section_name: str, field_name: str, field_value: str):
    
    show_delete_field, set_show_delete_field = ft.use_state(False)
    field_val, set_field_val = ft.use_state(field_value)

    delete_button = ft.IconButton(
        ft.Icons.DELETE_OUTLINE, ft.Colors.ERROR, 16, 
        bgcolor=ft.Colors.SURFACE,
        on_click=lambda: template.delete_field(section_name, field_name),
        tooltip=Tooltip(f"Delete Field: {field_name}"), 
        height=20, width=24, 
        style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=6), padding=2), visible=show_delete_field,
    )
    
    value_control = OverviewSectionFieldTextField(
        field_val, 
        expand=True,
        on_change=lambda e: set_field_val(e.control.value),
        on_blur=lambda e: template.update_field(section_name, field_name, field_val),
    )
    return ft.GestureDetector(
        ft.Row([
            ft.Text(f"{field_name}", size=14, selectable=True, weight=ft.FontWeight.W_500),
            value_control,
            delete_button,
        ], spacing=4, vertical_alignment=ft.CrossAxisAlignment.CENTER),
        on_enter=lambda: set_show_delete_field(True), on_exit=lambda: set_show_delete_field(False),
        data=field_name
    )

# Build us a column for each section within the overview view
@ft.component
def OverviewSection(template: Template, section_name: str, sections: dict) -> ft.Column:

    # Show the text field for adding a new field within this section.
    async def show_new_field_tf(e=None):
        set_adding_new_field(True)
        await asyncio.sleep(0.05)
        await new_field_tf_ref.current.focus()

    # Hide the text field for adding a new field within this section.
    def hide_new_field_tf(e=None):
        #new_field_tf.value = ""
        set_adding_new_field(False)

    adding_new_field, set_adding_new_field = ft.use_state(False)
    new_field_tf_ref = ft.use_ref(ft.Ref(ft.TextField()))
        
    # Button for adding a new field within this section.
    new_field_button = ft.IconButton(
        ft.Icons.ADD_CIRCLE_OUTLINE_OUTLINED, ft.Colors.PRIMARY, 22,
        height=32, width=40, 
        visible=not adding_new_field,
        style=ft.ButtonStyle(
            shape=ft.RoundedRectangleBorder(radius=8), bgcolor=ft.Colors.SURFACE, mouse_cursor=ft.MouseCursor.CLICK,
            padding=ft.Padding.symmetric(vertical=5, horizontal=9)
        ),
        on_click=show_new_field_tf,
    )

    # Text field for adding a new field within this section.
    new_field_tf = ft.TextField(
        autofocus=True, label="Field Name", capitalization=ft.TextCapitalization.SENTENCES,
        on_submit=lambda e: template.add_field(section_name, e.control.value), 
        on_blur=hide_new_field_tf, 
        dense=True, bgcolor=ft.Colors.SURFACE,
        margin=ft.Margin.only(left=10), content_padding=ft.Padding.symmetric(vertical=8, horizontal=10),
        ref=new_field_tf_ref,
        visible=adding_new_field
    )

    # The column to hold those section controls so we can reference it
    section_column = ft.Column([
        ft.Divider(),
        ft.Row([
            ft.Text(section_name, size=18, weight=ft.FontWeight.BOLD),
            new_field_button,
            new_field_tf,
        ]),
        *[
            OverviewField(template, section_name, field_name, field_value)
            for field_name, field_value in sections.items()
        ],
    ], spacing=8, tight=True)
    
    return section_column

# Builds a tab control for the given section index and name
@ft.component
def SectionTab(template: Template, index: int, section_name: str):

    # Rename the section
    def rename_section(e=None):
        
        def confirm_rename(e=None):
            template.rename_section(section_name, section_title_tf.value)
            
        section_title_tf = shad.Input(
            value=section_name,
            autofocus=True, 
            on_submit=confirm_rename,
        )

        ft.context.page.show_dialog(
            shad.Dialog(      
                title=f"Rename {section_name}", 
                content=section_title_tf,
                # Our two action buttons at the bottom of the dialog
                actions=[
                    shad.Button("Cancel", on_click=lambda: ft.context.page.pop_dialog(), color=ft.Colors.ERROR, variant=shad.ButtonVariant.OUTLINE, size=shad.ButtonSize.SM),
                    shad.Button("Rename", on_click=confirm_rename, color=ft.Colors.PRIMARY, variant=shad.ButtonVariant.OUTLINE, size=shad.ButtonSize.SM),
                ],
            )
        )

        
    # First one can't be deleted, since the tabs need 2 or more tabs (overview + section 1)
    if index == 0:   
        return ft.Text(section_name, data=index)

    # Otherwise build out a context menu tab with delete option
    return shad.ContextMenu(    # CM so we can right click on the tab
        content=ft.GestureDetector(     # GD to switch tabs since the CM blocks click events :(
            ft.Row([ft.Text(section_name)], alignment=ft.MainAxisAlignment.CENTER), # Row forces text to take up the full width of the tab
            on_tap=lambda e: change_tab(template, e), 
            data=index  # Hold index so we know which tab was right clicked or changed to
        ),
        items=[
            shad.MenuItem(
                "Rename", ft.Icon(ft.Icons.EDIT_OUTLINED, ft.Colors.PRIMARY, 20),
                on_click=rename_section,
            ),
            shad.MenuItem(
                "Move Left", ft.Icon(ft.Icons.ARROW_RIGHT_ALT_OUTLINED, ft.Colors.PRIMARY, 20, rotate=math.pi),
                on_click=lambda: template.move_section(index, -1), disabled=index <= 1
            ),
            shad.MenuItem(
                "Move Right", ft.Icon(ft.Icons.ARROW_RIGHT_ALT_OUTLINED, ft.Colors.PRIMARY, 20),
                on_click=lambda: template.move_section(index, 1), disabled=index >= len(template.sections)
            ),
            shad.Separator(ft.Margin.symmetric(vertical=4)),
            shad.MenuItem(  # Delete section option
                "Delete Section", ft.Icon(ft.Icons.DELETE_OUTLINE, ft.Colors.ERROR, 20),
                on_click=lambda: template.delete_section(section_name), disabled=len(template.sections) <= 1
            )
        ],
    )

# Change the tab manually
def change_tab(template: Template, e: ft.Event[ft.Control]):

    if isinstance(e.control, ft.GestureDetector):   # Handle our manual tab switching via gesture detector
        new_index = e.control.data
    else:
        new_index = e.control.selected_index    # Use built in tab switching
    template.selected_index = new_index   # Update data


@ft.component
def TemplateView(template: Template, story: Story):

    print("TemplateView")

    # Show the tf to the right of the tabs to name a new section and hide the button
    async def new_section_clicked(e=None):
        set_adding_new_section(True)
        await asyncio.sleep(0.05)
        await tab_header_ref.current.scroll_to(offset=-1, duration=ft.Duration(milliseconds=200))
        await new_section_tf_ref.current.focus()


    # Grab the settings context to load template data after creation. This just returns early/no logic if already loaded
    settings = ft.use_context(SettingsContext)
    template.load_template(settings)

    adding_new_section, set_adding_new_section = ft.use_state(False)

    tab_header_ref = ft.use_ref(ft.Ref(ft.Row()))
    new_section_tf_ref = ft.use_ref(ft.Ref(ft.TextField()))

    tab_button_controls = ft.use_memo(
        lambda: [
            ft.Text("Overview")
        ] + [
            SectionTab(template, index + 1, section_name) for index, section_name in enumerate(template.sections)
        ],
        dependencies=[template.sections.keys()]
    )    

    
    

    thumbnail = ft.Container()  # Just a container to hold the one larger image

    # The row that holds our images at the top of the overview tab
    image_gallery = ft.Row(
        spacing=IMAGES_SPACING, 
        run_spacing=IMAGES_SPACING,  
        min_width=0, min_height=0, 
        max_width=IMAGES_SIZE + IMAGES_SPACING,
        max_height=IMAGES_SIZE + IMAGES_SPACING,
        wrap=True,
        controls=[]
    )

    for idx, image in enumerate(template.images):
        if idx == 0:
            thumbnail.content = Image(idx, image, template.set_image, template.clear_image, is_thumbnail=True)
        else:
            image_gallery.controls.append(Image(idx, image, template.set_image, template.clear_image))

    # Column that holds our sections controls within the overview tab
    overview_sections = ft.Column(
        spacing=20, 
        tight=True,
        controls=[
            OverviewSection(template, section_name, sections)
            for section_name, sections in template.sections.items()
        ]
    )

    # The 'view' (column) of our Overview tab, which contains our images, description, and modified sections of each section
    overview_view = ft.Column([
        ft.Row(
            spacing=IMAGES_SPACING * 2,
            controls=[
                thumbnail,      # Holds the first image, which is displayed larger than the rest
                image_gallery,
                ft.Column([
                    ft.Text("Description", size=18, weight=ft.FontWeight.BOLD),
                    Description(
                        template, 
                        bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                        label=None,
                        margin=None
                    ),
                ], expand=True)
            ]
        ),
        overview_sections,
    ], scroll=ft.ScrollMode.HIDDEN, expand=True)

    # Button to add new sections
    new_section_button = ft.IconButton(
        ft.Icons.ADD_CIRCLE_OUTLINE_OUTLINED, ft.Colors.PRIMARY, 22, #size=20,
        bgcolor=ft.Colors.SURFACE,
        height=32, width=40, 
        on_click=new_section_clicked,
        visible=not adding_new_section,
        style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8), mouse_cursor=ft.MouseCursor.CLICK, padding=ft.Padding.symmetric(vertical=5, horizontal=9))
    )

    # Textfield for adding new sections
    new_section_tf = ft.TextField(
        autofocus=True, label="Section Name", capitalization=ft.TextCapitalization.SENTENCES, 
        on_submit=lambda e: template.add_section(e.control.value), dense=True, bgcolor=ft.Colors.SURFACE,
        content_padding=ft.Padding.symmetric(vertical=8, horizontal=10),
        visible=adding_new_section,
        on_blur=lambda: set_adding_new_section(False),
        ref=new_section_tf_ref
    )

    # Our buttons that are our 'tabs' controls at the top of the template
    tab_buttons = ft.CupertinoSlidingSegmentedButton(
        thumb_color=ft.Colors.SURFACE,
        selected_index=template.selected_index,
        on_change=lambda e: change_tab(template, e),
        controls=tab_button_controls     
    )

    

    # Simple header to hold our tab buttons + a button and textfield to add new sections
    tab_header = ft.Row([  
        ft.Row([
            tab_buttons,
            new_section_button, 
            new_section_tf
        ], margin=ft.Margin.only(bottom=10, top=10)),   # Padding for scrollbar bottom, and textfield label on top
    ], scroll=ft.ScrollMode.AUTO, ref=tab_header_ref)


    tab_views_controls = ft.use_memo(
        lambda: [overview_view] + [
            Section(template, section_name, section_data) for section_name, section_data in template.sections.items()
        ],
        dependencies=[template.sections.keys(), template.images]
    )

    # Our tab views
    tab_views = ft.TabBarView(
        expand=True, 
        controls=tab_views_controls
    )

    # The tabs control to manage our tab buttons and views
    tabs = ft.Tabs(
        length=max(0, len(template.sections) + 1),  # Add 1 for overview section
        selected_index=template.selected_index, 
        expand=True,
        on_change=lambda e: change_tab(template, e),
        content=ft.Column(
            expand=True,
            spacing=20,
            controls=[
                tab_header, 
                tab_views
            ]
        ), 
    )

    

    return WidgetView(
        template,
        tabs,
        padding = ft.Padding.only(left=16, right=16, top=6, bottom=16)
    )


# Styling for fields under the overview tab
#@ft.control
class OverviewSectionFieldTextField(ft.TextField):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.dense = True
        self.border = {
            ft.ControlState.FOCUSED: ft.OutlineInputBorder(side=ft.BorderSide(color=ft.Colors.TRANSPARENT), border_radius=4),
            ft.ControlState.DEFAULT: ft.OutlineInputBorder(side=ft.BorderSide(color=ft.Colors.TRANSPARENT), border_radius=4)
        }
        self.text_style = ft.TextStyle(size=14)
        self.multiline = kwargs.get('multiline', True)
        self.content_padding = ft.Padding.all(4)
        self.capitalization = ft.TextCapitalization.SENTENCES
        self.bgcolor = kwargs.get('bgcolor', ft.Colors.SURFACE_CONTAINER_HIGHEST)

