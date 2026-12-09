import os

import contexts.constants as constants
from utils.safe_string_checker import sanitize


def _key(text: str) -> str:
    ''' Folder and file names are case-insensitive on Windows/macOS, so compare the safe name lowercased '''
    return sanitize(text or "").lower()

def _dir_key(path: str) -> str:
    return os.path.normcase(os.path.normpath(path or ""))

# Returns our filename for comparison or file saving purposes (title+tag+id)
def get_filename(title: str="", tag: str="") -> str:
    return f"{str(tag).replace('_', ' ').title()} {sanitize(title)}.json"

def check_widget_unique(story, title: str, id: str | None, tag: str, directory: str) -> bool:
    ''' True if no other widget in this directory would get the same filename. '''
    if not _key(title):
        return False

    target = _dir_key(directory)
    filename = get_filename(title, tag).lower()
    for widget in story.widgets.values():
        if widget.id == id:
            continue
        if _dir_key(widget.directory_path) == target and get_filename(widget.title, widget.tag).lower() == filename:
            return False
    return True

def check_story_unique(app, title: str, id: str) -> (bool | str):
    ''' True if no other story (loaded or already on disk) would use the same safe directory name '''
    
    def _key(text: str) -> str:
        ''' Folder and file names are case-insensitive on Windows/macOS, so compare the safe name lowercased '''
        return sanitize(text or "").lower()

    new_key = _key(title)
    if not new_key:
        return (False, "Story title cannot be blank")

    for story in app.stories.values():
        if story.id != id and _key(story.title) == new_key:
            return (False, "A story with this title already exists")

    return (True, "")

    # A leftover folder from an unloaded story would be overwritten by the new one
    own = app.stories.get(id)
    own_dir = os.path.normcase(os.path.normpath(own.get_directory_path())) if own else None
    target = os.path.normcase(os.path.normpath(os.path.join(STORIES_DIRECTORY_PATH, sanitize(title))))
    return not os.path.exists(target) or target == own_dir