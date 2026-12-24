import flet as ft


def add_all_icons(start_dict: dict) -> dict:
    ''' Accepts a passed in starting dict and adds all our icons to it '''
    for key, value in all_icons.items():
        start_dict[key] = value
    return start_dict

# Build in widget icons
widget_icons = {
    'google_doc': ft.Icons.CLOUD_OUTLINED,
    'manuscript': ft.Icons.DESCRIPTION_OUTLINED,
    'note': ft.Icons.LIBRARY_BOOKS_OUTLINED,
    'kanban': ft.Icons.VIEW_KANBAN_OUTLINED,
    'plotline': ft.Icons.TIMELINE_OUTLINED,
    'plot_chart': ft.Icons.ACCOUNT_TREE_OUTLINED,
    'map': ft.Icons.MAP_OUTLINED,
    'web_view': ft.Icons.WEB_OUTLINED,
    'radar_chart': ft.CupertinoIcons.COMPASS,
    'bar_chart': ft.Icons.INSERT_CHART_OUTLINED,
    'relationship_map': ft.Icons.LINK_OUTLINED,
    'canvas_board': ft.Icons.SPACE_DASHBOARD_OUTLINED,
    'character': ft.Icons.PERSON_OUTLINED,
    'world': ft.Icons.PUBLIC_OUTLINED,
    'weapon': ft.Icons.GAVEL_OUTLINED,
    'armor': ft.Icons.SHIELD_OUTLINED,
    'item': ft.Icons.DIAMOND_OUTLINED,
    'macguffin': ft.Icons.STAR_OUTLINE_ROUNDED,
    'error': ft.Icons.ERROR_OUTLINE,

    # Not in use
    'canvas': ft.Icons.BRUSH_OUTLINED,
    'comic_preview': ft.Icons.SLIDESHOW_OUTLINED,
}

# Icons used for plot points
plot_point_icons = {
    'circle': ft.Icons.CIRCLE,
    'location_searching': ft.Icons.LOCATION_SEARCHING,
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

# Icons for locations on maps
location_icons = {
    'location_pin': ft.Icons.LOCATION_PIN,
    'terrain': ft.Icons.TERRAIN,
    'forest': ft.Icons.FOREST,
    'park': ft.Icons.PARK,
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
    'wb_sunny': ft.Icons.WB_SUNNY,
    'grass': ft.Icons.GRASS,
    'wind': ft.CupertinoIcons.WIND,
    'drop': ft.CupertinoIcons.DROP
}



# Icons used for connction maps
connection_icons = {
    'link': ft.Icons.LINK,
    'favorite': ft.Icons.FAVORITE,
    'heart_broken': ft.Icons.HEART_BROKEN,
    'sentiment_satisfied_outlined': ft.Icons.SENTIMENT_SATISFIED_OUTLINED,
    'sentiment_dissatisfied_outlined': ft.Icons.SENTIMENT_DISSATISFIED_OUTLINED,
    'volunteer_activism': ft.Icons.VOLUNTEER_ACTIVISM,
    'local_fire_department': ft.Icons.LOCAL_FIRE_DEPARTMENT,
    'people_alt': ft.Icons.PEOPLE_ALT,
    'badge': ft.Icons.BADGE,
    'person': ft.Icons.PERSON,
    'person_search': ft.Icons.PERSON_SEARCH,
    'sports_mma': ft.Icons.SPORTS_MMA,
    'verified_user': ft.Icons.VERIFIED_USER,
    'chat': ft.Icons.CHAT,
    'volunteer_activism': ft.Icons.VOLUNTEER_ACTIVISM,
    'person_off': ft.Icons.PERSON_OFF,
    'handshake': ft.Icons.HANDSHAKE,
    'school': ft.Icons.SCHOOL,
    'work': ft.Icons.WORK,
    'family_restroom': ft.Icons.FAMILY_RESTROOM,
    'health_and_safety': ft.Icons.HEALTH_AND_SAFETY,
    'sports_esports': ft.Icons.SPORTS_ESPORTS,
}

# All other icons anyone could possibly want
all_icons = {}

# Make sure we contain the rest of the icons
all_icons.update(widget_icons)
all_icons.update(plot_point_icons)
all_icons.update(location_icons)
all_icons.update(connection_icons)

# Any additional icons we might want tagged onto the end
all_icons.update({
    'bookmark': ft.Icons.BOOKMARK,
    'account_balance_outlined': ft.Icons.ACCOUNT_BALANCE_OUTLINED,
    'adb_outlined': ft.Icons.ADB_OUTLINED,
    'airplanemode_active_outlined': ft.Icons.AIRPLANEMODE_ACTIVE_OUTLINED,
    'airport_shuttle_outlined': ft.Icons.AIRPORT_SHUTTLE_OUTLINED,
    'album_outlined': ft.Icons.ALBUM_OUTLINED,
    'template': ft.Icons.FILE_PRESENT_OUTLINED,
})



# TODO: Could not find (ASK AI):
# desert, valley, plains, river, natural features, geography, regions,
