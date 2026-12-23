import flet as ft
from models.views.story import Story
from models.widget import Widget, WidgetView, Sidebar
from flet_quill import FletQuill, FletQuillEditor, FletQuillToolbar
import math
import os
import asyncio
import uuid
from styles.text_fields import TextField
import flet_shadcn_ui as shad
from dataclasses import dataclass, field
from contexts.contexts import SettingsContext
from utils.check_unique import get_filename


MANUSCRIPT_WIDTH = 820
MANUSCRIPT_HEIGHT = 1060
MANUSCRIPT_VERTICAL_MARGIN = 50
MANUSCRIPT_HORIZONTAL_MARGIN = 70

MANUSCRIPT_PADDING = 40


# Class that holds our text manuscript objects
@ft.observable
@dataclass
class Manuscript(Widget):
    tag: str = "manuscript"
    icon: str = "manuscript"
    manuscript_data: list = None

    async def export(self, file_type: str="docx"):
        manuscript_data = self.manuscript_data or []
        paragraphs = self._parse_manuscript_ops(manuscript_data)

        if file_type == "docx":
            return self._export_docx(paragraphs)
        elif file_type == "pdf":
            return self._export_pdf(paragraphs)
        elif file_type == "txt":
            return self._export_txt(paragraphs)

        return None

    # Splits our quill delta ops (list of {'insert': str, 'attributes': dict}) into paragraphs of styled runs
    def _parse_manuscript_ops(self, ops: list) -> list:
        paragraphs = [[]]
        for op in ops:
            text = op.get('insert', "")
            attributes = op.get('attributes', {}) or {}
            if not isinstance(text, str):
                continue
            segments = text.split('\n')
            for idx, segment in enumerate(segments):
                if segment:
                    paragraphs[-1].append({'text': segment, **attributes})
                if idx < len(segments) - 1:
                    paragraphs.append([])
        if paragraphs and not paragraphs[-1]:
            paragraphs.pop()
        return paragraphs

    # Converts a '#RRGGBB'/'#AARRGGBB' hex color string into an (r, g, b) tuple
    def _hex_to_rgb(self, color: str):
        if not isinstance(color, str) or not color.startswith("#"):
            return None
        hex_value = color.lstrip("#")
        if len(hex_value) == 8:
            hex_value = hex_value[-6:]
        if len(hex_value) != 6:
            return None
        try:
            return tuple(int(hex_value[i:i + 2], 16) for i in (0, 2, 4))
        except ValueError:
            return None

    # Builds a .docx file from our paragraphs, returning the raw file bytes
    def _export_docx(self, paragraphs: list) -> bytes:
        from docx import Document
        from docx.shared import Pt, RGBColor
        from io import BytesIO

        document = Document()
        for runs in paragraphs:
            paragraph = document.add_paragraph()
            for run_data in runs:
                run = paragraph.add_run(run_data.get('text', ""))
                run.bold = bool(run_data.get('bold', False))
                run.italic = bool(run_data.get('italic', False))
                run.underline = bool(run_data.get('underline', False))

                font_size = run_data.get('size')
                if font_size:
                    try:
                        run.font.size = Pt(float(font_size))
                    except (TypeError, ValueError):
                        pass

                font_family = run_data.get('font')
                if font_family:
                    run.font.name = font_family

                rgb = self._hex_to_rgb(run_data.get('color'))
                if rgb:
                    run.font.color.rgb = RGBColor(*rgb)

        buffer = BytesIO()
        document.save(buffer)
        return buffer.getvalue()

    # Joins our paragraphs into plain text, ready to be written to a .txt file
    def _export_txt(self, paragraphs: list) -> str:
        return "\n".join("".join(run.get('text', "") for run in runs) for runs in paragraphs)

    # Rasterizes our paragraphs onto paginated images and packs them into a multi-page .pdf file
    def _export_pdf(self, paragraphs: list) -> bytes:
        from PIL import Image, ImageDraw, ImageFont
        from io import BytesIO

        font_size = 14
        line_height = int(font_size * 1.5)
        usable_width = MANUSCRIPT_WIDTH - MANUSCRIPT_PADDING * 2
        bottom_limit = MANUSCRIPT_HEIGHT - MANUSCRIPT_PADDING

        font_path = os.path.join(os.path.dirname(__file__), "..", "..", "assets", "fonts", "OpenSans-VariableFont_wdth,wght.ttf")
        try:
            font = ImageFont.truetype(os.path.normpath(font_path), font_size)
        except OSError:
            font = ImageFont.load_default()

        def new_page():
            page = Image.new("RGB", (MANUSCRIPT_WIDTH, MANUSCRIPT_HEIGHT), "white")
            return page, ImageDraw.Draw(page)

        pages = []
        page, draw = new_page()
        cursor_y = MANUSCRIPT_PADDING

        for runs in paragraphs:
            paragraph_text = "".join(run.get('text', "") for run in runs)
            words = paragraph_text.split(" ") if paragraph_text else [""]
            line = ""
            for word in words:
                candidate = f"{line} {word}".strip()
                if line and draw.textlength(candidate, font=font) > usable_width:
                    if cursor_y + line_height > bottom_limit:
                        pages.append(page)
                        page, draw = new_page()
                        cursor_y = MANUSCRIPT_PADDING
                    draw.text((MANUSCRIPT_PADDING, cursor_y), line, font=font, fill="black")
                    cursor_y += line_height
                    line = word
                else:
                    line = candidate

            if cursor_y + line_height > bottom_limit:
                pages.append(page)
                page, draw = new_page()
                cursor_y = MANUSCRIPT_PADDING
            draw.text((MANUSCRIPT_PADDING, cursor_y), line, font=font, fill="black")
            cursor_y += line_height

        pages.append(page)

        buffer = BytesIO()
        pages[0].save(buffer, format="PDF", save_all=True, append_images=pages[1:])
        return buffer.getvalue()

    # Opens the dialog to export
    async def handle_export(self, e=ft.Event[ft.Button]):

        async def export_confirmed(e=None):
            folder_path = await ft.FilePicker().get_directory_path()
            if not folder_path:
                return

            destination_path = os.path.join(folder_path, f"{self.title} {self.tag}{export_type_select.value}")

            data = await self.export(export_type_select.value.lstrip("."))
            if data is None:
                print("Data none")
                return
           
            mode, encoding = ("w", "utf-8") if isinstance(data, str) else ("wb", None)
            try:
                with open(destination_path, mode, encoding=encoding) as destination_file:
                    destination_file.write(data)
            except Exception as e:
                print(f"Error exporting {self.title}: {e}")
                
            ft.context.page.pop_dialog()
            
        

            
        export_type_select = shad.Select(
            value=".docx",
            label="File Type", data="manuscript",
            width=100, 
            options=[
                shad.SelectOption(".docx"),
                shad.SelectOption(".pdf"),
                shad.SelectOption(".txt"),
            ]
        )

            
        ft.context.page.show_dialog(
            shad.Dialog(
                title="Export Manager",
                description="Select the widgets to export, and which formats to use for each.",
                content=ft.Column([
                    export_type_select,
                ], tight=True, scroll=ft.ScrollMode.AUTO),
                actions=[
                    shad.Button("Cancel", on_click=lambda: ft.context.page.pop_dialog(), color=ft.Colors.ERROR, variant=shad.ButtonVariant.OUTLINE, size=shad.ButtonSize.SM),
                    shad.Button("Export", on_click=export_confirmed, color=ft.Colors.PRIMARY, variant=shad.ButtonVariant.OUTLINE, size=shad.ButtonSize.SM)
                ]
            )
        )

        
@ft.component
def ManuscriptView(manuscript: Manuscript, story: Story) -> WidgetView:

    # Get the word count of the manuscript
    def get_word_count() -> str:
        wc = 0
        for block in manuscript.manuscript_data or []:
            if "insert" in block:
                if isinstance(block["insert"], str):
                    wc += len(block["insert"].split())
        set_word_count(f"Word Count: {wc}")


    

    # Saves the ref of our quill editor without flooding the ui with updates
    async def save_manuscript_data(e=None):
        quill_data_ref.current = await quill_ref.current.save()

    # Sets whatever our most up to date data is to the manuscript object
    def set_manuscript_data():
            manuscript.manuscript_data = quill_data_ref.current

    # Hides the word count popover and updates the word count
    def hide_word_count(_=None):
        set_show_word_count(False)
        get_word_count()

    # State
    quill_ref = ft.use_ref(ft.Ref(FletQuillEditor()))   # Ref for the editor to save
    quill_data_ref = ft.use_ref(manuscript.manuscript_data) # Ref to store the current manuscript data without flooding the UI with updates
    show_word_count, set_show_word_count = ft.use_state(False)  # State for whether the word count popover is visible
    word_count, set_word_count = ft.use_state(f"Word Count: 0") # State for storing the current word count

    # Get word cound on launch and set manuscript data
    ft.use_effect(lambda: get_word_count())
    ft.on_unmounted(set_manuscript_data)
    

    # Word count button
    word_count_button = shad.Popover(
        ft.Icon(ft.CupertinoIcons.TEXTFORMAT_SIZE, ft.Colors.ON_SURFACE),
        ft.Text(word_count),
        open=show_word_count,
        on_dismiss=hide_word_count
    )
        
    
    # Grab our flet quill elements
    quill_toolbar = FletQuillToolbar(
        controller_id=manuscript.id,
        expand=True,
        toolbar_buttons=[ft.GestureDetector(word_count_button, on_enter=get_word_count, on_tap=lambda: set_show_word_count(not show_word_count))]
    )  
   
    quill_editor = FletQuillEditor(    # Editor
        controller_id=manuscript.id,
        text_data=manuscript.manuscript_data,   # Pass in data
        placeholder_text=f"Start your {str(manuscript.title).lower()} here...",
        expand=True, min_height=MANUSCRIPT_HEIGHT,
        ref=quill_ref
    )

    
    editor_container = ft.Container(
        ft.KeyboardListener(quill_editor, on_key_down=save_manuscript_data),
        expand=True,
        border_radius=4, 
        bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST, 
        padding=MANUSCRIPT_PADDING
    )

    sidebar_width, set_sidebar_width = ft.use_state(0)

    return WidgetView(
        manuscript,
        ft.Column([
            ft.Container(
                quill_toolbar, 
                bgcolor=ft.Colors.SURFACE, 
                alignment=ft.Alignment.CENTER_LEFT, 
                padding=ft.Padding.only(left=4),
            ),
            ft.Divider(2, 2),
            ft.Row([
                ft.Container(
                    editor_container,
                    expand=True, 
                    padding=ft.Padding.symmetric(horizontal=MANUSCRIPT_HORIZONTAL_MARGIN / 2, vertical=MANUSCRIPT_VERTICAL_MARGIN / 2)
                ),
                Sidebar(manuscript, story, sidebar_width), 
            ], spacing=0, expand=True, vertical_alignment=ft.CrossAxisAlignment.CENTER),
        ], spacing=0, expand=True, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        padding=0,
        on_size_change=lambda e: set_sidebar_width(e.width/4),
        size_change_interval=50,
    )