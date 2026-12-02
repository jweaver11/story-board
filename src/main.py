'''
The main file to run the application.
Initializes the app, settings, page data, and renders our UI onto the page
'''

import flet as ft
from models.app import app

# Remove auto updates so we can improve performance
ft.context.disable_auto_update()

# Main function
async def main(page: ft.Page):
     
    # Load settings and previous story (if one exists)
    app.load_settings() 
    app.configure_page(page)
 
    # If its our first launch, show the welcome view
    if app.settings.get("is_first_launch", True):
        await page.push_route("/welcome")

    # Otherwise start loading the previous story
    else: 
        await page.push_route("/loading")   
        await app.load_previous_story(page)     

# Runs the app
ft.run(main)
