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
            'Intelligence': "",
            'Age': "",         
            'Nationality': "", 
            'Occupation': "",  
            'Personality': "", 
            'Goals': "",       
        },
        'Physical Description': {
            'Build': "",           # Sumarrized build of character 
            'Outfit': "",      
            'Sex': "", 
            'Race': "",  
            'Skin Color': "",  
            'Hair Color': "",   
            'Eye Color': "",    
            'Height': "",   
            'Weight': "",   
            'Voice': "",
            'Distinguishing Features': "",  
        },
        'Family':  {
            'Love Interest': "",    
            'Father': "",   
            'Mother': "",    
            'Siblings': "",
            'Children': "",
            'Ancestors': "",
            'Other': "",
        },   
        'Origin': {     
            'Birth Date': "",   
            'Home Town': "",     
            'Education': "",        
            'Trauma': "",
        },  
        'Notes': {}       # Anything the user wants to add on their own
    }