import flet as ft
import asyncio
import flet_shadcn_ui as shad

@ft.component
def WelcomeView() -> ft.View:
    ''' Creates a loading view to be shown while the app is initializing '''

    page = ft.context.page

    async def skip_tutorial(e=None):
        ''' Save that we have launched the app before, and route to the home view '''
        page.navigate("/")
        page.show_dialog(shad.Toast("You can access the tutorial anytime in Settings -> Resources"))


    animating, set_animating = ft.use_state(False)
    animation_done, set_animation_done = ft.use_state(False)

    ft.on_mounted(lambda: asyncio.create_task(animate_welcome_text(set_animating, set_animation_done)))

    text = ft.Text(
        "Welcome to StoryBoard", 
        theme_style="headlineLarge", 
        weight=ft.FontWeight.W_500,
        expand=1,
        opacity=0 if not animating else 1,      # Opacity gets changed in main
        animate_opacity=ft.Animation(5000, ft.AnimationCurve.EASE_IN_OUT),
    )
    skip_tutorial_button = shad.Button(
        "Skip Tutorial", 
        size=shad.ButtonSize.LG,
        on_click=skip_tutorial, 
        variant=shad.ButtonVariant.OUTLINE,
        opacity=0 if not animation_done else 1,
        disabled=not animation_done,
        animate_opacity=ft.Animation(250, ft.AnimationCurve.EASE_IN_OUT),
    )
    run_tutorial_button = shad.Button(
        "Run Tutorial", 
        size=shad.ButtonSize.LG,
        on_click=lambda: page.navigate("/tutorial"), 
        variant=shad.ButtonVariant.OUTLINE,
        opacity=0 if not animation_done else 1,
        disabled=not animation_done,
        animate_opacity=ft.Animation(250, ft.AnimationCurve.EASE_IN_OUT),
    )
    

    return ft.View(
        route="/welcome",
        controls=[
            ft.Container(expand=4),    # Spacing
            text,
            ft.Row(
                alignment=ft.MainAxisAlignment.CENTER, 
                spacing=20, 
                controls=[
                    skip_tutorial_button,
                    run_tutorial_button,
                ], 
            ),
            ft.Text(
                "\nplz run tutorial, I worked really hard on it :)", 
                opacity=0 if not animation_done else 1, 
                color=ft.Colors.ON_SURFACE_VARIANT,
                animate_opacity=ft.Animation(250, ft.AnimationCurve.EASE_IN_OUT),
            ),
            ft.Container(expand=4)     # Spacing
        ],
        horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=10,
        vertical_alignment=ft.MainAxisAlignment.CENTER,
    )


async def animate_welcome_text(set_animating: callable, set_animation_done: callable):
    ''' Animates the welcome text opacity '''
    await asyncio.sleep(0.2)    # Force initial
    set_animating(True)
    await asyncio.sleep(5)    
    set_animation_done(True)