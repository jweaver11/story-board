import flet as ft

@ft.control
class InteractiveViewer(ft.InteractiveViewer):
    def __init__(self, *args, **kwargs):

        super().__init__(
            expand=True, 
            constrained=False,
            scale_factor=800, 
            boundary_margin=1500,
            min_scale=0.02, 
            max_scale=3.0,
            *args,
            **kwargs
        )