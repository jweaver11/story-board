import os

import contexts.constants as constants
from utils.safe_string_checker import return_safe_name


def _key(text: str) -> str:
    ''' Folder and file names are case-insensitive on Windows/macOS, so compare the safe name lowercased '''
    return return_safe_name(text or "").lower()


def check_story_unique(title: str, id: str) -> bool:
    ''' True if no other story (loaded or already on disk) would use the same safe directory name '''
    #from models.app import app
    return

    new_key = _key(title)
    if not new_key:
        return False

    for story in app.stories.values():
        if story.data.get('id') != id and _key(story.data.get('title', '')) == new_key:
            return False

    # A leftover folder from an unloaded story would be overwritten by the new one
    own = app.stories.get(id)
    own_dir = os.path.normcase(os.path.normpath(own.data.get('directory_path', ''))) if own else None
    target = os.path.normcase(os.path.normpath(os.path.join(constants.STORIES_DIRECTORY_PATH, return_safe_name(title))))
    return not os.path.exists(target) or target == own_dir


def _dir_key(path: str) -> str:
    return os.path.normcase(os.path.normpath(path or ""))


def check_widget_unique(story, title: str, id: str, tag: str, directory: str) -> bool:
    ''' True if no other widget in this directory would get the same filename ("<tag> <safe title>.json"). The same name and tag may repeat in different directories '''
    new_key = _key(title)
    if not new_key:
        return False

    target = _dir_key(directory)
    for widget in story.widgets.values():
        if widget.data.get('id') == id:
            continue
        if widget.data.get('tag') != tag:
            continue
        if _dir_key(widget.data.get('directory_path')) == target and _key(widget.data.get('title', '')) == new_key:
            return False
    return True