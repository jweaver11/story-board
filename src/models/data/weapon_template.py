
def default_weapon_template_data() -> list:

    return [
        {
            'name': "Basic",
            'fields': {
                'Aliases': "",
                'Type': "",
                'Rarity': "",
                'Origin': "",
                'Cost': "",
                'Location': "",
                'Count': "",
                'Restrictions': "",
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
            'name': "Combat Stats",
            'fields': {
                'Attack': "",
                'Defense': "",
                'Speed': "",
                'Range': "",
                'Durability': "",
            }
        },
        {
            'name': "Enchantments",
            'fields': {
                'Offense': "",
                'Defense': "",
                'Utility': "",
                'Passive': "",
                'Elemental Affinity': "",
                'Conditions': "",
                'Drawbacks': "",
                'Duration': "",
                'Cooldown': "",
            }
        }
    ]
