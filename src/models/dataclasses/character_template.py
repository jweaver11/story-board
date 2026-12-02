''' 
Default data dict for character data templates 
'''
 
def default_character_template_data() -> dict:
    return {
        'Basic Info': { 
            'Nickname': "",    
            'Role': "",        # Importance of character in the story. Main, Side, Background, None
            'Tag': "",         # Tag for grouping of characters. Protagonist, Antagonist, Supporting, None
            'Morality': "",    
            'Beliefs': "",
            'Intelligence': "",
            'Age': "",         
            'Nationality': "", 
            'Occupation': "",                 
        },
        'Personality & Psychology': {
            'Summary': "",
            'Goals/Motivations': "",    
            'Temperament': "",
            'Fears': "",
            'Flaws': "",
            'Habits': "",
            'Hobbies': "",
            'Psychological Traits': "",
        },
        'Physical Description': {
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
        },
        'Abilities': {
            'Skills': "",
            'Magic': "",
            'Weaknesses': "",
            'Weapons': "",
            'Armor': "",
            'Items': "",
        },
        'Origin': {     
            'Birth Date': "",   
            'Home Town': "",     
            'Education': "",        
            'Trauma': "",
        }, 
        'Relationships':  {
            'Love Interest': "",    
            'Allies': "",
            'Enemies': "",
            'Father': "",   
            'Mother': "",    
            'Siblings': "",
            'Children': "",
            'Ancestors': "",
            'Other': "",
        },   
        'Notes': {}       # Anything the user wants to add on their own
    }