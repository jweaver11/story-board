import os

import contexts.constants as constants
from utils.safe_string_checker import return_safe_name


def _key(text: str) -> str:
    ''' Folder and file names are case-insensitive on Windows/macOS, so compare the safe name lowercased '''
    return return_safe_name(text or "").lower()

def _dir_key(path: str) -> str:
    return os.path.normcase(os.path.normpath(path or ""))

# Returns our filename for comparison or file saving purposes (title+tag+id)
def get_filename(title: str="", tag: str="") -> str:
    return f"{str(tag).replace('_', ' ').title()} {return_safe_name(title)}.json"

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
