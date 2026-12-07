import flet as ft

def configure_page(app, settings, page: ft.Page):
    ''' Configure page styling and functionality '''

    def page_resized(e: ft.WindowEvent):
        # Catch page resizing when app is initializing and ignore them
        if app.ignore_settings_change == True:     
            return
        
        # If we're minmized, save nothing and just return
        if e.page.window.minimized:
            return

        # If we maximized the page, just save that, not the size
        if e.page.window.maximized:
            app.update_settings_data(**{'page': {'is_maximized': True}})
            return
        
        # If page not maximized or minimized, save the size
        else:
            app.update_settings_data(**{
                'page': {
                    'is_maximized': False,
                    'width': e.page.width,
                    'height': e.page.height,
                    'left': e.page.window.left,
                    'top': e.page.window.top,
                }
            })

    # Intercept the close event BEFORE the window tears down so canvas.capture() still works.
    async def on_window_event(e: ft.WindowEvent):
        if e.type == ft.WindowEventType.CLOSE:

            # Save the story thats open (its widgets) and our settings
            #await app.save_current_story()
            #await app.save_settings()  
            
            page.window.prevent_close = False
            await page.window.destroy()

    # Sets our app title
    page.title = "StoryBoard (alpha)"

    # Sets our themes based on settings
    page.theme = ft.Theme(color_scheme_seed=settings.get('page', {}).get('theme_color', "blue"))  
    page.dark_theme = ft.Theme(color_scheme_seed=settings.get('page', {}).get('theme_color', "blue")) 
    page.theme_mode = settings.get('page', {}).get('theme_mode', "dark")  

    # Sets the title of our app, padding, and maximizes the window
    page.padding = ft.Padding.only(top=0, left=0, right=0, bottom=0)    

    page.window.prevent_close = True


    # Set the window size as maximized or not
    if settings.get('page', {}).get('is_maximized', False):
        page.window.maximized = True
    else:
        width = settings.get('page', {}).get('width', 1920)
        height = settings.get('page', {}).get('height', 1080)
        left = settings.get('page', {}).get('left', 0)
        top = settings.get('page', {}).get('top', 0)
        if width is not None:
            page.window.width = width
        if height is not None:
            page.window.height = height
        if left is not None:
            page.window.left = left
        if top is not None:
            page.window.top = top

    # Handle page events
    page.on_resize = page_resized
    page.window.on_event = on_window_event
    

    #print("Settings loaded with data: ", settings.data)
    page.fonts = {
        "Arial": None,
        "Open Sans": "/fonts/OpenSans-VariableFont_wdth,wght.ttf",
        "Pacifico": "/fonts/Pacifico-Regular.ttf",
        "Ibarra Real Nova": "/fonts/IbarraRealNova-VariableFont_wght.ttf",
        "Nunito": "/fonts/Nunito-VariableFont_wght.ttf",
        "Roboto": "/fonts/Roboto-VariableFont_wght.ttf",
    }       

    # Load our custom fonts
    for saved_font in settings.get('text_options', {}).get('fonts', []):
        font_name = saved_font.get('font_name')
        file_name = saved_font.get('file_name')
        if font_name and file_name:
            page.fonts[font_name] = f"/fonts/{file_name}"

    page.update()   # Apply page configs