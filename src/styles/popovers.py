import flet_shadcn_ui as shad
import flet as ft
from src.styles.colors import colors


@ft.component
def ColorPopover(obj, icon_color: str='', set_color: callable=None):

    def get_color_options() -> list[ft.Control]:
        ''' Returns a list of all available colors for icon changing '''

        def handle_set_color(e: ft.Event[shad.MenuItem]):
            set_open(False) # Close the popover when a color is selected
            if not set_color:
                obj.__setattr__('color', e.control.data) # Default to change the widgets color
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
            leading=ft.Icon(ft.Icons.COLOR_LENS_OUTLINED, icon_color if icon_color else obj.color, size=20),
            content=ft.Row([ft.Text("Color"), ft.Icon(ft.Icons.ARROW_RIGHT, ft.Colors.OUTLINE, size=16)], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            trailing=ft.Icons.ARROW_RIGHT,
            on_click=lambda: set_open(not open),
            close_on_click=False,
        ),
        ft.Column(get_color_options(), tight=True, spacing=0, width=100, height=min(375, ft.context.page.height * 0.45), scroll=ft.ScrollMode.AUTO),
        open=open,
        on_dismiss=lambda: set_open(False)
    )

