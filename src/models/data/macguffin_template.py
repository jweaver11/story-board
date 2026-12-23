
def default_macguffin_template_data() -> list:

    return [
        {
            'name': "Basic",
            'fields': {
                'Aliases': "",
                'Type': "",
                'Origin': "",
                'Lore': "",
                'Location': "",
            }
        },
        {
            'name': "Physical Description",
            'fields': {
                'Size': "",
                'Color': "",
                'Weight': "",
                'Material': ""
            }
        },
        {
            'name': "Narrative Role",
            'fields': {
                'Plot Function': "",
                'Story Arc': "",
                'Role in Climax': "",
                'What Characters Believe it Does': "",
                'What it Actually Does': "",
                'Stakes if Obtained': "",
                'Consequences if Lost': "",
                'Resolution Options': "",
            }
        },
        {
            'name': "Pursuers and Guardians",
            'fields': {
                'Seeking Factions': "",
                'Motivations': "",
                'Guardians': "",
                'Activation Conditions': ""
            }
        }
    ]