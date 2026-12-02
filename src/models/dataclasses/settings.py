from models.dataclasses.character_template import default_character_template_data
from models.dataclasses.item_template import default_item_template_data
from models.dataclasses.world_template import default_world_template_data
from models.dataclasses.weapon_template import default_weapon_template_data
from models.dataclasses.armor_template import default_armor_template_data
from models.dataclasses.macguffin_template import default_macguffin_template_data

def create_default_settings():
    return {
                
        'is_first_launch': True,    # If this is the first time the app has been launched or not

        # Settings about the page
        'page': {
            'route': "/",           # Route to our active story
            'is_maximized': True,   # If the page is maximized or not
            'width': int(),          # Last known page width
            'height': int(),          # Last known page height
            'theme_mode': "dark",       # the apps theme mode, dark or light
            'theme_color': "#A0CAFD",   # the color scheme of the app. Defaults to blue
        },

        # Settings about story details
        'story': {
            'tree_view_rail_width': 250,  
            'default_folder_color': "primary",    # Categories thrown in here
            'show_canvas_rail': True,   # If the canvas rail is hidden or not
            'rail_sort_method': "alphabetical",   # Method to sort items in the rail. Defaul lets OS decide, alphabetically, color, creation date
        },
        'character_template': default_character_template_data(),
        'world_template': default_world_template_data(),
        'item_template': default_item_template_data(),
        'weapon_template': default_weapon_template_data(),
        'armor_template': default_armor_template_data(),
        'macguffin_template': default_macguffin_template_data(),

        # Hold our template widgets data
        'templates': {
            'character': default_character_template_data(),
            'world': default_world_template_data(),
            'item': default_item_template_data(),
            'weapon': default_weapon_template_data(),
            'armor': default_armor_template_data(),
            'macguffin': default_macguffin_template_data(),
        },

        # Default settings for the newly created widgets. All have a color, but can have additional settings specific to each widget type.
        'widget_defaults': {
            'google_doc': {
                'color': "primary"
            },
            'manuscript': {
                'color': "primary",
                'export_file_type': ".docx"   # Default export file type for plotlines
            },
            'canvas': {
                'color': "primary",
                'export_file_type': ".png"   # Default export file type for plotlines
            },
            'note': {
                'color': "primary",
                'card_size': "medium"
            },
            'character': {
                'color': "primary"
            },
            'plotline': {
                'color': "primary",
                'show_division_labels': True,  # Whether to show each divisions label or not
                'starting_division_count': 9,    # Default number of divisions for new plotlines
                'plot_point_color': "white",   # Default color for new plot points
                'export_file_type': ".json"   # Default export file type for plotlines
            },
            'canvas_board': {
                'color': "primary",
            },
            'map': {
                'color': "primary",
                'locked': False,   # If the map is in draw mode or not
                'background_image_type': "default",   # Type of background image, can be default, custom, etc.
                'background_color': None,
                'background_image': "map_bg_fantasy_dark.png",   # Default background image for new maps
                'export_file_type': ".json"   # Default export file type for maps
            },
            'world': {
                'color': "primary"
            },
            'item': {
                'color': "primary"
            },
            'plot_chart': {
                'color': "primary",
                'node_color': "white",
                'view_mode': "curved",   # If the plot chart is in spider web view or not
                'export_file_type': ".json"   # Default export file type for plotlines
            },
            'comic_preview': {
                'color': "primary",
                'preview_direction': "vertical",            # Default direction for comic preview, can be vertical or horizontal
                'preview_scale': 2,                         # Scale of the images in the preview, 1 = 1:1, 2 = 2:1, etc. 
            },
            'chart': {
                'color': "primary",
                # Bar chart settings
                'show_labels': True,           
                'rod_shape': "rounded",          
                'rod_width': 30,     
                'rod_spacing': 4,    
                'stack_rods': False,      
                'show_horizontal_grid_lines': True,
                'show_vertical_grid_lines': False,
                # Radar chart settings
                'make_chart_round': True,   # If chart is round or polygon based on nodes
                'tick_count': 2,    # Number of lines between the center and outer edge of the chart
                'show_tick_labels': False,      # Whether to show the labels for each tick line or not
                'rotate_node_titles': True,    # Whether to keep our titles flat and not rotate them with the chart or not
            },
            'connection_map': {
                'color': "primary",
                'view_mode': "curved",   # If the connection map is in straight, zigzag, or curved view
                'export_file_type': ".json"   # Default export file type for plotlines
            },
            'web_view': {
                'color': "primary",
            },
            'kanban': {
                'color': "primary",
            },
            'google_doc': {
                'color': "primary",
            },
            'weapon': {
                'color': "primary",
            },
            'armor': {
                'color': "primary",
            },
            'macguffin': {
                'color': "primary",
            }
        },

        # Paint settings for our canvas drawings to use as default that users can change
        'paint_settings': {
            'color': "#FFFFFF",     # Hex color folowed by opacity
            'stroke_width': 3,          # Size of the strokees
            'style': "stroke",          # style of the strokes. Either stroke or fill
            'stroke_cap': "round",      # Each end of the strokes shape
            'stroke_join': "round",     # How corners between strokes are drawn
            'stroke_miter_limit': 10, 
            'stroke_dash_pattern': None,         # If we should use dashed lines, and the pattern for them
            'anti_alias': True,     # Use anti aliasing for smoother strokes or not
            'blur_image': 0,        # How much blur to apply to the stroke
            'blend_mode': None,     # Any blend mode to apply to the stroke, or None for normal
        },               

        # Other canvas and drawing settings outside of the brushes paint
        'canvas_settings':{
            # Brush vs tool mode settings
            #'capture_ratio': 1,                       # Ratio to capture the canvas. Higher means better quality -> worse performance
            'current_control_mode': "draw",      # Either drawing, (use brush settings), tools (use built in tools), or text
            'current_brush_name': "stroke",      # Name of the currently selected brush, either default or custom. Just used for display purposes
            'current_tool_name': "erase",        # Current tool or shape being used

            
            'use_brush_smoothing': True,         # Uses cv.Path for constistant shapes if true, otherwise use cv.line
            'stroke_smoothing_strength': 1,        # If stroke smoothing is enabled, how strong the smoothing is. 1 = low, 10 = high 0=off
            'saved_brushes': dict(),             # Saved brushes the user has created that we can load
            'saved_colors': list(),              # Saved colors the user has created that we can load [{'name': 'name_val', 'value': 'value']
            'saved_text_settings': dict(),          # Saved text settings the user has created that we can load
            # Other shape settings
            #'use_paint_for_shapes': True,           # If True, shapes are black/white and use default paint settings rather than live brush settings
            'rectangle_border_radius': 0,               # Border radius for rectangle shapes
        },
        'text_settings': {
            'size': 14,
            'weight': "normal",  # Options: None, w100, w200, w300, w400, w500, w600, w700, w800, w900, bold
            'italic': False,
            'decoration': None,  # Options: none, underline, overline, line_through
            'decoration_color': None,
            'decoration_thickness': 1,
            'decoration_style': "solid",    # options: solid, wavy, double, dotted, dashed
            'font_family': None,
            'color': "#FFFFFF",  # Hex color folowed by opacity
            'bgcolor': "#00000000",  # Background color for text shapes
            'shadow': {
                'blur_radius': 0,
                'blur_style': 'normal', # Options: normal, solid, outer, inner
                'color': "#00000000",
                'offset': (0, 0),
                'spread_radius': 0,
            },   # Boxshad values
            'foreground': None, # [list of gradients/color values] (ft.PaintLinearGradient, ft.PaintRadialGradient, ft.PaintGradient ft.PaintSweepGradient)
            'letter_spacing': 0,
            'word_spacing': 0,
            'baseline': "alphabetic",  # How text is rendered - Options: alphabetic or ideographic
        },

        

    }