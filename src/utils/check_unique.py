import os

import contexts.constants as constants
from utils.safe_string_checker import return_safe_name

# Returns our filename for comparison or file saving purposes (title+tag+id)
def get_filename(title: str="", tag: str="") -> str:
    return f"{str(tag).replace('_', ' ').title()} {return_safe_name(title)}.json"

def check_widget_unique(story, title: str, tag: str) -> (bool | str):
    ''' Checks passed in tag and title and sees if a widget already exists in the story '''
    title = return_safe_name(title or "")
    if not title:
        return (False, "Title is not valid")

    for widget in story.widgets.values():
        if get_filename(widget.title, widget.tag) == get_filename(title, tag):
            return (False, f"A widget with the name '{title}' and tag already exists in that directory")
        
    return (True, "")