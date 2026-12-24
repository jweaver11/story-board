''' Loads our settings and contexts from JSON files '''
import os
import json
from contexts.constants import SETTINGS_FILE_PATH
from contexts.constants import STORIES_DIRECTORY_PATH

def check_file(file_path: str):
    ''' Checks if a file exists, and creates it with default data if it doesn't '''
    if not os.path.exists(file_path):
        os.makedirs(os.path.dirname(file_path), exist_ok=True)  # Ensure directory exists
        with open(file_path, "w", encoding='utf-8') as f:
            json.dump({}, f)
        return False

def load_settings() -> dict:
    ''' Loads our settings from a JSON file into our rendered settings control. If none exist, creates default settings '''
    check_file(SETTINGS_FILE_PATH) # Check the file exists
    
    try:
        # Read the JSON file
        with open(SETTINGS_FILE_PATH, "r", encoding='utf-8') as f:
            settings_data = json.load(f)
            
    # If there's an error, we will create default settings
    except Exception:
        settings_data = None  

    # Sets our app settings to our loaded settings. If none were loaded (I.E. first launch), Settings with create its own defaults
    return settings_data or {}



# Called on app startup in main
def load_stories(app):
    ''' Loads our saved stories from the json files in story folders within the stories directory. If none exist, do nothing '''
    from models.views.story import Story

    # Create the stories directory if it doesnt exist already
    os.makedirs(STORIES_DIRECTORY_PATH, exist_ok=True)
        
    # Iterate through all items in the stories directory
    for story_folder in os.listdir(STORIES_DIRECTORY_PATH):

        story_directory = os.path.join(STORIES_DIRECTORY_PATH, story_folder)
        
        # Look for JSON files within this story folder (ignore subdirectories)
        try:
            
            # Check every item (folder and file) in this story folder
            for item in os.listdir(story_directory):

                # Check for the story json data file. If it is, we'll load our story around this file data
                if item.endswith(".json"):

                    # Set the file path to this json file so we can open it
                    file_path = os.path.join(story_directory, item)

                    # Read the JSON file
                    with open(file_path, "r", encoding='utf-8') as f:
                        # Set our data to be passed into our objects
                        story_data = json.load(f)

                        if not story_data:
                            print("No story data")
                            break

                    # Our story title is the same as the folder
                    story_title = story_data.get("title", "Untitled Story")
                    story_id = story_data.get("id", "Invalid ID for Story")

                    story_data = {**story_data, "app": app}
                        
                    app.stories[story_id] = Story(**(story_data or {}))
                    break
                # Else, continue through the next story folder
                else:
                    continue
                    
        except Exception as e:
            print(f"Error loading story {story_title}: {e}. May not be a directory")