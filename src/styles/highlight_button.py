import flet as ft

@ft.component
def HighlightButton(content=None, on_tap=None, is_round=False, use_padding=False, padding=8, **kwargs):
        
    
    highlighting, set_highlighting = ft.use_state(False)

    return ft.GestureDetector(
        on_enter=lambda: set_highlighting(True),
        on_exit=lambda: set_highlighting(False),
        on_tap=on_tap,
        mouse_cursor=ft.MouseCursor.CLICK,
        content=ft.Container(
            content=content, 
            border_radius=6, 
            shape=ft.BoxShape.CIRCLE if is_round else ft.BoxShape.RECTANGLE, 
            padding=padding if use_padding else None,
            bgcolor=ft.Colors.with_opacity(0.1, ft.Colors.ON_SURFACE) if highlighting else None,
        ), 
    )


    



    