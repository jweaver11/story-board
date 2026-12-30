import flet as ft
from models.views.story import Story
from styles.colors import colors, theme_colors
import asyncio
import base64
import flet_shadcn_ui as shad
from flet_color_pickers import ColorPicker
from styles.card import Card
import webbrowser
from models.data.character_template import default_character_template_data
from models.data.item_template import default_item_template_data
from models.data.world_template import default_world_template_data
from models.data.weapon_template import default_weapon_template_data
from models.data.armor_template import default_armor_template_data
from models.data.macguffin_template import default_macguffin_template_data
from dataclasses import dataclass, field, fields
from contexts.constants import APP_DATA_PATH, SETTINGS_FILE_PATH
import os
import json
import math
from models.data.templates import TEMPLATE_DEFAULTS
from styles.icons import widget_icons, all_icons, add_all_icons
from styles.text_fields import SectionFieldTextField
from utils.sanitize import sanitize

@ft.observable
@dataclass 
class Settings:

    # Page settings
    page_route: str = "/welcome"    # Start at the welcome route
    window_maximized: bool = True
    page_width: int = 0
    page_height: int = 0
    page_left: int = 0
    page_top: int = 0
    theme_mode: str = "dark"
    theme_color: str = "#A0CAFD"
    
    # UI settings for story and tree view rail
    tree_view_rail_width: int = 250
    default_folder_color: str = "primary"
    show_canvas_rail: bool = True
    rail_sort_method: str = "alphabetical"
    dlg_category: int = 0   # Which category the settings dlg has open

    

    # Our widgets dict used for creating new widgets and templates. Stores their data for preferences.
    # Order matters since this is the order they show up when creating new widgets and templates.
    widgets: dict = field(default_factory=lambda: {

        # Main widgets
        'google_doc': {'color': "primary", 'icon': 'google_doc'},
        'manuscript': {'color': "primary", 'icon': 'manuscript', 'export_file_type': ".docx"},
        'note': {'color': "primary", 'icon': 'note', 'card_size': "medium"},
        'kanban': {'color': "primary", 'icon': 'kanban'},
        'plotline': {'color': "primary", 'icon': 'plotline'},
        'plot_chart': {'color': "primary", 'icon': 'plot_chart', 'view_mode': "curved"},
        'relationship_map': {'color': "primary", 'icon': 'relationship_map', 'view_mode': "curved"},
        'map': {'color': "primary", 'icon': 'map', 'background_color': None, 'background_image': "map_bg_fantasy_dark.png"},
        'web_view': {'color': "primary", 'icon': 'web_view'},
        'radar_chart': {'color': "primary", 'icon': 'radar_chart', 'round': True, 'tick_count': 2, 'show_tick_labels': False, 'rotate_node_titles': True},
        'bar_chart': {'color': "primary",'icon': 'bar_chart', 'show_labels': True, 'rod_shape': "rounded", 'rod_width': 30, 'rod_spacing': 4, 'stack_rods': False, 'show_horizontal_grid_lines': True, 'show_vertical_grid_lines': False},
         
        # Template widgets
        'character': {'color': "primary", 'icon': 'character', 'sections': default_character_template_data()},
        'world': {'color': "primary", 'icon': 'world', 'sections': default_world_template_data()},
        'item': {'color': "primary", 'icon': 'item', 'sections': default_item_template_data()},
        'weapon': {'color': "primary", 'icon': 'weapon', 'sections': default_weapon_template_data()},
        'armor': {'color': "primary", 'icon': 'armor', 'sections': default_armor_template_data()},
        'macguffin': {'color': "primary", 'icon': 'macguffin', 'sections': default_macguffin_template_data()}

        # WIP widgets
        #'canvas_board': {'color': "primary"},
        #'canvas': {'color': "primary", 'export_file_type': ".png"},
        #'comic_preview': {'color': "primary", 'preview_direction': "vertical", 'preview_scale': 2},      
    })

    def set_widget_default(self, tag: str, **values):
        self.widgets.setdefault(tag, {}).get('sections', {}).update(values)
        self.notify()

    def set_template(self, tag: str, template: list):
        self.widgets[tag]['sections'] = template
        self.notify()

    def __post_init__(self):
        pass
        #print("page route set to: ", self.page_route)

    # Called whenever there are changes in our data
    async def save(self):
        ''' Saves our current data to the json file '''

        try:
            os.makedirs(APP_DATA_PATH, exist_ok=True)

            settings_data = {
                field.name: getattr(self, field.name)
                for field in fields(self)
            }

            # Save the data to the file (creates file if doesnt exist)
            with open(SETTINGS_FILE_PATH, "w", encoding='utf-8') as f:   
                json.dump(settings_data, f, indent=4)   # asdict() strips observable bookkeeping, unlike self.__dict__
        
        except Exception as e:
            print(f"Error saving settings to {SETTINGS_FILE_PATH}: {e}")

    # Create the template in data, and add it as a registered widget in widget defaults
    def create_template(self, template_name: str, template_data: dict):
        template_name = sanitize(template_name).lower()
        if template_name in self.widgets:
            raise ValueError("Template name already exists.")
        self.widgets[template_name] = template_data
        self.notify()

    def set_default_widget_icon(self, widget_tag: str, icon: str, story: Story):
        self.widgets.setdefault(widget_tag, {})['icon'] = icon
        for w in story.widgets.values():
            if w.tag == widget_tag:
                w.icon = icon
        self.notify()


@ft.component
def SettingsTitle(dlg_category: str, set_show: callable):

    # Title and description other sections manipulate values of 
    settings_title = ft.Text("Appearance Settings", theme_style=ft.TextThemeStyle.HEADLINE_LARGE, expand=True, weight=ft.FontWeight.W_600)
    settings_description = ft.Text("Settings to change the interface visibility and comfort", theme_style=ft.TextThemeStyle.BODY_MEDIUM, weight=ft.FontWeight.W_500, color=ft.Colors.ON_SURFACE_VARIANT)

    if dlg_category == 0:
        settings_title.value = "Appearance"
        settings_description.value = "Settings to change the interface visibility and comfort"
    elif dlg_category == 1:
        settings_title.value = "Widget"
        settings_description.value = "Default Settings for new widgets across all your stories"
    elif dlg_category == 2:
        settings_title.value = "Template"
        settings_description.value = "Edit your your templates here for new widgets"
    elif dlg_category == 3:
        settings_title.value = "Resource"
        settings_description.value = "Resources about StoryBoard and access to the tutorial"
    elif dlg_category == 4:
        settings_title.value = "Cloud"
        settings_description.value = "Manage your cloud connection to Google Drive"
    elif dlg_category == 5:
        settings_title.value = "Upcoming Features"
        settings_description.value = "See what features are coming to StoryBoard in the near future"
    elif dlg_category == 6:
        settings_title.value = "Change Log"
        settings_description.value = "View the update history of StoryBoard"
    else:
        settings_title.value = "Appearance"
        settings_description.value = "Settings to change the interface visibility and comfort"

    return ft.Container(
        padding=20,
        content=ft.Column([
            ft.Row([
                settings_title,
                ft.IconButton(
                    ft.Icons.CLOSE_OUTLINED, on_click=lambda: set_show(False), 
                    icon_size=36, icon_color=ft.Colors.ON_SURFACE_VARIANT,
                    mouse_cursor="click", tooltip="Close Settings"
                )
            ]),
            settings_description,
            #ft.Divider(thickness=2, height=22),
        ], tight=True, spacing=0)
    )

@ft.component
def SettingsBody(app, settings: Settings, set_show: callable, story: Story=None):


    sections = ("Appearance", "Widgets", "Templates", "Resources", "Cloud", "Upcoming Features", "Change Log")
    section_icons = (
        ft.Icons.COLOR_LENS_OUTLINED,
        ft.Icons.NOW_WIDGETS_OUTLINED,
        ft.Icons.FILE_PRESENT_OUTLINED,
        ft.Icons.INFO_OUTLINED,
        ft.Icons.CLOUD_OUTLINED,
        ft.Icons.UPCOMING_OUTLINED,
        ft.Icons.HISTORY_OUTLINED
    )
    selected_section_icons = (
        ft.Icons.COLOR_LENS_ROUNDED,
        ft.Icons.NOW_WIDGETS_ROUNDED,
        ft.Icons.FILE_PRESENT_ROUNDED,
        ft.Icons.INFO_ROUNDED,
        ft.Icons.CLOUD_ROUNDED,
        ft.Icons.UPCOMING_ROUNDED,
        ft.Icons.HISTORY_ROUNDED
    )
    
    nav_rail = ft.Container(
        bgcolor=ft.Colors.SURFACE_CONTAINER,
        border_radius=ft.BorderRadius.only(top_left=10, bottom_left=10),
        padding=20,
        content=ft.Column([
            ft.Text("Settings", no_wrap=True, size=24, theme_style=ft.TextThemeStyle.LABEL_LARGE, margin=ft.Margin.only(bottom=20)),
        ] + [
            ft.Container(
                ft.Row([
                    ft.Icon(
                        section_icons[idx] if settings.dlg_category != idx else selected_section_icons[idx],
                        color=ft.Colors.PRIMARY if settings.dlg_category == idx else ft.Colors.ON_SURFACE,
                    ),
                    ft.Text(section, no_wrap=True, size=20, theme_style=ft.TextThemeStyle.LABEL_LARGE, expand=True),
                ], spacing=20, expand=True),
                border_radius=6,
                ink=True,
                data=idx,
                width=240,
                on_click=lambda e: settings.__setattr__("dlg_category", e.control.data),
                padding=ft.Padding.only(left=10, top=6, bottom=6),
                bgcolor=ft.Colors.with_opacity(0.1, ft.Colors.ON_SURFACE) if settings.dlg_category == idx else None
            ) for idx, section in enumerate(sections)
        ], spacing=0),
    )

    return ft.Row(
        spacing=0,
        expand=True,
        width=ft.context.page.width * 0.8,
        controls=[
        
            nav_rail,
            ft.VerticalDivider(width=2, thickness=2),
            ft.Column([
                SettingsTitle(settings.dlg_category, set_show),
                ft.Divider(thickness=2, height=2),
                # Body that switches view based on the selected settings category
                ft.Container(
                    expand=True,
                    content=SETTINGS_VIEWS[settings.dlg_category](app, settings, story)        # Default to appearance settings when settings are first opened
                )
            ], expand=True, spacing=0)

            
        ],
    )
# The dialog for settings
def settings_dlg(app, settings: Settings, set_show: callable, story: Story=None) -> ft.AlertDialog:
    ''' Returns our settings dialog '''

    return ft.AlertDialog(
        disabled=app.cloud_syncing,
        
        title=ft.Text(" ", size=1, height=0),   # Invisible title, but required to be present so dialog is not blank while component renders
        content=SettingsBody(app, settings, set_show, story),
        
        #bgcolor=ft.Colors.SURFACE_CONTAINER,
        content_padding=0,
        title_padding=0,
        actions_padding=0,
        on_dismiss=lambda: set_show(False),
        expand=True,
        shape=ft.RoundedRectangleBorder(radius=10),
    )

# Called when appearance settings folder is selected
@ft.component
def AppearanceView(app, settings: Settings, story: Story=None) -> ft.Control:
    ''' Contains toggle for theme mode, and color scheme dropdown '''
    
    # Called when a dropdown option is selected. Saves our choice, and applies it to the page
    async def set_theme_color(e: ft.Event[ft.Dropdown]):
        ''' Saves our color scheme choice and applies it to the page '''

        # Save our color scheme choice to our objects data
        new_color_key = e.control.value.lower()
        new_color = theme_colors.get(new_color_key, "#A0CAFD")  # Default to blue if not found

        # Set settings and page themes
        settings.theme_color = new_color
        page.theme = ft.Theme(color_scheme_seed=settings.theme_color)  
        page.dark_theme = ft.Theme(color_scheme_seed=settings.theme_color) 

    # Called when theme switch is changed. Switches from dark to light theme, or reverse
    def toggle_theme(e: ft.Event[ft.Container]):
        ''' Changes our settings theme data from dark to light or reverse '''

        new_theme_mode = e.control.data   # Grabs the theme mode this button represents

        if new_theme_mode == page.theme_mode:
            return   # No need to change anything if we're already on this theme

        settings.theme_mode = new_theme_mode
        page.theme_mode = new_theme_mode

    page = ft.context.page

    # Button that changes the theme from dark or light when clicked
    light_theme_button = ft.Container(
        content=ft.Icon(ft.Icons.LIGHT_MODE, color=ft.Colors.YELLOW_700), height=100, width=100, border_radius=10, data="light",
        border=ft.Border.all(2, ft.Colors.ON_SURFACE_VARIANT) if page.theme_mode == "dark" else ft.Border.all(2, ft.Colors.PRIMARY), 
        bgcolor=ft.Colors.WHITE, on_click=toggle_theme, tooltip="Set light mode", ink=True
    )
    dark_theme_button = ft.Container(
        content=ft.Icon(ft.Icons.DARK_MODE, color=ft.Colors.WHITE), height=100, width=100, border_radius=10, data="dark",
        border=ft.Border.all(2, ft.Colors.ON_SURFACE_VARIANT) if page.theme_mode == "light" else ft.Border.all(2, ft.Colors.PRIMARY), 
        bgcolor=ft.Colors.BLACK, on_click=toggle_theme, tooltip="Set dark mode", ink=True
    )
    # Dropdown so app can change their color scheme
    theme_color_dropdown = shad.Select(
        options=[
            shad.SelectOption(
                value=color, text=name.capitalize()
            ) for name, color in theme_colors.items()
        ],
        on_change=set_theme_color,
        value=settings.theme_color,
    )

    folder_color_dropdown = shad.Select(
        options=[
            shad.SelectOption(
                value=color, text=color.capitalize()
            ) for color in colors
        ],
        on_change=lambda e: settings.__setattr__("default_folder_color", e.control.value),
        value=settings.default_folder_color,
    )
    
    
    # Sets our widgets content. May need a 'reload_widget' method later, but for now this works
    return ft.Container(
        expand=True,
        padding=ft.Padding.only(left=20, right=20, top=20),
        content=ft.Column([

            ft.Text("Theme Mode", theme_style=ft.TextThemeStyle.HEADLINE_SMALL),     # Theme headline

            ft.Row([light_theme_button, dark_theme_button], spacing=20),
            
            ft.Row([
                Card("Theme Color", "Select the primary theme color", theme_color_dropdown, expand=True),      # Change theme primary color dropdown   
                Card("Default Folder Color", "Select the default color for new folders", folder_color_dropdown, expand=True),      # Change theme primary color dropdown   
            ], vertical_alignment=ft.CrossAxisAlignment.START),  

            Card(
                "Show Drawing Controls",
                description="Show or hide the drawing controls on the left side of the page. Turn off if you never plan on drawing",
                content=shad.Switch(
                    #label="Show Drawing Controls", #margin=ft.Margin.only(top=10),
                    #value=data.show_canvas_rail, 
                    #on_change=lambda e: update_data(**{'story': {'show_canvas_rail': e.control.value}}),
                    sublabel="Show or hide the drawing controls on the left side of the page. Turn off if you never plan on drawing",
                ),
                visible=False
            )

        ], expand=True, spacing=20, scroll=ft.ScrollMode.AUTO)
    )


@ft.component
def WidgetView(app, settings: Settings, story: Story=None) -> ft.Container:
    ''' Loads our widget settings view '''   
    page = ft.context.page
    division_error, set_division_error = ft.use_state(None)
    map_selection, set_map_selection = ft.use_state(None)

    # Sets the color in data for each widget upon a change
    def set_default_widget_color(e: ft.Event[shad.Select]):
        new_color = e.control.value.lower()
        widget_tag = e.control.data
        settings.set_widget_default(widget_tag, color=new_color)
        

    def update_plotline_division_count(e: ft.Event[shad.Input]):
        if not e.control.value or not e.control.value.isdigit() or int(e.control.value) < 0 or int(e.control.value) > 30:
            set_division_error("Please enter a valid number between 0 and 30")
            return
        
        set_division_error(None)
        new_count = int(e.control.value)
        settings.set_widget_default('plotline', starting_division_count=new_count)

    async def update_map_bg_image(e: ft.Event[ft.Dropdown]):
        def change_color(e: ft.Event[ft.Event]):
            nonlocal color
            color = e.data
        def save_and_close(e: ft.Event[ft.Control]):
            nonlocal color
            settings.set_widget_default('map', background_image=None, background_color=color, background_image_type="color")
            set_map_selection(None)
            page.pop_dialog()
            
        new_image = e.control.value
        new_image_type = None

        if new_image == "color":
            color = settings.widgets.get('map', {}).get('background_color') or ft.Colors.PRIMARY
            color_picker = ColorPicker(
                color,
                on_color_change=change_color, width=512, color_picker_width=152    # Fixed width of shad dialog
            )
            dlg = shad.Dialog(
                content=color_picker,
                title="Set Background to a Color",
                description="This will overwrite its current background image",
                actions=[
                    shad.Button("Cancel", on_click=lambda: (set_map_selection(None), page.pop_dialog()), color=ft.Colors.ERROR, size=shad.ButtonSize.SM, variant=shad.ButtonVariant.OUTLINE),
                    shad.Button("Set Color", on_click=save_and_close, color=ft.Colors.PRIMARY, size=shad.ButtonSize.SM, variant=shad.ButtonVariant.OUTLINE),
                ], 
                on_dismiss=lambda: set_map_selection(None),
            )
            set_map_selection("color")
            page.show_dialog(dlg)
            return
        if new_image == "custom_image":   # Wait for user to pick and image if uploading
            set_map_selection("custom_image")
            new_image = await get_uploaded_map_bg_image()
            new_image_type = "custom_image"
            if not new_image:
                set_map_selection(None)
                return
        if not new_image:   # If user canceled the upload, just return
            set_map_selection(None)
            return
        settings.set_widget_default('map', background_image=new_image, background_color=None,
                                    background_image_type=new_image_type or new_image)
        set_map_selection(None)
        

    # Uploads an image and sets it as the background image for our map
    async def get_uploaded_map_bg_image():
        files = await ft.FilePicker().pick_files(allow_multiple=False, allowed_extensions=["jpg", "jpeg", "png", "webp"])
        if files:
            file_path = files[0].path
            try:
                with open(file_path, "rb") as image_file:
                    encoded_string = base64.b64encode(image_file.read()).decode('utf-8')
                    return encoded_string
            except OSError as ex:
                page.show_dialog(shad.Toast(f"Could not read the image: {ex}", variant=shad.ToastVariant.DESTRUCTIVE))

    def set_widget_view_mode(e: ft.Event[shad.Select]):
        new_value = e.control.value
        widget_tag = e.control.data or "plot_chart"
        settings.set_widget_default(widget_tag, view_mode=new_value)

    def update_note_card_size(e: ft.Event[shad.Select]):
        new_size = e.control.value.lower()
        settings.set_widget_default('note', card_size=new_size)

    class DefaultWidgetColorSelector(Card):
        def __init__(self, tag: str):
            super().__init__(content=shad.Select(
                label=tag.replace("_", " ").title(), 
                data=tag,
                options=[
                    shad.SelectOption(value=color, text=color.capitalize()) for color in colors
                ],
                on_change=set_default_widget_color,
                value=settings.widgets.get(tag, {}).get('color', "primary"),
            ))


    # Sets our widgets content. May need a 'reload_widget' method later, but for now this works
    return ft.Container(
        expand=True,
        padding=ft.Padding.only(left=20, right=20, top=20),
        content=ft.Column(
            expand=True,
            scroll=ft.ScrollMode.AUTO, 
            controls=[
                ft.Text("Default Colors", theme_style=ft.TextThemeStyle.TITLE_LARGE, margin=ft.Margin.only(bottom=10)),
                ft.Row(
                    wrap=True, spacing=20, run_spacing=20,
                    controls=[
                        DefaultWidgetColorSelector(widget_tag)
                        for widget_tag in settings.widgets.keys()
                    ]
                ),
                ft.Divider(),
                ft.Text("Default Icons", theme_style=ft.TextThemeStyle.TITLE_LARGE, margin=ft.Margin.only(bottom=10)),
                ft.Row(
                    wrap=True, spacing=20, run_spacing=20,
                    controls=[
                        DefaultWidgetIconSelect(widget_tag, settings, story)
                        for widget_tag in settings.widgets.keys()
                    ]
                ),

                ft.Divider(),
                ft.Text("Widget Defaults", theme_style=ft.TextThemeStyle.TITLE_LARGE, margin=ft.Margin.only(bottom=10)),

                Card(
                    "Note",
                    #"Default settings for new notes.",
                    content=shad.Select(
                        label="Default Note Card Size",
                        value=settings.widgets.get("note", {}).get('card_size', "medium"),
                        on_change=update_note_card_size,
                        options=[
                            shad.SelectOption(value="small", text="Small"),
                            shad.SelectOption(value="medium", text="Medium"),
                            shad.SelectOption(value="large", text="Large"),
                        ],
                        margin=ft.Margin.only(top=10),
                    ),
                ),  

                Card(
                    "Map",
                    #"Default settings for new maps.",
                    content=ft.Column([
                        # Set defualt background image for new maps
                        shad.Select(
                            label="Default Background Image",
                            value=map_selection or (
                               settings.widgets.get("map", {}).get('background_image', "map_bg_fantasy_dark.png")
                            ),
                            on_change=update_map_bg_image,
                            options=[
                                shad.SelectOption(value="map_bg_fantasy_dark.png", text="Dark Fantasy"),
                                shad.SelectOption(value="map_bg_fantasy_light.png", text="Light Fantasy"),
                                shad.SelectOption(value="map_bg_scifi.png", text="Sci-Fi"),
                                shad.SelectOption(value="map_bg_space.jpg", text="Space"),
                                shad.SelectOption(value="custom_image", text="Upload Image"),
                                shad.SelectOption(value="color", text="Color"),
                            ],
                        ),
                        # Map draw mode
                        shad.Switch(
                            value=settings.widgets.get('map', {}).get('locked', False),
                            label="Locked", sublabel="If new maps start locked in order to prevent drawing.",
                            on_change=lambda e: settings.set_widget_default('map', locked=e.control.value),
                            visible=False,
                        ),
                    ], margin=ft.Margin.only(top=10), spacing=20),
                    
                ),
            
                Card(
                    "Plot Chart",
                    #"Default settings for new plot charts.",
                    content=shad.Select(
                        label="View Mode",
                        value=settings.widgets.get("plot_chart", {}).get('view_mode', "curved"),
                        on_change=set_widget_view_mode,
                        data="plot_chart",
                        options=[
                            shad.SelectOption(value="curved", text="Curved"),
                            shad.SelectOption(value="zigzag", text="ZigZag"),
                            shad.SelectOption(value="straight", text="Straight"),
                        ],
                        margin=ft.Margin.only(top=10),
                    ),
                ),
                Card(
                    "Relationship Map",
                    #"Default settings for new relationship maps.",
                    content=shad.Select(
                        label="View Mode",
                        value=settings.widgets.get("relationship_map", {}).get('view_mode', "curved"),
                        on_change=set_widget_view_mode,
                        data="relationship_map",
                        options=[
                            shad.SelectOption(value="curved", text="Curved"),
                            shad.SelectOption(value="zigzag", text="ZigZag"),
                            shad.SelectOption(value="straight", text="Straight"),
                        ],
                        margin=ft.Margin.only(top=10),
                    ),
                ),
                
            ]
        )
    )

@ft.component
def TemplateView(app, settings: Settings, story=None):
    page = ft.context.page
    types = [widget_name for widget_name, widget_data in settings.widgets.items() if 'sections' in widget_data]
    icons = [widget_data.get('icon') for widget_data in settings.widgets.values() if 'sections' in widget_data]
    type_index, set_type_index = ft.use_state(0)
    section_index, set_section_index = ft.use_state(0)
    adding_section, set_adding_section = ft.use_state(False)
    adding_field, set_adding_field = ft.use_state(None)
    section_input_ref = ft.use_ref(lambda: ft.Ref[ft.TextField]())
    field_input_ref = ft.use_ref(lambda: ft.Ref[ft.TextField]())
    header_ref = ft.use_ref(lambda: ft.Ref[ft.Row]())
    widget_type = types[type_index]
    template = settings.widgets.get(widget_type, {}).get('sections', [])
    section_names = [section['name'] for section in template]
    selected_index = min(section_index, max(len(section_names) - 1, 0))

    async def focus_new_input():
        if adding_section:
            if header_ref.current.current:
                await header_ref.current.current.scroll_to(offset=-1, duration=ft.Duration(milliseconds=200))
            if section_input_ref.current.current:
                await section_input_ref.current.current.focus()
        elif adding_field is not None and field_input_ref.current.current:
            await field_input_ref.current.current.focus()

    ft.use_effect(focus_new_input, dependencies=[adding_section, adding_field])

    def save(updated):
        settings.set_template(widget_type, updated)

    def error(message):
        page.show_dialog(shad.Toast(message, variant=shad.ToastVariant.DESTRUCTIVE))

    def add_section(e):
        name = sanitize(e.control.value or "")
        if not name or name in section_names:
            error("Section name is empty or already exists.")
            return
        save([*template, {'name': name, 'fields': {}}])
        set_section_index(len(section_names))
        set_adding_section(False)
        set_adding_field(None)

    def select_section(index):
        set_adding_field(None)
        set_section_index(index)

    def show_section_input():
        set_adding_field(None)
        set_adding_section(True)

    def show_field_input(name):
        set_adding_section(False)
        set_adding_field(name)

    def rename_section(index, name):
        def confirm(e=None):
            new_name = sanitize(title.value or "")
            if not new_name or (new_name != name and new_name in section_names):
                error("Section name is empty or already exists.")
                return
            save([
                {**section, 'name': new_name} if section_index == index else section
                for section_index, section in enumerate(template)
            ])
            page.pop_dialog()

        title = shad.Input(value=name, autofocus=True, on_submit=confirm)
        page.show_dialog(shad.Dialog(
            title=f"Rename {name}", content=title,
            actions=[
                shad.Button("Cancel", on_click=lambda: page.pop_dialog(), variant=shad.ButtonVariant.OUTLINE),
                shad.Button("Rename", on_click=confirm, variant=shad.ButtonVariant.OUTLINE),
            ],
        ))

    def move_section(index, offset):
        new_index = index + offset
        if 0 <= new_index < len(section_names):
            items = list(template)
            items[index], items[new_index] = items[new_index], items[index]
            save(items)
            set_section_index(new_index)

    def delete_section(index):
        if len(template) <= 2:
            return
        save([section for section_index, section in enumerate(template) if section_index != index])
        set_section_index(min(
            selected_index - (index < selected_index),
            len(template) - 2,
        ))

    def section_tab(index, name):
        return shad.ContextMenu(
            content=ft.GestureDetector(
                ft.Row([ft.Text(name)], alignment=ft.MainAxisAlignment.CENTER),
                on_tap=lambda e: select_section(index),
            ),
            items=[
                shad.MenuItem("Rename", ft.Icon(ft.Icons.EDIT_OUTLINED, ft.Colors.PRIMARY, 20), on_click=lambda: rename_section(index, name)),
                shad.MenuItem("Move Left", ft.Icon(ft.Icons.ARROW_RIGHT_ALT_OUTLINED, ft.Colors.PRIMARY, 20, rotate=math.pi),
                              on_click=lambda: move_section(index, -1), disabled=index == 0),
                shad.MenuItem("Move Right", ft.Icon(ft.Icons.ARROW_RIGHT_ALT_OUTLINED, ft.Colors.PRIMARY, 20),
                              on_click=lambda: move_section(index, 1), disabled=index == len(section_names) - 1),
                shad.Separator(ft.Margin.symmetric(vertical=4)),
                shad.MenuItem("Delete Section", ft.Icon(ft.Icons.DELETE_OUTLINE, ft.Colors.ERROR, 20),
                              on_click=lambda: delete_section(index), disabled=len(section_names) <= 2),
            ],
        )

    def section_view(index, section):
        name = section['name']
        fields = section['fields']

        def save_section(updated_fields):
            save([
                {**item, 'fields': updated_fields} if item_index == index else item
                for item_index, item in enumerate(template)
            ])

        def save_field(field, value):
            save_section({**fields, field: value})

        def delete_field(field):
            save_section({key: value for key, value in fields.items() if key != field})

        def add_field(e):
            field = sanitize(e.control.value or "")
            if not field or field in fields:
                error("Field name is empty or already exists.")
                return
            save_field(field, "")
            set_adding_field(None)

        def reorder(e):
            items = list(fields.items())
            items.insert(e.new_index, items.pop(e.old_index))
            save_section(dict(items))

        return ft.ReorderableListView(
            expand=True, scroll=ft.ScrollMode.AUTO, on_reorder=reorder,
            controls=[
                SectionFieldTextField(
                    key=f"{widget_type}:{name}:{field}", label=field, value=value,
                    on_blur=lambda e, field=field: save_field(field, e.control.value),
                    prefix_icon=ft.IconButton(ft.Icons.DELETE_OUTLINED, ft.Colors.ERROR,
                                              on_click=lambda e, field=field: delete_field(field)),
                    multiline=False, hint_text="Set default value here...",
                    margin=ft.Margin.symmetric(vertical=3),
                )
                for field, value in fields.items()
            ],
            footer=ft.Row([
                ft.TextButton(
                    "New Field", ft.Icon(ft.Icons.ADD_CIRCLE_OUTLINE_OUTLINED, ft.Colors.PRIMARY),
                    style=ft.ButtonStyle(
                        bgcolor=ft.Colors.SURFACE,
                        shape=ft.RoundedRectangleBorder(radius=8),
                        mouse_cursor=ft.MouseCursor.CLICK,
                    ),
                    on_click=lambda: show_field_input(name),
                    visible=adding_field != name,
                ),
                ft.TextField(
                    label="New Field Name", capitalization=ft.TextCapitalization.SENTENCES,
                    visible=adding_field == name, on_submit=add_field,
                    on_blur=lambda: set_adding_field(None),
                    dense=True, bgcolor=ft.Colors.SURFACE, data=name,
                    ref=field_input_ref.current if adding_field == name else None,
                ),
            ], margin=ft.Margin.only(top=10), tight=True),
        )

    def change_type(e):
        set_type_index(e.control.selected_index)
        set_section_index(0)
        set_adding_section(False)
        set_adding_field(None)

    def reset(e):
        save(TEMPLATE_DEFAULTS[widget_type]())
        set_section_index(0)
        set_adding_section(False)
        set_adding_field(None)

    tab_buttons = [section_tab(i, name) for i, name in enumerate(section_names)]
    if len(tab_buttons) >= 2:
        section_selector = ft.CupertinoSlidingSegmentedButton(
            controls=tab_buttons,
            thumb_color=ft.Colors.SURFACE,
            selected_index=selected_index,
            on_change=lambda e: select_section(e.control.selected_index),
        )
    elif tab_buttons:
        section_selector = ft.Container(
            tab_buttons[0], bgcolor=ft.Colors.SURFACE, border_radius=8, padding=10
        )
    else:
        section_selector = ft.Container()

    section_header = ft.Row([
        ft.Row([
            section_selector,
            ft.IconButton(
                ft.Icons.ADD_CIRCLE_OUTLINE_OUTLINED, ft.Colors.PRIMARY, 22,
                bgcolor=ft.Colors.SURFACE, height=32, width=40,
                on_click=show_section_input,
                visible=not adding_section,
                style=ft.ButtonStyle(
                    shape=ft.RoundedRectangleBorder(radius=8), mouse_cursor=ft.MouseCursor.CLICK,
                    padding=ft.Padding.symmetric(vertical=5, horizontal=9),
                ),
            ),
            ft.TextField(
                autofocus=True, label="Section Name", capitalization=ft.TextCapitalization.SENTENCES,
                on_submit=add_section, on_blur=lambda: set_adding_section(False),
                dense=True, bgcolor=ft.Colors.SURFACE,
                content_padding=ft.Padding.symmetric(vertical=8, horizontal=10),
                visible=adding_section, ref=section_input_ref.current,
            ),
        ], margin=ft.Margin.only(bottom=10, top=10)),
    ], scroll=ft.ScrollMode.AUTO, ref=header_ref.current)

    if section_names:
        section_content = ft.Tabs(
            length=len(section_names),
            selected_index=selected_index,
            on_change=lambda e: select_section(e.control.selected_index),
            expand=True,
            content=ft.Column([
                section_header,
                ft.TabBarView(
                    controls=[
                        section_view(index, section)
                        for index, section in enumerate(template)
                    ],
                    expand=True,
                ),
            ], expand=True, spacing=0),
        )
    else:
        section_content = ft.Column([
            section_header,
            ft.Text("Add a section to begin."),
        ], expand=True)


    def open_create_template_dialog(e=None):
        set_creating_template(True)
    
    creating_template, set_creating_template = ft.use_state(False)

    ft.use_dialog(create_template_dlg(settings, set_creating_template) if creating_template else None)

    new_template_button = ft.TextButton(
        "New Template", #ft.Icon(ft.Icons.ADD_CIRCLE_OUTLINE_OUTLINED, ft.Colors.PRIMARY),
        style=ft.ButtonStyle(
            bgcolor=ft.Colors.SURFACE,
            shape=ft.RoundedRectangleBorder(radius=8),
            mouse_cursor=ft.MouseCursor.CLICK,
        ),
        on_click=open_create_template_dialog,
        margin=ft.Margin.symmetric(horizontal=4, vertical=5)
    )

    return ft.Row([
        ft.NavigationRail(
            selected_index=type_index, 
            on_change=change_type,
            label_type=ft.NavigationRailLabelType.ALL, 
            bgcolor=ft.Colors.TRANSPARENT,
            scrollable=True,
            trailing=new_template_button,
            destinations=[
                ft.NavigationRailDestination(
                    icon=ft.Icon(all_icons[icons[i]], color=ft.Colors.ON_SURFACE),
                    selected_icon=ft.Icon(all_icons[icons[i]], color=ft.Colors.PRIMARY),
                    label=tag.replace('_', ' ').title(), padding=ft.Padding.only(top=20),
                )
                for i, tag in enumerate(types)
            ],
        ),
        ft.VerticalDivider(thickness=2, width=2),
        ft.Column([
            ft.Row([
                ft.Text(f"Editing {widget_type.replace('_', ' ').title()} template", theme_style=ft.TextThemeStyle.HEADLINE_MEDIUM, expand=True),
                ft.TextButton(
                    "Reset to Defaults", 
                    on_click=reset,
                    style=ft.ButtonStyle(
                        bgcolor=ft.Colors.SURFACE,
                        shape=ft.RoundedRectangleBorder(radius=8),
                        mouse_cursor=ft.MouseCursor.CLICK,
                    ),
                ),
            ]),
            ft.Divider(),
            section_content,
        ], expand=True, margin=10),
    ], expand=True, spacing=0)


@ft.component 
def ResourcesView(app, settings: Settings, story: Story=None):
    ''' Loads our resources settings view '''
    page = ft.context.page

    async def run_tutorial(e=None):
        await app.save_current_story()
        page.navigate("/tutorial")

    def open_website(e=None):
        webbrowser.open("https://storyboardstudio.org")
    
    return ft.Container(
        expand=True,
        padding=ft.Padding.only(left=20, right=20, top=20),
        content=ft.Column([
        
            ft.Row([
                ft.Container(
                    ft.Text("Click here to Run Tutorial", color=ft.Colors.PRIMARY, theme_style=ft.TextThemeStyle.BODY_MEDIUM, weight=ft.FontWeight.W_500), 
                    on_click=run_tutorial,
                ),
                ft.Container(
                    ft.IconButton(
                        ft.Icons.SCHOOL_OUTLINED,
                        icon_color=ft.Colors.PRIMARY,
                        on_click=run_tutorial, mouse_cursor="click", bgcolor=ft.Colors.SURFACE,
                        style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=4)),
                        tooltip="Click here to run the tutorial"
                    ),
                    border_radius=4, border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
                ),
                ft.Container(
                    ft.Text("Check out StoryBoard's website", color=ft.Colors.PRIMARY, theme_style=ft.TextThemeStyle.BODY_MEDIUM, weight=ft.FontWeight.W_500), 
                    on_click=open_website,
                    margin=ft.Margin.only(left=8)
                ),
                ft.Container(
                    ft.IconButton(
                        ft.Icons.WEB,
                        icon_color=ft.Colors.PRIMARY,
                        on_click=open_website, mouse_cursor="click", bgcolor=ft.Colors.SURFACE,
                        style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=4)),
                        tooltip="Click here to visit StoryBoard's website"
                    ),
                    border_radius=4, border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
                ),
            ], spacing=8, wrap=True), # Link

            

            Card(
                "Google Doc",
                "A widget for integrating Google Docs into your story workflow.",
                width=ft.context.page.width * 0.7
            ),
            Card(
                "Manuscript",
                "The main widget for creating all novel-based stories. Similar to Microsoft Word or Google Docs, use the manuscript widget as a fully built text editor",
                width=ft.context.page.width * 0.7
            ),
            
            Card(
                "Note",
                "A widget for all your ideas, themes, research, etc. Don't let the magic fade, save it here!",
                width=ft.context.page.width * 0.7
            ),
            Card(
                "Plotline",
                "A widget for visualizing the progression of your story. Create multiple plotlines for arcs, sub arcs, plot points, or regression & multi-timeline stories.",
                width=ft.context.page.width * 0.7
            ),
            Card(
                "Plot Chart",
                "A widget for fleshing out plotlines in your story in a node to connection based format.",
                width=ft.context.page.width * 0.7
            ),
            Card(
                "Map",
                "A widget to visualize locations in your story. Create a map for worlds, countries, cities, dungeons, etc. Connect locations on your map to other maps for a connected feel to your story!",
                width=ft.context.page.width * 0.7
            ),
            Card(
                "Chart",
                "A widget for visualizing power systems and other ideas in a chart format. Supports manipulation of bar and radar charts, with implicit animations!",
                width=ft.context.page.width * 0.7
            ),
            Card(
                "Relationship Map",
                "A widget to visualize how your characters connect to each other within a story. See family trees, friends, enemies, guilds, etc.",
                width=ft.context.page.width * 0.7
            ),
            Card(
                "Canvas Board",
                "A widget for planning out comic-based chapters for your story. Describe and sketch out your ideas for all you panels ahead of time. Connect them to an existing image to see how progress is coming along!",
                width=ft.context.page.width * 0.7,
                visible=False
            ),
            Card(
                "Character",
                "A widget for all the characters in your story. Flesh out your characters physical look, personality, origin, arcs, etc!",
                width=ft.context.page.width * 0.7
            ),
            Card(
                "World",
                "A widget to describe your world(s) for your story. Plan out the lore, history, governments, factions, power systems, etc. You can create templates for your worlds, and connect them to existing maps!",
                width=ft.context.page.width * 0.7
            ),
            Card(
                "Weapon",
                "A widget for all weapons in your story.",
                width=ft.context.page.width * 0.7
            ),
            Card(
                "Armor",
                "A widget for all armor in your story.",
                width=ft.context.page.width * 0.7
            ),
            Card(
                "Item",
                "A widget for all items in your story.",
                width=ft.context.page.width * 0.7
            ),
            Card(
                "MacGuffin",
                "A widget for all MacGuffins in your story.",
                width=ft.context.page.width * 0.7
            ),
            
        ], spacing=20, scroll=ft.ScrollMode.AUTO, expand=True, alignment=ft.MainAxisAlignment.START,)
    )

@ft.component
def CloudView(app, settings: Settings, story: Story=None):
    from utils import google_drive

    page = ft.context.page
    authed = app.is_cloud_authed()
    busy, set_busy = ft.use_state(False)

    async def _connect_clicked(e=None):
        set_busy(True)
        try:
            if authed:
                await asyncio.to_thread(google_drive.disconnect)
                app.cloud_authed = False
                page.show_dialog(shad.Toast("Disconnected from Google Drive."))
            else:
                page.show_dialog(shad.Toast("Opening browser to connect your Google account..."))
                await asyncio.to_thread(google_drive.authenticate)
                app.cloud_authed = True
                page.show_dialog(shad.Toast("Google account connected."))
        except Exception as ex:
            app.is_cloud_authed()
            page.show_dialog(shad.Toast(google_drive.describe_error(ex), variant=shad.ToastVariant.DESTRUCTIVE))
        finally:
            set_busy(False)

    async def _push_story_clicked(e=None):
        await google_drive.push_story_cloud(app, story.id if story else "")

    def _confirm(title: str, message: str, on_confirm):
        ''' Pulls overwrite local data, so ask first '''

        async def _confirmed(e=None):
            page.pop_dialog()
            await on_confirm()
        page.show_dialog(ft.AlertDialog(
            modal=True, title=ft.Text(title), content=ft.Text(message),
            actions=[
                ft.TextButton("Cancel", on_click=lambda: page.pop_dialog(), style=ft.ButtonStyle(mouse_cursor="click")),
                ft.TextButton("Pull and overwrite local", on_click=_confirmed, style=ft.ButtonStyle(color=ft.Colors.ERROR, mouse_cursor="click")),
            ],
        ))

    async def _do_pull_story():
        await google_drive.pull_story_cloud(app, story.id if story else "")

    async def _pull_story_clicked(e=None):
        if story is None:
            await google_drive.pull_story_cloud(app, "")
            return
        _confirm(
            "Pull story from cloud?",
            f"This replaces the local version of '{story.title}' with the one in your Google Drive.",
            _do_pull_story,
        )

    connect_button = ft.IconButton(
        ft.Icons.CLOUD_DONE_OUTLINED if authed else ft.Icons.CLOUD_OFF_OUTLINED,
        icon_color=ft.Colors.PRIMARY,# if authed else ft.Colors.ERROR,
        on_click=_connect_clicked, mouse_cursor="click", bgcolor=ft.Colors.SURFACE, disabled=busy,
        style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=4)),
        tooltip="Connect to Google Drive" if not authed else "Disconnect from Google Drive"
    )

    story_title = story.title if story else "None"
    has_story = authed and story is not None
    push_story_button = ft.IconButton(
        ft.CupertinoIcons.BOOK,
        icon_color=ft.Colors.PRIMARY if has_story else ft.Colors.OUTLINE_VARIANT,
        disabled=not has_story,
        on_click=_push_story_clicked, icon_size=50, mouse_cursor="click" if has_story else None, bgcolor=ft.Colors.SURFACE,
        style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=4))
    )
    push_story_desc = (
        f"Push current story: {story_title} to cloud, overriding the existing version in the cloud." if has_story
        else ("Open a story to push it" if authed else "Connect to Google Drive first")
    )

    pull_story_button = ft.IconButton(
        ft.CupertinoIcons.BOOK,
        icon_color=ft.Colors.PRIMARY if has_story else ft.Colors.OUTLINE_VARIANT,
        disabled=not has_story,
        on_click=_pull_story_clicked, icon_size=50, mouse_cursor="click" if has_story else None, bgcolor=ft.Colors.SURFACE,
        style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=4))
    )
    pull_story_desc = (
        f"Pull current story: {story_title} from cloud, overriding the existing local version." if has_story
        else ("Open a story to pull it" if authed else "Connect to Google Drive first")
    )

    return ft.Container(
        expand=True,
        padding=ft.Padding.only(left=20, right=20, top=20),
        content=ft.Column([
        
            ft.Row([
                ft.Text(
                    "Configure your connection to google drive to enable cloud sync. Status: " + ("Connected" if authed else "Not Connected"),
                    theme_style=ft.TextThemeStyle.BODY_MEDIUM,
                    color=ft.Colors.ON_SURFACE_VARIANT,
                ),
                ft.Container(connect_button, border=ft.Border.all(2, ft.Colors.OUTLINE_VARIANT), border_radius=4),
            ], wrap=True),
            
            #ft.Container(height=10),    # Spacer
            ft.Divider(),
            
            ft.Column(
                [

                    Card(
                        "Push To Cloud",
                        push_story_desc,
                        ft.Column([
                            ft.Row([
                                ft.Container(push_story_button, border=ft.Border.all(2, ft.Colors.OUTLINE_VARIANT), border_radius=4), 
                                ft.Text(f"Push Story '{story_title}'")
                            ], tight=True),
                            
                        ], margin=ft.Margin.only(top=10)),
                        width=400
                    ),
                    Card(
                        "Pull From Cloud",
                        pull_story_desc,
                        ft.Column([
                            ft.Row([
                                ft.Container(pull_story_button, border=ft.Border.all(2, ft.Colors.OUTLINE_VARIANT), border_radius=4), 
                                ft.Text(f"Pull Story '{story_title}'")
                            ], tight=True),
                            
                        ], margin=ft.Margin.only(top=10)),
                        width=400
                    ),
                    #ft.Divider(),
                
                ], 
                scroll=ft.ScrollMode.AUTO, spacing=20,
                visible=authed, 
                alignment=ft.MainAxisAlignment.START, horizontal_alignment=ft.CrossAxisAlignment.START, margin=ft.Margin.only(top=10, bottom=10)
            ),
            
        ], alignment=ft.MainAxisAlignment.START, expand=True, spacing=0, scroll=ft.ScrollMode.AUTO)
    )



@ft.component
def UpcomingFeaturesView(app, settings: Settings, story: Story=None):

    md = '''
# More Widgets! 
- Many widgets are planned with an emphasis on drawing support and comic capabilities\n
 
# Mobile App
- StoryBoard will be coming to Android and IOS app stores for mobile

# More Settings
- More settings and customization options
- Ability to create a StoryBoard account to match you settings, preferences, and template widgets between your devices

# Automatic Google Drive Sync
- The ability for StoryBoard to recognize your most recent changes between devices, and push and pull them automatically for you

# Better styling
- A more modern and uniform look is coming

# Better performance
- Mainly on desktop, but there are several inefficiencies in the app made out of convenience, that will be updated soon
'''

    return ft.Container(
        expand=True,
        padding=ft.Padding.only(left=20, right=20),
        content=ft.Column([
            ft.Markdown(
                value=md,
                md_style_sheet=ft.MarkdownStyleSheet(
                    h1_padding=ft.Padding.only(top=26),
                    h1_text_style=ft.TextStyle(weight=ft.FontWeight.BOLD, color=ft.Colors.ON_SURFACE),
                    list_bullet_text_style=ft.TextStyle(weight=ft.FontWeight.W_500, color=ft.Colors.ON_SURFACE_VARIANT),
                )
            )
        ], alignment=ft.MainAxisAlignment.START, expand=True, spacing=0, scroll=ft.ScrollMode.AUTO)
    )

@ft.component
def ChangeLogView(app, settings: Settings, story: Story=None):

    md = '''
# Version 0.4.0
- Implimented custom folder and file structure, dramatically improving load time of the rail on desktop
- Improved sync times for pushing and pulling story to the cloud

# Version 0.3.0
- Added Web View widget
- Google Docs now never open in a new tab, and can be edited directly within StoryBoard

# Version 0.2.0
- Initial alpha release of StoryBoard
'''
    # Version 1.0.0
    # - Initial Release for Mobile

    return ft.Container(
        expand=True,
        padding=ft.Padding.only(left=20, right=20, top=20),
        content=ft.Column([
            ft.Markdown(
                value=md,
                md_style_sheet=ft.MarkdownStyleSheet(
                    h1_text_style=ft.TextStyle(weight=ft.FontWeight.BOLD, color=ft.Colors.ON_SURFACE),
                    list_bullet_text_style=ft.TextStyle(weight=ft.FontWeight.W_500, color=ft.Colors.ON_SURFACE_VARIANT),
                )
            )
        ], alignment=ft.MainAxisAlignment.START, expand=True, spacing=0, scroll=ft.ScrollMode.AUTO)
    )


# Grab a view based on the category
SETTINGS_VIEWS = (AppearanceView, WidgetView, TemplateView, ResourcesView, CloudView, UpcomingFeaturesView, ChangeLogView)


# Standard styling for most text fields we use
@ft.control
class SettingsTextField(ft.TextField):
    
    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        # Default styles
        self.label_style = ft.TextStyle(weight=ft.FontWeight.BOLD, italic=True, size=16, color=ft.Colors.PRIMARY)
        self.dense = True
        self.text_style=ft.TextStyle(size=14)
        self.multiline=False
        self.capitalization=ft.TextCapitalization.SENTENCES
        self.bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST
        self.border=ft.OutlineInputBorder(side=ft.BorderSide(color=ft.Colors.TRANSPARENT), border_radius=4)




def create_template_dlg(settings: Settings, set_show_dlg: callable):
    return shad.Dialog(
        title="Create Your Template",
        description="Configure your template widget",
        content=NewTemplateBody(settings, set_show_dlg),
        on_dismiss=lambda: set_show_dlg(False),
    )

@ft.component
def NewTemplateBody(settings: Settings, set_show_dlg: callable):

    def get_icon_options() -> list[ft.Control]:
        ''' Returns a list of all available icons starting with the passed in dict for icon changing '''

        def handle_set_icon(new_icon: str):        
            set_icons_open(False) # Close the popover when an icon is selected
            template_data.current['icon'] = new_icon

        sorted_all_icons = add_all_icons(widget_icons)
        return [
            shad.Button(
                ft.Icon(icon, ft.Colors.ON_SURFACE),
                on_click=lambda e, i=icon_str: handle_set_icon(i), data=icon_str,
                variant=shad.ButtonVariant.GHOST,
                size=shad.ButtonSize.SM,
            ) for icon_str, icon in sorted_all_icons.items()
        ]

    # Sanitize and clean the template name for consistent usage
    def clean_name(name: str) -> str:
        return sanitize(name).lower().replace(" ", "_")

    # Create a new template based on the input name and current template data
    def create_template(e: ft.Event[ft.TextField]):
        template_name = clean_name(new_template_name)
        if template_name in settings.widgets:
            set_error_text("Name already exists")
            return
        settings.create_template(template_name, template_data.current)
        set_show_dlg(False)

    # Set the error message if our template already exists
    def set_error_message(e: ft.Event[ft.TextField]):
        template_name = clean_name(e.control.value)
        set_new_template_name(template_name)
        if template_name in settings.widgets:
            set_error_text("Name already exists")
        else:
            set_error_text(None)

    # Set the color
    def set_template_color(e: ft.Event[shad.Select]):
        template_data.current['color'] = e.control.value

    # State
    new_template_name, set_new_template_name = ft.use_state("")
    error_text, set_error_text = ft.use_state(None)
    icons_open, set_icons_open = ft.use_state(False)
    template_data = ft.use_ref({
        'color': "primary",
        'icon': "template",
        'sections': [
            {'name': 'Basic Info', 'fields': {}},
            {'name': 'Notes', 'fields': {}},
        ]
    })

    # Action buttons to simulate dialog actions, since we need the dialog template_data ref from this component, 
    # ... not the parent dialog in order to create template
    actions = [
        shad.Button("Cancel", on_click=lambda: set_show_dlg(False), color=ft.Colors.ERROR, size=shad.ButtonSize.SM, variant=shad.ButtonVariant.OUTLINE),
        shad.Button("Create", on_click=create_template, color=ft.Colors.PRIMARY, size=shad.ButtonSize.SM, variant=shad.ButtonVariant.OUTLINE),
    ]

    # Return a column as the content
    return ft.Column([
        shad.Input(    # Input for the template name
            value=new_template_name,
            autofocus=True,
            on_change=set_error_message,
            on_submit=create_template,
            error_text=error_text,
            label="Template Name"
        ),
        shad.Select(    # Select the color
            label="Color", 
            options=[shad.SelectOption(value=color, text=color.capitalize()) for color in colors],
            on_change=set_template_color,
            value="primary",
        ),
        shad.Popover(   # Select the icon
            shad.Button(
                leading=ft.Icon(all_icons.get(template_data.current['icon'])),
                content=ft.Text("Select Icon"),
                on_click=lambda: set_icons_open(not icons_open),
                size=shad.ButtonSize.SM, 
                variant=shad.ButtonVariant.OUTLINE
            ),
            ft.Column([
                ft.Row(
                    get_icon_options(),
                    width=min(300, ft.context.page.width * 0.3), 
                    wrap=True, expand=True,
                    spacing=0, run_spacing=0
                ),
            ], scroll=ft.ScrollMode.HIDDEN, tight=True, height=min(375, ft.context.page.height * 0.45)),
            open=icons_open,
            on_dismiss=lambda: set_icons_open(False)
        ),
        ft.Row(actions, alignment=ft.MainAxisAlignment.END)
    ], margin=ft.Margin.only(top=16), tight=True, spacing=20)


@ft.component
def DefaultWidgetIconSelect(widget_tag: str, settings: Settings, story: Story):

    def get_icon_options() -> list[ft.Control]:
        ''' Returns a list of all available icons starting with the passed in dict for icon changing '''

        def handle_set_icon(new_icon: str):        
            set_icons_open(False) # Close the popover when an icon is selected
            settings.set_default_widget_icon(widget_tag, new_icon, story)

        return [
            shad.Button(
                ft.Icon(icon, ft.Colors.ON_SURFACE),
                on_click=lambda e, i=icon_str: handle_set_icon(i), data=icon_str,
                variant=shad.ButtonVariant.GHOST,
                size=shad.ButtonSize.SM,
            ) for icon_str, icon in all_icons.items() 
        ]

    icons_open, set_icons_open = ft.use_state(False)

    return shad.Popover(   # Select the icon
        shad.Button(
            leading=ft.Icon(all_icons.get(settings.widgets.get(widget_tag, {}).get('icon', 'error'))),
            content=ft.Text(widget_tag.replace("_", " ").title()),
            on_click=lambda: set_icons_open(not icons_open),
            size=shad.ButtonSize.SM, 
            variant=shad.ButtonVariant.OUTLINE,
            bgcolor=ft.Colors.SURFACE
        ),
        ft.Column([
            ft.Row(
                get_icon_options(),
                width=min(300, ft.context.page.width * 0.3), 
                wrap=True, expand=True,
                spacing=0, run_spacing=0
            ),
        ], scroll=ft.ScrollMode.HIDDEN, tight=True, height=min(375, ft.context.page.height * 0.45)),
        open=icons_open,
        on_dismiss=lambda: set_icons_open(False)
    )