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