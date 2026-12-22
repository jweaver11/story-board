import flet as ft


text_style = ft.TextStyle(
    size=14,
    color=ft.Colors.ON_SURFACE,
    weight=ft.FontWeight.BOLD,
)

# Returns easy shadow for our text, with a given color, offset, and blur radius
class TextShadow(list):
    def __init__(self, color: ft.Colors = ft.Colors.BLACK, thickness: int=1, blur_radius: int=0):
        super().__init__([
            ft.BoxShadow(color=color, offset=ft.Offset(thickness, 0), blur_radius=blur_radius),
            ft.BoxShadow(color=color, offset=ft.Offset(-thickness, 0), blur_radius=blur_radius),
            ft.BoxShadow(color=color, offset=ft.Offset(0, thickness), blur_radius=blur_radius),
            ft.BoxShadow(color=color, offset=ft.Offset(0, -thickness), blur_radius=blur_radius),
            ft.BoxShadow(color=color, offset=ft.Offset(thickness, thickness), blur_radius=blur_radius),
            ft.BoxShadow(color=color, offset=ft.Offset(-thickness, thickness), blur_radius=blur_radius),
            ft.BoxShadow(color=color, offset=ft.Offset(thickness, -thickness), blur_radius=blur_radius),
            ft.BoxShadow(color=color, offset=ft.Offset(-thickness, -thickness), blur_radius=blur_radius),       
        ])

def context_menu_text(value: str="") -> ft.Row:
    return ft.Row(
        alignment=ft.MainAxisAlignment.CENTER,
        margin=ft.Margin.only(bottom=4, left=12, right=12),
        controls=[
            ft.Text(
                value, 
                style=ft.TextStyle(
                    color=ft.Colors.ON_SURFACE_VARIANT,
                    weight=ft.FontWeight.W_500,
                )
            )
        ]
    )

def popup_menu_text(value: str="") -> ft.PopupMenuItem:
    return ft.PopupMenuItem(
        padding=0,
        disabled=True,
        height=20,
        content=ft.Row(
            alignment=ft.MainAxisAlignment.CENTER,
            controls=[
                ft.Text(
                    value,
                    style=ft.TextStyle(
                        color=ft.Colors.ON_SURFACE_VARIANT,
                        weight=ft.FontWeight.W_500,
                    )
                )
            ]
        )
    )
    