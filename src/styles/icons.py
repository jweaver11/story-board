import flet as ft



# Icons used in general purposes
icons = {
    'circle': ft.Icons.CIRCLE,
    'flag': ft.Icons.FLAG,
    'location_pin': ft.Icons.LOCATION_PIN,
    'dangerous': ft.Icons.DANGEROUS,
    'star': ft.Icons.STAR,
    'warning': ft.Icons.WARNING,
    'lightbulb': ft.Icons.LIGHTBULB,
    'help': ft.Icons.HELP,
    'bookmark': ft.Icons.BOOKMARK,
    'lock': ft.Icons.LOCK,
    'play_arrow': ft.Icons.PLAY_ARROW,
    'pause': ft.Icons.PAUSE,
    'send': ft.Icons.SEND,
    'edit': ft.Icons.EDIT,
    'delete': ft.Icons.DELETE,
    'save': ft.Icons.SAVE,
    'cloud': ft.Icons.CLOUD,
    'bug_report': ft.Icons.BUG_REPORT,
    'location_on': ft.Icons.LOCATION_ON,
    'album': ft.Icons.ALBUM,
    'bolt': ft.Icons.BOLT,
    'brightness_5': ft.Icons.BRIGHTNESS_5,
    'diamond': ft.Icons.DIAMOND,
    'done': ft.Icons.DONE,
    'extension': ft.Icons.EXTENSION,
    'favorite': ft.Icons.FAVORITE,
    'group': ft.Icons.GROUP,
    'all_inclusive': ft.Icons.ALL_INCLUSIVE,
    'alt_route': ft.Icons.ALT_ROUTE,
    'anchor': ft.Icons.ANCHOR,
    'apartment': ft.Icons.APARTMENT,
    'api': ft.Icons.API,
    'apple': ft.Icons.APPLE,
    'attach_money': ft.Icons.ATTACH_MONEY,
    'auto_awesome': ft.Icons.AUTO_AWESOME,
}



# Icons used for character relationship maps
connection_icons = {
    'link': ft.Icons.LINK,
    'favorite': ft.Icons.FAVORITE,
    'heart_broken': ft.Icons.HEART_BROKEN,
    'sentiment_satisfied_outlined': ft.Icons.SENTIMENT_SATISFIED_OUTLINED,
    'sentiment_dissatisfied_outlined': ft.Icons.SENTIMENT_DISSATISFIED_OUTLINED,
    'handshake': ft.Icons.HANDSHAKE,
    'school': ft.Icons.SCHOOL,
    'work_outlined': ft.Icons.WORK_OUTLINED,
    'family_restroom_outlined': ft.Icons.FAMILY_RESTROOM_OUTLINED,
    'people_outlined': ft.Icons.PEOPLE_OUTLINED,
    'health_and_safety': ft.Icons.HEALTH_AND_SAFETY,
    'sports_esports': ft.Icons.SPORTS_ESPORTS,
}

# Icons for locations on maps
location_icons = {
    'location_pin': ft.Icons.LOCATION_PIN,
    'terrain': ft.Icons.TERRAIN,
    'forest': ft.Icons.FOREST,
    'water': ft.Icons.WATER,
    'location_city': ft.Icons.LOCATION_CITY,
    'home': ft.Icons.HOME,
    'villa': ft.Icons.VILLA,
    'stairs_outlined': ft.Icons.STAIRS_OUTLINED,
    'castle': ft.Icons.CASTLE,
    'thunderstorm': ft.Icons.THUNDERSTORM,
    'cottage': ft.Icons.COTTAGE,
    'location_searching': ft.Icons.LOCATION_SEARCHING,
    'star': ft.Icons.STAR,
    'flare': ft.Icons.FLARE,
    'fireplace': ft.Icons.FIREPLACE,
}

# Allows widgets to use any of the other icons
def build_widget_icons_dict() -> dict:
    dict = {
        'manuscript': ft.Icons.DESCRIPTION_OUTLINED,
        'google_doc': ft.Icons.CLOUD_OUTLINED,
        'canvas': ft.Icons.BRUSH_OUTLINED,
        'canvas_board': ft.Icons.SPACE_DASHBOARD_OUTLINED,
        'note': ft.Icons.LIBRARY_BOOKS_OUTLINED,
        'character': ft.Icons.PERSON_OUTLINED,
        'plotline': ft.Icons.TIMELINE_OUTLINED,
        'map': ft.Icons.MAP_OUTLINED,
        'world': ft.Icons.PUBLIC_OUTLINED,
        'connection_map': ft.Icons.LINK_OUTLINED,
        'item': ft.Icons.DIAMOND_OUTLINED,
        'armor': ft.Icons.SHIELD_OUTLINED,
        'weapon': ft.Icons.GAVEL_OUTLINED,
        'macguffin': ft.Icons.STAR_OUTLINE_ROUNDED,
        'comic_preview': ft.Icons.SLIDESHOW_OUTLINED,
        'bar_chart': ft.Icons.INSERT_CHART_OUTLINED,
        'radar_chart': ft.CupertinoIcons.COMPASS,
        'plot_chart': ft.Icons.ACCOUNT_TREE_OUTLINED,
        'kanban': ft.Icons.VIEW_KANBAN_OUTLINED,
        'web_view': ft.Icons.WEB_OUTLINED,
        'error': ft.Icons.ERROR_OUTLINE,

        # Additional
        'account_balance_outlined': ft.Icons.ACCOUNT_BALANCE_OUTLINED,
        'abd_outlined': ft.Icons.ADB_OUTLINED,
        'airplanemode_active_outlined': ft.Icons.AIRPLANEMODE_ACTIVE_OUTLINED,
        'airport_shuttle_outlined': ft.Icons.AIRPORT_SHUTTLE_OUTLINED,
        'album_outlined': ft.Icons.ALBUM_OUTLINED
    }

    #for key, value in icons.items():
        #dict[key] = value

    return dict

widget_icons = build_widget_icons_dict()

# TODO: Could not find (ASK AI):
# desert, valley, plains, river, natural features, geography, regions,