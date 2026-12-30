'''
Template widget for characters, worlds, and items.
'''

import base64
from copy import deepcopy
import flet as ft
import flet_shadcn_ui as shad
from models.views.story import Story
from models.widget import Widget, WidgetView, Description, Sidebar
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
class Section:
    name: str
    fields: dict = field(default_factory=dict)

    def rename(self, new_name: str):
        new_name = new_name.rstrip()
        if new_name:
            self.name = new_name

    def add_field(self, field_name: str, value: str=""):
        field_name = sanitize(field_name) or ""
        if not field_name:  # Handle empty
            return
        self.fields[field_name] = value
        self.notify()

    def delete_field(self, field_name: str):
        if field_name in self.fields:
            del self.fields[field_name]
            self.notify()

    def update_field(self, field_name: str, value: str):
        if field_name in self.fields:
            self.fields[field_name] = value
            self.notify()
            

@ft.observable
@dataclass
class Template(Widget):

    tag: str # Default to character template
    icon: str
    selected_index: int = 0 # Which section we have selected

    # Our sections data for this template, and a state checker to see if we created it already, in case user deletes everything, it wont re-create
    sections: list[Section] = field(default_factory=list)
    has_created_section_data: bool = False

    # Load our sections into live objects for their components to use
    def __post_init__(self):
        self.sections = [
            section if isinstance(section, Section) else Section(**section)
            for section in self.sections
        ]

    

    def add_section(self, section_name: str):
        section_name = section_name.rstrip()
        if not section_name:
            ft.context.page.show_dialog(shad.Toast("Section name cannot be empty.", variant=shad.ToastVariant.DESTRUCTIVE))
            return
        self.sections.append(Section(name=section_name))
        self.selected_index = len(self.sections)    # Offset for overview tab, so no (- 1)
       
    def delete_section(self, idx: int):
        if 0 <= idx < len(self.sections):
            self.sections.pop(idx)
            self.selected_index = min(self.selected_index, len(self.sections))

    def move_section(self, old_index: int, new_index: int):
        if 0 <= old_index < len(self.sections) and 0 <= new_index < len(self.sections):
            section = self.sections.pop(old_index)
            self.sections.insert(new_index, section)
            self.selected_index = new_index + 1

    # Resets our image in data and refreshes the images
    def clear_image(self, idx: int):
        self.images[idx] = ""
        self.notify()

    def set_image(self, idx: int, value: str):
        self.images[idx] = value
        self.notify()

# Returns a control for an image in the gallery
@ft.component
def Image(idx: int, src: str, set_image: callable, clear_image: callable):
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
            on_enter=lambda: set_highlighting(True), 
            on_exit=lambda: set_highlighting(False), 
            mouse_cursor=ft.MouseCursor.CLICK,
            
        ), 
        set_image_options(idx),
        open_on_tap=True,
        tooltip="Upload an Image for this widget",
    )

# Builds our section ctrl for sections not in the overview tab
@ft.component
def SectionView(section: Section) -> ft.Column:

    #print("SectionView")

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
        visible=show_new_field, on_submit=lambda e: section.add_field(e.control.value), on_blur=lambda: set_show_new_field(False),
        dense=True, bgcolor=ft.Colors.SURFACE, 
        ref=new_field_tf_ref,
    )

    section_row = ft.Row(
        wrap=True, 
        spacing=20, 
        run_spacing=20, 
        expand=True,
        vertical_alignment=ft.CrossAxisAlignment.START,
        controls=[
            FieldView(section, field_name, field_value)
            for field_name, field_value in section.fields.items()
        ] if section.fields else [
            ft.Text("Click New Field to add fields to this section", italic=True, color=ft.Colors.ON_SURFACE_VARIANT)
        ],
    )

    return ft.Column(
        expand=True, 
        scroll=ft.ScrollMode.HIDDEN, 
        spacing=20,
        controls=[section_row, new_field_button, new_field_tf]
    ) 

# Builds a normal field control for a section view not inside the overview tab
@ft.component
def FieldView(section: Section, field_name: str, field_value: str) -> ft.GestureDetector:

    # State
    show_delete_field, set_show_delete_field = ft.use_state(False)

    # Textfield for the field value
    field_value_ctrl = SectionFieldTextField(
        value=field_value,
        on_change=lambda e: section.update_field(field_name, e.control.value),
        key=f"{section.name}_{field_name}"
    )

    # Delete button for removing the field
    delete_button = ft.IconButton(
        ft.Icons.DELETE_OUTLINE, ft.Colors.ERROR, 18,
        bgcolor=ft.Colors.SURFACE, height=26, width=30,
        on_click=lambda: section.delete_field(field_name),
        tooltip=Tooltip("Delete Field"), visible=show_delete_field,
        style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8), padding=ft.Padding.symmetric(vertical=4, horizontal=6), mouse_cursor=ft.MouseCursor.CLICK), 
    )

    
    # Gesture detector to show/hide delete button on hover
    return ft.GestureDetector(
        on_enter=lambda: set_show_delete_field(True), 
        on_exit=lambda: set_show_delete_field(False),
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
def OverviewField(section: Section, field_name: str, field_value: str):
    
    show_delete_field, set_show_delete_field = ft.use_state(False)

    delete_button = ft.IconButton(
        ft.Icons.DELETE_OUTLINE, ft.Colors.ERROR, 16, 
        bgcolor=ft.Colors.SURFACE,
        on_click=lambda: section.delete_field(field_name),
        tooltip=Tooltip(f"Delete Field: {field_name}"), 
        height=20, width=24, 
        style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=6), padding=2), visible=show_delete_field,
    )
    
    value_control = OverviewSectionFieldTextField(
        field_value, 
        expand=True,
        on_change=lambda e: section.update_field(field_name, e.control.value),
    )
    return ft.GestureDetector(
        ft.Row([
            ft.Text(f"{field_name}", size=14, selectable=True, weight=ft.FontWeight.W_500),
            value_control,
            delete_button,
        ], spacing=4, vertical_alignment=ft.CrossAxisAlignment.CENTER),
        on_enter=lambda: set_show_delete_field(True), 
        on_exit=lambda: set_show_delete_field(False),
    )

# Title component for each section within the overview view
@ft.component
def OverviewSectionTitle(section: Section):
    return ft.Text(section.name, size=18, weight=ft.FontWeight.BOLD)

@ft.component
def OverviewSectionView(section: Section) -> ft.Column:

    # Show the text field for adding a new field within this section.
    async def show_new_field_tf(e=None):
        set_adding_new_field(True)
        await asyncio.sleep(0.05)
        await new_field_tf_ref.current.focus()

    # Hide the text field for adding a new field within this section.
    def hide_new_field_tf(e=None):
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
        on_submit=lambda e: section.add_field(e.control.value), 
        on_blur=hide_new_field_tf, 
        dense=True, bgcolor=ft.Colors.SURFACE,
        margin=ft.Margin.only(left=10), content_padding=ft.Padding.symmetric(vertical=8, horizontal=10),
        ref=new_field_tf_ref,
        visible=adding_new_field
    )

    # The column to hold those section controls so we can reference it
    return ft.Column(
        spacing=8, 
        tight=True, 
        controls=[
            ft.Divider(),
            ft.Row([
                OverviewSectionTitle(section),
                new_field_button,
                new_field_tf,
            ]),
            *[
                OverviewField(section, field_name, field_value)
                for field_name, field_value in section.fields.items()
            ],
        ]
    )

# Build us a column for each section within the overview view
@ft.component
def OverviewView(template: Template) -> ft.Column:

    #print("OverviewView")

    # Builds a ctrl for each section within the overview view.
    def build_section_views():
        print("Built Overview Sections")
        return [
            OverviewSectionView(section)
            for section in template.sections
        ]

    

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
            thumbnail.content = Image(idx, image, template.set_image, template.clear_image)
        else:
            image_gallery.controls.append(Image(idx, image, template.set_image, template.clear_image))

    # Memo the views for the section, since the overview gets rebuilt on every tab change
    section_views = ft.use_memo(
        lambda: build_section_views(),
        dependencies=[template.sections]
    )

    # Column that holds our sections controls within the overview tab
    overview_sections = ft.Column(
        spacing=20, 
        tight=True,
        controls=section_views
    )

    # Column format
    return ft.Column(
        scroll=ft.ScrollMode.HIDDEN, 
        expand=True,
        controls=[
            ft.Row(
                spacing=IMAGES_SPACING * 2,
                controls=[
                    thumbnail,      # Holds the first image, which is displayed larger than the rest
                    image_gallery,
                    ft.Column(
                        expand=True,
                        controls=[
                            ft.Text("Description", size=18, weight=ft.FontWeight.BOLD),
                            Description(
                                template, 
                                bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                                label=None,
                                margin=None
                            ),
                        ]
                    )
                ]
            ),
            overview_sections,
        ]
    )
    

# Builds a tab control for the given section index and name
@ft.component
def SectionTab(
    index: int, 
    section: Section, 
    sections_length: int,
    change_tab: callable, 
    move_section: callable, 
    delete_section: callable
):

    # Rename the section
    def handle_rename_section(e=None):
        
        def confirm_rename(e=None):
            section.rename(section_title_tf.value)
            ft.context.page.pop_dialog()
            
        section_title_tf = shad.Input(
            value=section.name,
            autofocus=True, 
            on_submit=confirm_rename,
        )

        ft.context.page.show_dialog(
            shad.Dialog(      
                title=f"Rename {section.name}", 
                content=section_title_tf,
                # Our two action buttons at the bottom of the dialog
                actions=[
                    shad.Button("Cancel", on_click=lambda: ft.context.page.pop_dialog(), color=ft.Colors.ERROR, variant=shad.ButtonVariant.OUTLINE, size=shad.ButtonSize.SM),
                    shad.Button("Rename", on_click=confirm_rename, color=ft.Colors.PRIMARY, variant=shad.ButtonVariant.OUTLINE, size=shad.ButtonSize.SM),
                ],
            )
        )

    def move_section_left(e=None):
        move_section(index - 1, index - 2)

    def move_section_right(e=None):
        move_section(index - 1, index)
  
    # First one can't be deleted, since the tabs need 2 or more tabs (overview + section 1)
    if index == 0:   
        return ft.Text(section.name, data=index)

    # Otherwise build out a context menu tab with delete option
    return shad.ContextMenu(    # CM so we can right click on the tab
        content=ft.GestureDetector(     # GD to switch tabs since the CM blocks click events :(
            ft.Row([ft.Text(section.name)], alignment=ft.MainAxisAlignment.CENTER), # Row forces text to take up the full width of the tab
            on_tap=change_tab, 
            data=index  # Hold index so we know which tab was right clicked or changed to
        ),
        items=[
            shad.MenuItem(
                "Rename", ft.Icon(ft.Icons.EDIT_OUTLINED, ft.Colors.PRIMARY, 20),
                on_click=handle_rename_section,
            ),
            shad.MenuItem(
                "Move Left", ft.Icon(ft.Icons.ARROW_RIGHT_ALT_OUTLINED, ft.Colors.PRIMARY, 20, rotate=math.pi),
                on_click=move_section_left, 
                disabled=index <= 1
            ),
            shad.MenuItem(
                "Move Right", ft.Icon(ft.Icons.ARROW_RIGHT_ALT_OUTLINED, ft.Colors.PRIMARY, 20),
                on_click=move_section_right, 
                disabled=index >= sections_length
            ),
            shad.Separator(ft.Margin.symmetric(vertical=4)),
            shad.MenuItem(  # Delete section option
                "Delete Section", ft.Icon(ft.Icons.DELETE_OUTLINE, ft.Colors.ERROR, 20),
                on_click=lambda: delete_section(index - 1), 
                disabled=sections_length <= 1
            )
        ],
    )

@ft.component
def TemplateView(template: Template, story: Story):

    # Function that resets the tab button controls
    def build_tab_ctrls() -> list[ft.Control]:

        print("Rebuilt tab ctrls")

        return [ft.Text("Overview")] + [
            SectionTab(
                index + 1, 
                section, 
                len(template.sections),
                change_tab=change_tab,
                move_section=template.move_section,
                delete_section=template.delete_section,
            ) 
            for index, section in enumerate(template.sections)
        ]
        

    def build_section_views():

        print("Rebuilt Section Views")


        # Create the new views
        return [OverviewView(template)] + [
            SectionView(section) for section in template.sections
        ]


    # Show the tf to the right of the tabs to name a new section and hide the button
    async def new_section_clicked(e=None):
        set_adding_new_section(True)
        await asyncio.sleep(0.05)
        await tab_header_ref.current.scroll_to(offset=-1, duration=ft.Duration(milliseconds=200))
        await new_section_tf_ref.current.focus()

    # Change the tab manually
    def change_tab(e: ft.Event[ft.Control]):

        if isinstance(e.control, ft.GestureDetector):   # Handle our manual tab switching via gesture detector
            new_index = e.control.data
        else:
            new_index = e.control.selected_index    # Use built in tab switching
        template.selected_index = new_index   # Update data

    adding_new_section, set_adding_new_section = ft.use_state(False)

    tab_header_ref = ft.use_ref(ft.Ref(ft.Row()))
    new_section_tf_ref = ft.use_ref(ft.Ref(ft.TextField()))

    # Tab ctrls
    tab_ctrls = ft.use_memo(
        build_tab_ctrls,
        dependencies=[template.sections]
    )   

    # Button to add new sections
    new_section_button = ft.IconButton(
        ft.Icons.ADD_CIRCLE_OUTLINE_OUTLINED, ft.Colors.PRIMARY, 22, #size=20,
        bgcolor=ft.Colors.SURFACE,
        height=32, width=40, 
        on_click=new_section_clicked,
        visible=not adding_new_section,
        style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8), mouse_cursor=ft.MouseCursor.CLICK, padding=ft.Padding.symmetric(vertical=5, horizontal=9))
    )

    def handle_add_section(e: ft.Event[ft.TextField]):
        template.add_section(e.control.value)

    # Textfield for adding new sections
    new_section_tf = ft.TextField(
        autofocus=True, label="Section Name", 
        capitalization=ft.TextCapitalization.SENTENCES, 
        on_submit=handle_add_section, 
        dense=True, bgcolor=ft.Colors.SURFACE,
        content_padding=ft.Padding.symmetric(vertical=8, horizontal=10),
        visible=adding_new_section,
        on_blur=lambda: set_adding_new_section(False),
        ref=new_section_tf_ref
    )

    # Our buttons that are our 'tabs' controls at the top of the template
    tab_buttons = ft.CupertinoSlidingSegmentedButton(
        thumb_color=ft.Colors.SURFACE,
        selected_index=template.selected_index,
        on_change=change_tab,
        controls=tab_ctrls  
    )

    # Simple header to hold our tab buttons + a button and textfield to add new sections
    tab_header = ft.Row([  
        ft.Row([
            tab_buttons,
            new_section_button, 
            new_section_tf
        ], margin=ft.Margin.only(bottom=10, top=10)),   # Padding for scrollbar bottom, and textfield label on top
    ], scroll=ft.ScrollMode.AUTO, ref=tab_header_ref)


    tab_views_ctrls = ft.use_memo(
        build_section_views,
        dependencies=[template.sections]
    )

    # Our tab views
    tab_views = ft.TabBarView(
        expand=True, 
        controls=tab_views_ctrls
    )

    # The tabs control to manage our tab buttons and views
    tabs = ft.Tabs(
        length=max(0, len(template.sections) + 1),  # Add 1 for overview section
        selected_index=template.selected_index, 
        expand=True,
        on_change=change_tab,
        margin=ft.Margin.only(left=16, top=6, bottom=16),
        content=ft.Column(
            expand=True,
            spacing=20,
            controls=[
                tab_header, 
                tab_views
            ]
        ), 
    )

    #TODO: Overview and the current section get rebuilt only when there is a section change, everything else is the same
    # Tabs get rebuilt only on a tab action (rename, move, delete, select new tab, add)

    # Sidebars width
    sidebar_width, set_sidebar_width = ft.use_state(0)

    return WidgetView(
        ft.Row([
            tabs,
            Sidebar(template, story, width=sidebar_width)
        ], expand=True, spacing=0),
        padding=0,
        on_size_change=lambda e: set_sidebar_width(e.width / int(4 if not story.app.is_mobile else 3)),
        size_change_interval=50,
    )


# Styling for fields under the overview tab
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

