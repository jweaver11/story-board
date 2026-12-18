import flet as ft
from models.views.story import StoryView, Story
import flet_shadcn_ui as shad
import shutil
import os
import math
from styles.card import Card
import asyncio
from utils.check_unique import check_story_unique
from view_components.desktop.menu_bar import MenuBar
from view_components.desktop.tree_view_rail import TreeViewRail
from view_components.desktop.workspace import Workspace
from contexts.contexts import AppContext, StoryContext
import uuid

LAST_TUTORIAL_STEP = 23
INITIAL_RAIL_WIDTH = 275

# Sets page title after mounting
def set_page_title(page: ft.Page):
    page.title = "StoryBoard (alpha) - Tutorial"

# Creates the story with a unique title
def create_tutorial_story(app, story: Story=None) -> Story:
    if story:
        return story
    story_title = "Tutorial"
    attempt: int = 1
    while True:
        story_title_unique, _ = check_story_unique(app, story_title)
        if story_title_unique:
            return app.create_story(title=story_title, template="none", change_route=False)    # Create story but keep this route
        story_title = f"Tutorial {str(attempt)}"
        attempt += 1

# Global variable to hold the tutorial story instance, since the story changes its value upon creation,
# use_state would re-create constantly
story = None

@ft.component
def TutorialView() -> ft.View:
    global story

    #print("TutorialView Called")

    # Grab the app context, and set the story value. Set the page title
    app = ft.use_context(AppContext)
    if not story:
        story = create_tutorial_story(app, story)
    ft.on_mounted(lambda: set_page_title(ft.context.page))

    # State
    tree_view_rail_visible, set_tree_view_rail_visible = ft.use_state(False)
    workspace_visible, set_workspace_visible = ft.use_state(False)
    

    # Return with our new story context for this route
    return StoryContext(
        story,
        lambda: ft.View(
            route=ft.use_view_path(),
            padding=0,
            spacing=0,
            expand=True,
            controls=ft.Stack(
                expand=True,
                controls=[
                    ft.Column(      # The base story view
                        spacing=0,
                        expand=True,
                        controls=[
                            MenuBar(),
                            ft.Container(
                                bgcolor=ft.Colors.SURFACE,
                                expand=True,
                                content=ft.Row([
                                    TreeViewRail(visible=tree_view_rail_visible, rail_width=INITIAL_RAIL_WIDTH),
                                    Workspace(story, story.workspace_selected_index, story.hide_widget, visible=workspace_visible),
                                ], spacing=0, expand=True)
                            ),
                        ]
                    ),
                    # Overlay sitting overtop the story
                    TutorialOverlay(
                        story,
                        set_tree_view_rail_visible,
                        set_workspace_visible
                    )  
                ]
            )
        )
    )


@ft.component
def TutorialOverlay(
    story: Story,
    set_tree_view_rail_visible: callable,
    set_workspace_visible: callable
) -> ft.Stack:
    ''' Returns a list of controls the tutorial story will use in the overlay '''
    
    def exit_tutorial_clicked(e=None):
        ''' Ends the tutorial and routes to the home page '''

        async def confirm_exit(e=None):
            app.delete_story(story.id)
            ft.context.page.pop_dialog()
            ft.context.page.navigate("/")
            await asyncio.sleep(0.2)
            ft.context.page.show_dialog(shad.Toast("You can access the tutorial anytime in Settings -> Resources", duration=7000))

        ft.context.page.show_dialog(
            shad.Dialog(
                title="Are you sure you want to exit the tutorial?", 
                actions=[
                    shad.Button("No, Continue Tutorial", on_click=lambda _: ft.context.page.pop_dialog(), color=ft.Colors.ERROR, size=shad.ButtonSize.SM, variant=shad.ButtonVariant.OUTLINE),
                    shad.Button("Yes, Exit Tutorial", on_click=confirm_exit, color=ft.Colors.PRIMARY, size=shad.ButtonSize.SM, variant=shad.ButtonVariant.DESTRUCTIVE)
                ]
            )
        )

    # Load the previous tutorial step
    async def previous_tutorial_step(e=None):
        if step.current > 0:
            step.current -= 1
            await configure_step()

    # Load the next tutorial step
    async def next_tutorial_step(e=None):
        if step.current < LAST_TUTORIAL_STEP:
            step.current += 1
            await configure_step()

    # Create the widget for this story if it doesn't exist
    async def create_widget(widget_tag: str):
        
        # Skip Google Docs, since they are not in the workspace
        if widget_tag == 'google_doc':
            ft.context.page.show_dialog(shad.Toast("Google Docs are not available in the tutorial."))
            return
        title = widget_tag.replace("_", " ").title()
        for w in story.widgets.values():
            if w.tag == widget_tag: # If we already exist, just show it and return
                await story.show_widget(widget_id=w.id)   
                return
        await story.create_widget(title, widget_tag)
       
    # Give us the actual content of the current tutorial step
    async def configure_step():
        match step.current:
            case 0:
                set_tip_title_text("StoryBoard")
                set_tip_width(350)
                set_tip_text("StoryBoard")
                set_tip_left(ft.context.page.width / 2 - tip_width / 2)
                set_tip_top(ft.context.page.height / 2 - 150)
                set_arrow_visible(False)
                set_arrow_left(15)
                set_arrow_top(50)
                set_tip_text("StoryBoard is a story creation and organizational tool for both novel and comic based authors, meant to be used by itself or in tandem with other creative tools." \
                        "\n\nThis tutorial will give you a quick introduction to everything you will need when creating your masterpiece!" \
                        "\n\nUse the buttons at the bottom of the app for, previous step, next step, or to exit the tutorial." \
                        "\n\nKeep in mind, any changes you make will be deleted upon exiting the tutorial."
                )
            case 1:
                set_arrow_visible(True)
                set_tip_title_text("File Menu")
                set_tip_text("This is the File Menu, where you will manage your stories, exporting, and settings.")
                set_tip_left(55)
                set_tip_top(50)
                set_arrow_left(15)
                set_arrow_top(50)
            case 2:
                set_tip_title_text("Settings")   
                set_tip_text("You can also open the settings from here")
                set_arrow_left(ft.context.page.width - 32)
                set_tip_left(ft.context.page.width - 20 - tip_width)
                set_arrow_top(50)
                set_tip_top(50)
                set_arrow_icon(ft.Icons.ARROW_UPWARD)
            case 3:
                set_tip_title_text("Cloud Connect")
                set_tip_text("Connect to your Google Drive here or in the settings to save and sync your work across devices." \
                             "\n\nYou can also create new Google Docs from within StoryBoard.")
                set_arrow_left(ft.context.page.width - 72)
                set_arrow_top(50)
                set_arrow_icon(ft.Icons.ARROW_UPWARD)
                set_tip_left(ft.context.page.width - 72 - 20 - tip_width)
                set_tip_top(50)
                set_tree_view_rail_visible(False)
            case 4:
                set_tip_title_text("Create Items")
                set_tip_text("Create new Widgets here, and folders to organize them." \
                    "\n\nWidgets are the building blocks of your story. We'll go through them one by one soon.")
                set_arrow_top(100)
                set_tip_top(100)
                set_tip_left(144)
                set_arrow_left(104)
                set_arrow_visible(True)
                set_tree_view_rail_visible(True)
            case 5:
                set_arrow_icon(ft.Icons.ARROW_UPWARD)
                set_tip_title_text("Sort Items")
                set_tip_text("Sort your widgets and folders here.")
                set_arrow_top(100)
                set_tip_top(100)
                set_tip_left(200)
                set_arrow_left(160)
                set_arrow_visible(True)
                set_arrow_flip(None)
                set_tip_width(350)
                set_workspace_visible(False)
            case 6:
                set_tip_title_text("Workspace")
                set_tip_text("Here is your workspace. This is where you can build your widgets\n\nLet's go through each widget one by one.")
                set_tip_top(ft.context.page.height - 370)
                set_tip_left(10)
                set_tip_width(265)
                set_arrow_left(235)
                set_arrow_top(ft.context.page.height - 410)
                set_arrow_visible(True)
                set_arrow_icon(ft.Icons.ARROW_BACK)
                set_arrow_flip(ft.Flip(True))
                set_workspace_visible(True)
            case 7:
                set_tip_title_text("Google Doc")
                set_tip_text("Create and edit google docs from within your story in StoryBoard.\n\n" \
                    "This widget is disabled until you connect your Google account (and in the tutorial).")
                await create_widget("google_doc")
            case 8:
                set_tip_title_text("Manuscript")
                set_tip_text("The meat and potatoes for creating all novel-based stories.\n\n" \
                    "Similar to Google Docs and Microsoft Word, use the manuscript widget as your built-in text editor.\n\n" \
                    "Many widgets have sidebars on the right side for additional info and options.")
                await create_widget("manuscript")
            case 9:
                set_tip_title_text("Note")
                set_tip_text("The perfect note-card organization board for all your ideas, themes, research, and anything else you can imagine.")
                await create_widget("note")
            case 10:
                set_tip_title_text("Kanban")
                set_tip_text("A widget for organizing tasks and story elements in a Kanban board style." \
                "\n\nCreate columns for different stages of your workflow and move cards between them as you progress." \
                "\n\nOpen settings -> templates to customize your Kanban template.")
                await create_widget("kanban")
            case 11:
                set_tip_title_text("Plotline")
                set_tip_text("Plotlines help visualize your Story's progression using plot points and markers." \
                "\n\nRight click the plotline to add new plot points or markers, and to see the rest of the options. " \
                "These options can be set to default for all new Plotlines in settings -> widgets" \
                "\n\nThis widget also works well for tracking D&D Campaigns :)")
                await create_widget("plotline")
            case 12:
                set_tip_title_text("Plot Chart")
                set_tip_text("As the alternative to Plotlines, Plot Charts allow you to organize your Story's progression in a node-edge based structure." \
                "\n\nThese particularly shine when you need to track complex storylines with multiple branching paths." \
                "\n\nRight click anywhere on the stack to add a new Node, then drag the connectors to connect to other Nodes.")
                await create_widget("plot_chart")
            case 13:
                set_tip_title_text("Map")
                set_tip_text("A widget for visualizing the geography of your world." \
                "\n\nRight click the map to create locations with fleshed out information, or change the background image." \
                "\n\nDraw your own maps using StoryBoard, or upload an existing file to use as the map.")
                await create_widget("map")
            case 14:
                set_tip_title_text("Radar Chart")
                set_tip_text("The radar chart is the ultimate vizualization of any power system in your story." \
                "\n\nUse it to compare different characters, abilities, or any other elements in your story." \
                "\n\nUse the sidebar to add new datasets and nodes, and adjust options about the chart.")
                await create_widget("radar_chart")
            case 15:
                set_tip_title_text("Bar Chart")
                set_tip_text("One of the most common ways to visualize data in your story." \
                "\n\nUse it to compare different characters, abilities, or any other elements in your story." \
                "\n\nUse the sidebar to add new groups and rods, and adjust options about the chart.")
                await create_widget("bar_chart")
            case 16:
                set_tip_title_text("Connection Map")
                set_tip_text("Visualize connections between characters or any other widgets in your story." \
                "\n\nDrag widgets from the rail onto the stack to add them to the Connection Map. Drag between characters to create or delete a connection."
                "\n\nThis widget can be particularly useful for romance stories.")
                await create_widget("connection_map")   
                set_tip_top(ft.context.page.height - 370)
                set_tip_left(10)
                set_arrow_left(tip_width - 40)
                set_arrow_top(ft.context.page.height - 410)
                set_arrow_visible(True)
                set_arrow_icon(ft.Icons.ARROW_BACK)
                set_arrow_rotate(None)

            case 17:
                set_tip_title_text("Character")
                set_tip_text("A widget for all the characters in your story." \
                "\n\nFlesh out your characters looks, personality, origin, arcs, etc." \
                "\n\nOpen settings -> templates to customize your character template.")
                await create_widget("character")   
            case 18:
                set_tip_title_text("World")
                set_tip_text("Build your world(s) in your story in their entirety." \
                "\n\nCreate your lore, power systems, government, geography and more!" \
                "\n\nOpen settings -> templates to customize your world template.")
                await create_widget("world")   
            case 19:
                set_tip_title_text("Weapon")
                set_tip_text("A widget for all weapons in your story." \
                "\n\nFlesh out their size, abilities, looks, cost, and any other ideas you have!" \
                "\n\nOpen settings -> templates to customize your weapon template.")
                await create_widget("weapon")
            case 20:
                set_tip_title_text("Armor")
                set_tip_text("A widget for all armor in your story." \
                "\n\nFlesh out their size, abilities, looks, cost, and any other ideas you have!" \
                "\n\nOpen settings -> templates to customize your armor template.")
                await create_widget("armor")
            case 21:
                set_tip_title_text("Item")
                set_tip_text("A widget for all items, weapons, armor, and MacGuffins in your story." \
                "\n\nFlesh out their size, abilities, looks, cost, and any other ideas you have!" \
                "\n\nOpen settings -> templates to customize your item template.")
                await create_widget("item")
            case 22:
                set_tip_title_text("MacGuffin")
                set_tip_text("A widget for all MacGuffins in your story." \
                "\n\nFlesh out their size, abilities, looks, cost, and any other ideas you have!" \
                "\n\nOpen settings -> templates to customize your MacGuffin template.")
                await create_widget("macguffin")
            case 23:
                set_tip_title_text("Tutorial Complete!")
                set_tip_text("Get out there and create your masterpiece!")
                set_tip_left(ft.context.page.width / 2 - 137.5)
                set_tip_top(ft.context.page.height / 2 - 150)
                set_arrow_top(ft.context.page.height - 90)
                set_arrow_left(ft.context.page.width / 2 - 12)
                set_arrow_rotate(ft.Rotate(math.pi / 2 * 3))
                set_arrow_visible(True)

    # Context
    app = ft.use_context(AppContext)
            
    # State
    step = ft.use_ref(0)
    tip_width, set_tip_width = ft.use_state(350)
    tip_title_text, set_tip_title_text = ft.use_state("")
    tip_text, set_tip_text = ft.use_state("")
    tip_left, set_tip_left = ft.use_state(ft.context.page.width / 2 - tip_width / 2)
    tip_top, set_tip_top = ft.use_state(ft.context.page.height / 2 - 150)
    arrow_left, set_arrow_left = ft.use_state(20)
    arrow_top, set_arrow_top = ft.use_state(10)
    arrow_visible, set_arrow_visible = ft.use_state(False)
    arrow_icon, set_arrow_icon = ft.use_state(ft.Icons.ARROW_UPWARD)
    arrow_flip, set_arrow_flip = ft.use_state(None)
    arrow_rotate, set_arrow_rotate = ft.use_state(None)
    
    # Sets all our state values from above and the passed in ones as well
    ft.on_mounted(configure_step)
    
    # Title and tip text that sit in the container
    tutorial_title = ft.Text(tip_title_text, theme_style=ft.TextThemeStyle.TITLE_LARGE, weight=ft.FontWeight.BOLD)
    tutorial_tip = ft.Text(tip_text, weight=ft.FontWeight.W_500, color=ft.Colors.ON_SURFACE_VARIANT)

    # Container that moves on the stack to display the tips
    tutorial_tip_container = ft.Container(
        padding=20,
        width=tip_width, 
        left=tip_left, 
        top=tip_top,
        animate_position=ft.Animation(500, ft.AnimationCurve.FAST_LINEAR_TO_SLOW_EASE_IN),
        border_radius=8,
        bgcolor=ft.Colors.SURFACE,
        content=ft.Column(
            tight=True,
            controls=[
                tutorial_title,
                tutorial_tip,
            ], 
        ),
    )

    # Arrow to point at the subject of the tip
    tutorial_arrow = ft.Icon(
        arrow_icon, 
        ft.Colors.PRIMARY, 
        scale=1.5, 
        left=arrow_left, 
        top=arrow_top, 
        opacity=1 if arrow_visible else 0,
        animate_position=ft.Animation(500, ft.AnimationCurve.FAST_LINEAR_TO_SLOW_EASE_IN), 
        flip=arrow_flip,
        rotate=arrow_rotate,
    )
    
    # Return stack that allows our items to move around
    return ft.Stack(
        expand=True,
        on_size_change=configure_step,
        size_change_interval=100,
        controls=[
            tutorial_tip_container,
            tutorial_arrow,
            ft.Row([
                shad.Button(        # Previous button
                    "Prev", ft.Icons.UNDO,
                    on_click=previous_tutorial_step, 
                    variant=shad.ButtonVariant.PRIMARY, 
                    size=shad.ButtonSize.LG,
                ),
                shad.Button(        # Exit button
                    "Exit Tutorial", 
                    on_click=exit_tutorial_clicked, 
                    variant=shad.ButtonVariant.DESTRUCTIVE,
                    size=shad.ButtonSize.LG
                ),
                shad.Button(        # Next button
                    "Next", ft.Icons.REDO,
                    on_click=next_tutorial_step, 
                    variant=shad.ButtonVariant.PRIMARY, 
                    size=shad.ButtonSize.LG,
                ),
            ], bottom=10, left=0, right=0, alignment=ft.MainAxisAlignment.CENTER),
        ]
    )