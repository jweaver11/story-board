''' 
Default data dict for world data templates 
'''

def default_world_template_data() -> list:

    return [
        {
            'name': "Basic",
            'fields': {
                'Aliases': "",
                'Type': "",
                'Origin': "",
                'Lore': "",
                'History': "",
                'Era': ""
            }
        },
        {
            'name': "Locations & States",
            'fields': {}
        },
        {
            'name': "Species & Races",
            'fields': {}
        },
        {
            'name': "Magic & Technology",
            'fields': {
                'Magic': "",
                'Rules': "",
                'Technology': "",
                'Limits': "",
                'Other': "",
            }
        },
        {
            'name': "Cosmography",
            'fields': {
                'Size': "",
                'Climate': "",
                'Astronomy': "",
                'Geography': "",
                'Topography': "",
                'Nature': ""
            }
        },
        {
            'name': "Cultures",
            'fields': {
                'Societies': "",
                'Languages': "",
                'Religions': "",
                'Traditions': "",
                'Customs': "",
                'Arts': "",
                'Cuisine': "",
            }
        },
        {
            'name': "Economy",
            'fields': {
                'Currency': "",
                'Trade': "",
                'Goods': "",
                'Resources': "",
                'Services': "",
            }
        }
    ]