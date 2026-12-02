''' 
Default data dict for world data templates 
'''

def default_world_template_data() -> dict:
    return  {
        'Basic': {
            'Aliases': "",
            'Type': "",
            'Origin': "",
            'Lore': "",
            'History': "",
            'Era': ""
        },
        'Locations & States': {},
        'Species & Races': {},
        'Magic & Technology': {
            'Magic': "",
            'Rules': "",
            'Technology': "",
            'Limits': "",
            'Other': "",
        },
        'Cosmography': {
            'Size': "",
            'Climate': "",
            'Astronomy': "",
            'Geography': "",
            'Topography': "",
            'Nature': ""
        },
        'Cultures': {
            'Societies': "",
            'Languages': "",
            'Religions': "",
            'Traditions': "",
            'Customs': "",
            'Arts': "",
            'Cuisine': "",
        },
        'Economy': {
            'Currency': "",
            'Trade': "",
            'Goods': "",
            'Resources': "",
            'Services': "",
        },
        'Notes': {},
    }