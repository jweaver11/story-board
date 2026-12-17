import flet as ft

# Standard styling for most text fields we use
@ft.control
class TextField(ft.TextField):
    
    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        # Default styles
        self.label_style = ft.TextStyle(weight=ft.FontWeight.BOLD, italic=True, size=16, color=ft.Colors.PRIMARY)
        self.dense = True
        self.text_style=ft.TextStyle(size=14)
        self.multiline=True
        self.capitalization=ft.TextCapitalization.SENTENCES
        self.bgcolor=kwargs.get('bgcolor', ft.Colors.SURFACE_CONTAINER_HIGH)
        self.border=ft.OutlineInputBorder(side=ft.BorderSide(color=ft.Colors.TRANSPARENT), border_radius=4)
        

# Standard styling for most text fields we use
@ft.control
class SingleLineTextField(ft.TextField):
    
    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        # Default styles
        self.label_style = ft.TextStyle(weight=ft.FontWeight.BOLD, italic=True, size=16, color=ft.Colors.PRIMARY)
        self.dense = True
        self.text_style=ft.TextStyle(size=14)
        self.multiline=False
        self.capitalization=ft.TextCapitalization.SENTENCES
        self.bgcolor=ft.Colors.SURFACE_CONTAINER_HIGH
        self.border=ft.OutlineInputBorder(side=ft.BorderSide(color=ft.Colors.TRANSPARENT), border_radius=4)



# Styling for title in the sidebar
@ft.control
class SidebarTitleTextField(ft.TextField):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
    
        # Default styles
        self.dense = True
        self.text_style=ft.TextStyle(weight=ft.FontWeight.BOLD, size=24)
        self.content_padding=ft.Padding.only(top=2, bottom=2)
        self.capitalization=ft.TextCapitalization.WORDS
        self.bgcolor=ft.Colors.TRANSPARENT
        self.border=ft.OutlineInputBorder(side=ft.BorderSide(color=ft.Colors.TRANSPARENT), border_radius=4)
        self.expand=True
        
        

# Meant to be used with no label
@ft.control
class NoLabelTextField(TextField):
    
    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        self.dense = True
        self.border=ft.OutlineInputBorder(side=ft.BorderSide(color=ft.Colors.TRANSPARENT), border_radius=4)
        self.text_style=ft.TextStyle(size=14)
        self.multiline=kwargs.get('multiline', True)
        self.content_padding=kwargs.get('content_padding', ft.Padding.all(0))
        self.capitalization=ft.TextCapitalization.SENTENCES
        self.bgcolor=kwargs.get('bgcolor', ft.Colors.SURFACE_CONTAINER_HIGHEST)
        self.weight=kwargs.get('weight', ft.FontWeight.W_500)
        
# Underlined Text Fields
@ft.control
class UnderlinedTextField(TextField):
    
    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        #self.border=ft.InputBorder.UNDERLINE
        #self.border_color=ft.Colors.BLACK
        #self.border_width=1
        self.label_style = ft.TextStyle(weight=ft.FontWeight.W_500, size=16)
        self.dense = True
        
        self.text_style=ft.TextStyle(size=14)
        self.multiline=True
        self.capitalization=ft.TextCapitalization.SENTENCES
        self.bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST
        
# Small textfields
@ft.control
class SmallTextField(TextField):
    
    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        self.label_style = ft.TextStyle(weight=ft.FontWeight.W_500, size=12)
        self.content_padding=ft.Padding.all(4)
        self.text_style=ft.TextStyle(color=ft.Colors.ON_SURFACE_VARIANT, size=12, weight=ft.FontWeight.W_500)
        self.capitalization=ft.TextCapitalization.SENTENCES
        self.multiline=True
        self.text_align=ft.TextAlign.CENTER
        self.bgcolor=ft.Colors.TRANSPARENT
        self.border=ft.OutlineInputBorder(side=ft.BorderSide(color=ft.Colors.TRANSPARENT), border_radius=4)

# Styling for fields under templates and settings -> templates not under the overview tab
@ft.control
class SectionFieldTextField(ft.TextField):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.border = {ft.ControlState.DEFAULT: ft.OutlineInputBorder(side=ft.BorderSide(color=ft.Colors.OUTLINE_VARIANT), border_radius=8)}
        self.text_style = ft.TextStyle(size=18)
        self.multiline = kwargs.get('multiline', True)
        self.capitalization = ft.TextCapitalization.SENTENCES
        self.bgcolor = kwargs.get('bgcolor', ft.Colors.SURFACE)
        self.width = 475