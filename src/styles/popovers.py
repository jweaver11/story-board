import flet_shadcn_ui as shad
import flet as ft
from styles.colors import colors
from styles.icons import all_icons, add_all_icons, widget_icons
from dataclasses import dataclass


@ft.component
def ColorPopover(obj: dataclass, icon_color: str='', set_color: callable=None):

    def get_color_options() -> list[ft.Control]:
        ''' Returns a list of all available colors for icon changing '''

        def handle_set_color(color: str):
            set_open(False) # Close the popover when a color is selected
            if not set_color:
                obj.__setattr__('color', color) # Default to change the widgets color
            else:
                set_color(color)   # Run the provided set_color callback if available

        # List for our colors when formatted
        color_controls = [] 

        # Create our controls for our color options
        for color in colors:
            color_controls.append(
                shad.MenuItem(
                    content=ft.Icon(ft.Icons.CIRCLE, color=color, size=20),
                    on_click=lambda e, c=color: handle_set_color(c), 
                )
            )

        return color_controls

    open, set_open = ft.use_state(False)

    return shad.Popover(
        shad.MenuItem(
            leading=ft.Icon(ft.Icons.COLOR_LENS_OUTLINED, icon_color if icon_color else obj.color, size=20),
            content=ft.Row([ft.Text("Color"), ft.Icon(ft.Icons.ARROW_RIGHT, ft.Colors.OUTLINE, size=16)], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            on_click=lambda: set_open(not open),
            close_on_click=False,
        ),
        ft.Column(get_color_options(), tight=True, spacing=0, width=100, height=min(375, ft.context.page.height * 0.45), scroll=ft.ScrollMode.AUTO),
        open=open,
        on_dismiss=lambda: set_open(False)
    )

@ft.component
def IconPopover(obj: dataclass, icon: str, icon_color: str, starting_icons: dict=widget_icons, set_icon: callable=None):

    def get_icon_options() -> list[ft.Control]:
        ''' Returns a list of all available icons starting with the passed in dict for icon changing '''

        def handle_set_icon(new_icon: str):        
            set_open(False) # Close the popover when an icon is selected
            if not set_icon:
                obj.__setattr__('icon', new_icon) # Default to change the widgets icon
            else:
                set_icon(new_icon)   # Run the provided set_color callback if available

        sorted_all_icons = add_all_icons(starting_icons)
        return [
            shad.Button(
                ft.Icon(icon, icon_color),
                on_click=lambda e, i=icon_str: handle_set_icon(i), data=icon_str,
                variant=shad.ButtonVariant.GHOST,
                size=shad.ButtonSize.SM,
            ) for icon_str, icon in sorted_all_icons.items()
        ]

    open, set_open = ft.use_state(False)

    return shad.Popover(
        shad.MenuItem(
            leading=ft.Icon(all_icons.get(icon, ft.Icons.COLOR_LENS_OUTLINED), icon_color if icon_color else obj.color, size=20),
            content=ft.Row([ft.Text("Icon"), ft.Icon(ft.Icons.ARROW_RIGHT, ft.Colors.OUTLINE, size=16)], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            on_click=lambda: set_open(not open),
            close_on_click=False,
        ),
        ft.Column([
            ft.Row(
                get_icon_options(),
                width=min(300, ft.context.page.width * 0.3), 
                wrap=True, expand=True,
                spacing=0, run_spacing=0
            ),
        ], scroll=ft.ScrollMode.HIDDEN, tight=True, height=min(375, ft.context.page.height * 0.45)),
        open=open,
        on_dismiss=lambda: set_open(False)
    )

@ft.component
def SizePopover(obj: dataclass, color: str, set_size: callable=None):

    def handle_set_size(new_size: str):
        set_open(False) # Close the popover when a size is selected
        if not set_size:
            obj.__setattr__('size', new_size) # Default to change the widgets size
        else:
            set_size(new_size)   # Run the provided set_size callback if available

    open, set_open = ft.use_state(False)

    return shad.Popover(
        shad.MenuItem(
            leading=ft.Icon(ft.Icons.PHOTO_SIZE_SELECT_SMALL_OUTLINED, color, size=20),
            content=ft.Row([ft.Text("Size"), ft.Icon(ft.Icons.ARROW_RIGHT, ft.Colors.OUTLINE, size=16)], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            on_click=lambda: set_open(not open),
            close_on_click=False,
        ),
        ft.Column(
            tight=True,
            spacing=0,
            width=80,
            controls=[
                shad.MenuItem(
                    size, data=size, close_on_click=True,
                    on_click=lambda e, s=size: handle_set_size(s),
                ) for size in ("Small", "Medium", "Large", "Beefy")
            ],
        ),
        open=open,
        on_dismiss=lambda: set_open(False)
    )