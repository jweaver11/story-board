#container to hold active view
import flet as ft
from models.views.story import Story
from models.widget import Widget
from models.widgets.manuscript import ManuscriptView
from models.widgets.note import NoteView
from models.widgets.bar_chart import BarChartView
from models.widgets.relationship_map import RelationshipMapView
from models.widgets.kanban import KanbanView
from models.widgets.radar_chart import RadarChartView
from models.widgets.plotline import PlotlineView
from models.widgets.map import MapView
from models.widgets.plot_chart import PlotChartView
from models.widgets.template import TemplateView
from models.widgets.web_view import WebViewView
from styles.colors import dark_gradient

# Return the appropriate view for a given widget based on its tag
def get_widget_view(widget: Widget, story: Story):
    tag = widget.tag if widget else None
    match tag:
        case 'manuscript':
            return ManuscriptView(widget, story)
        case 'note':
            return NoteView(widget, story)
        case 'bar_chart':
            return BarChartView(widget, story)
        case 'relationship_map':
            return RelationshipMapView(widget, story)
        case 'kanban':
            return KanbanView(widget, story)
        case 'radar_chart':
            return RadarChartView(widget, story)
        case 'plotline':
            return PlotlineView(widget, story) 
        case 'map':
            return MapView(widget, story)
        case 'plot_chart':
            return PlotChartView(widget, story)
        case 'web_view' | 'google_doc':
            return WebViewView(widget, story, key=f"web_view_component_{widget.id}")
        case _:
            return TemplateView(widget, story)

@ft.component
def MobileWorkspace(story):

    widget = story.get_widget_by_id(story.visible_mobile_widget)
    if not widget:
        return ft.Container(
            ft.Text("Select or create a widget to get started", theme_style=ft.TextThemeStyle.TITLE_LARGE, color=ft.Colors.ON_SURFACE_VARIANT), 
            expand=True, 
            alignment=ft.Alignment.CENTER, 
            padding=20,
            gradient=dark_gradient,
        )

    widget_view = get_widget_view(widget, story)

    return ft.Container(
        expand=True,
        gradient=dark_gradient,
        content=widget_view
    )
