''' Loads our settings and contexts from JSON files '''
import os
import json
from contexts.constants import SETTINGS_FILE_PATH
from dataclasses import dataclass

def check_file(file_path: str):
    ''' Checks if a file exists, and creates it with default data if it doesn't '''
    if not os.path.exists(file_path):
        os.makedirs(os.path.dirname(file_path), exist_ok=True)  # Ensure directory exists
        with open(file_path, "w", encoding='utf-8') as f:
            json.dump({}, f)
        return False

def load_settings() -> dict:
    ''' Loads our settings from a JSON file into our rendered settings control. If none exist, creates default settings '''
    from contexts.settings import Settings
    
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