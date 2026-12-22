import flet as ft
from view_components.desktop.menu_bar import MenuBar
from styles.colors import dark_gradient
import flet_shadcn_ui as shad
from contexts.contexts import AppContext, SettingsContext
from utils.check_unique import check_story_unique
from view_components.mobile.menu_bar import MobileMenuBar


# Called when creating our home view (No stories exist or none active)
@ft.component
def HomeView() -> ft.View: 
    ''' Creates a custom menu bar with new, open, and import new story buttons, and a create new story button in the middle'''

    app = ft.use_context(AppContext)
    page = ft.context.page


    # Called when file -> new is clicked
    def handle_create_story(e):
        ''' Opens a dialog to create a new story. Checks story is unique or not '''

        if page.route == "/tutorial":
            return page.show_dialog(shad.Toast("Action not possible during tutorial", variant=shad.ToastVariant.DESTRUCTIVE))
        
        async def submit_new_story(e=None):
            ''' Creates a new story with the given title '''

            title = story_title_field.value.strip()
            
            if not title or not check_story_unique(app, title, None):
                page.show_dialog(shad.Toast(
                    "Story title cannot be empty" if not title else f"A story named '{title}' already exists",
                    variant=shad.ToastVariant.DESTRUCTIVE,
                ))
                return None
            ft.context.page.pop_dialog()

            if app.create_story(title, template=template.value) is None:
                return  # Title was invalid or already used. Keep the dialog open
            

        # Create a reference to the text field so we can access its value
        story_title_field = shad.Input(
            label="Story Title",
            autofocus=True,
            on_submit=submit_new_story,
        )
    
        # The dialog that will pop up whenever the new story button is clicked
        dlg = shad.Dialog(

            # Title of our dialog
            title="Create New Story", 

            # Main content is text box for user to input story title
            content=ft.Column([
                story_title_field,
                shad.Separator(),
                #ft.Text("Templates", color=ft.Colors.ON_SURFACE, weight=ft.FontWeight.W_500),
                template :=shad.RadioGroup(
                    [
                        shad.Radio("blank", "Blank", "An empty story with no initial content."),
                        shad.Radio("default", "Default", "A story with basic structure and widgets.")
                    ],
                    "default",
                    label="Templates"
                )
            ]),

            # Our two action buttons at the bottom of the dialog
            actions=[
                shad.Button("Cancel", on_click=lambda: ft.context.page.pop_dialog(), color=ft.Colors.ERROR, variant=shad.ButtonVariant.OUTLINE, size=shad.ButtonSize.SM),
                shad.Button("Create Story", on_click=submit_new_story, color=ft.Colors.PRIMARY, variant=shad.ButtonVariant.OUTLINE, size=shad.ButtonSize.SM)
            ],
        )

        # Open our dialog in the overlay
        ft.context.page.show_dialog(dlg)

    # New story button
    new_story_button = ft.FloatingActionButton(
        "Create New Story",
        ft.Icons.ADD_OUTLINED,
        on_click=handle_create_story,
        bgcolor=ft.Colors.SURFACE,
        mouse_cursor=ft.MouseCursor.CLICK,
        shape=ft.RoundedRectangleBorder(radius=10),  
    )

    # Open story button
    open_story_button = ft.FloatingActionButton(
        "Open Story",
        ft.Icons.FOLDER_OPEN_OUTLINED,
        #on_click=handle_open_story,
        bgcolor=ft.Colors.SURFACE,
        mouse_cursor=ft.MouseCursor.CLICK,
        shape=ft.RoundedRectangleBorder(radius=10),  
    )

    # Container to hold the gradient background and buttons
    background_container = ft.Container(
        expand=True,
        alignment=ft.Alignment.CENTER,
        gradient=dark_gradient,
        content=ft.Column([
            new_story_button,
            open_story_button
        ], expand=True, horizontal_alignment=ft.CrossAxisAlignment.CENTER, alignment=ft.MainAxisAlignment.CENTER)
    )

    
    # Return the view
    return ft.View(
        route=ft.use_view_path(),
        disabled=app.cloud_syncing,
        spacing=0,                                             # No spacing between menubar and rest of page
        padding=ft.Padding.all(0), 
        expand=True,
        controls=[      # Desktop view controls
            MenuBar(),
            background_container,
        ] if not ft.context.page.platform.is_mobile() else [    # Mobile view controls
            ft.SafeArea(   
                expand=True,
                content=ft.Column(
                    expand=True,
                    spacing=0,
                    controls=[
                        background_container,
                        MobileMenuBar()
                    ]
                ),
            )
        ],
    )