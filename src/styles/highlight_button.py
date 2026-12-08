import flet as ft

@ft.component
def HighlightButton(content=None, on_tap=None, is_round=False, use_padding=False, padding=None, **kwargs):
        
    padding, set_padding = ft.use_state(padding)
    if not padding:
        set_padding(8 if use_padding else None)

    highlighting, set_highlighting = ft.use_state(False)

    return ft.GestureDetector(
        on_enter=lambda: set_highlighting(True),
        on_exit=lambda: set_highlighting(False),
        on_tap=on_tap,
        content=ft.Container(
            content=content, 
            border_radius=6, 
            shape=ft.BoxShape.CIRCLE if is_round else ft.BoxShape.RECTANGLE, 
            padding=padding,
            bgcolor=ft.Colors.with_opacity(0.1, ft.Colors.ON_SURFACE) if highlighting else None,
        ), 
    )


    