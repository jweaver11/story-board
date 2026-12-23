''' 
Default data dict for character data templates 
'''
 
def default_character_template_data() -> list:

    return [
        {
            'name': "Basic Info",
            'fields': {
                'Nickname': "",    
                'Role': "",        # Importance of character in the story. Main, Side, Background, None
                'Tag': "",         # Tag for grouping of characters. Protagonist, Antagonist, Supporting, None
                'Morality': "",    
                'Beliefs': "",
                'Intelligence': "",
                'Age': "",         
                'Nationality': "", 
                'Occupation': "",                 
            }
        },
        {
            'name': "Personality & Psychology",
            'fields': {
                'Summary': "",
                'Goals/Motivations': "",    
                'Temperament': "",
                'Fears': "",
                'Flaws': "",
                'Habits': "",
                'Hobbies': "",
                'Psychological Traits': "",
            }
        },
        {
            'name': "Physical Description",
            'fields': {
                'Build': "",           # Sumarized build of character 
                'Clothing': "",      
                'Sex': "", 
                'Species/Race': "",  
                'Skin Color': "",  
                'Hair Color': "",   
                'Eye Color': "",    
                'Height': "",   
                'Weight': "",   
                'Voice': "",
                'Distinguishing Features': "",  
            }
        },
        {
            'name': "Abilities",
            'fields': {
                'Skills': "",
                'Magic': "",
                'Weaknesses': "",
                'Weapons': "",
                'Armor': "",
                'Items': "",
            }
        },
        {
            'name': "Origin",
            'fields': {
                'Birth Date': "",   
                'Home Town': "",     
                'Education': "",        
                'Trauma': "",
            }
        },
        {
            'name': "Relationships",
            'fields': {
                'Love Interest': "",    
                'Allies': "",
                'Enemies': "",
                'Father': "",   
                'Mother': "",    
                'Siblings': "",
                'Children': "",
                'Ancestors': "",
                'Other': "",
            }
        }
    ]