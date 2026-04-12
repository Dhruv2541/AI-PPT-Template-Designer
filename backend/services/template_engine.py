"""
services/template_engine.py
Converts AI-generated slide outline JSON into editor-ready state.
Maps layout types to element structures with IDs, positions, and default animations.
"""


# Default element positions for each layout type
LAYOUT_CONFIGS = {
    'title': {
        'elements': [
            {
                'id_prefix': 'title',
                'type': 'text',
                'x': 0.5, 'y': 0.3,
                'width': 0.8, 'height': 0.15,
                'content_key': 'title'
            },
            {
                'id_prefix': 'subtitle',
                'type': 'text',
                'x': 0.5, 'y': 0.5,
                'width': 0.6, 'height': 0.1,
                'content_key': 'subtitle'
            }
        ],
        'animations': [
            {'element_prefix': 'title', 'animation': 'fadeIn', 'trigger': 'auto', 'delay': 0, 'duration': 0.6},
            {'element_prefix': 'subtitle', 'animation': 'slideUp', 'trigger': 'auto', 'delay': 0.3, 'duration': 0.6}
        ]
    },
    'bullets': {
        'elements': [
            {
                'id_prefix': 'title',
                'type': 'text',
                'x': 0.5, 'y': 0.15,
                'width': 0.8, 'height': 0.1,
                'content_key': 'title'
            },
            {
                'id_prefix': 'content',
                'type': 'grid',
                'x': 0.5, 'y': 0.55,
                'width': 0.8, 'height': 0.5,
                'content_key': 'bullets'
            }
        ],
        'animations': [
            {'element_prefix': 'title', 'animation': 'fadeIn', 'trigger': 'auto', 'delay': 0, 'duration': 0.6},
            {'element_prefix': 'content', 'animation': 'slideUp', 'trigger': 'auto', 'delay': 0.3, 'duration': 0.6}
        ]
    },
    'image': {
        'elements': [
            {
                'id_prefix': 'title',
                'type': 'text',
                'x': 0.5, 'y': 0.1,
                'width': 0.8, 'height': 0.1,
                'content_key': 'title'
            },
            {
                'id_prefix': 'image',
                'type': 'image',
                'x': 0.5, 'y': 0.55,
                'width': 0.7, 'height': 0.6,
                'content_key': 'image_prompt'
            }
        ],
        'animations': [
            {'element_prefix': 'title', 'animation': 'fadeIn', 'trigger': 'auto', 'delay': 0, 'duration': 0.6},
            {'element_prefix': 'image', 'animation': 'scaleIn', 'trigger': 'auto', 'delay': 0.3, 'duration': 0.8}
        ]
    },
    'stats': {
        'elements': [
            {
                'id_prefix': 'title',
                'type': 'text',
                'x': 0.5, 'y': 0.12,
                'width': 0.8, 'height': 0.1,
                'content_key': 'title'
            },
            {
                'id_prefix': 'content',
                'type': 'grid',
                'x': 0.5, 'y': 0.55,
                'width': 0.85, 'height': 0.5,
                'content_key': 'stats'
            }
        ],
        'animations': [
            {'element_prefix': 'title', 'animation': 'fadeIn', 'trigger': 'auto', 'delay': 0, 'duration': 0.6},
            {'element_prefix': 'content', 'animation': 'scaleIn', 'trigger': 'auto', 'delay': 0.2, 'duration': 0.6}
        ]
    },
    'comparison': {
        'elements': [
            {
                'id_prefix': 'title',
                'type': 'text',
                'x': 0.5, 'y': 0.12,
                'width': 0.8, 'height': 0.1,
                'content_key': 'title'
            },
            {
                'id_prefix': 'left',
                'type': 'grid',
                'x': 0.25, 'y': 0.55,
                'width': 0.4, 'height': 0.5,
                'content_key': 'left'
            },
            {
                'id_prefix': 'right',
                'type': 'grid',
                'x': 0.75, 'y': 0.55,
                'width': 0.4, 'height': 0.5,
                'content_key': 'right'
            }
        ],
        'animations': [
            {'element_prefix': 'title', 'animation': 'fadeIn', 'trigger': 'auto', 'delay': 0, 'duration': 0.6},
            {'element_prefix': 'left', 'animation': 'slideUp', 'trigger': 'auto', 'delay': 0.2, 'duration': 0.6},
            {'element_prefix': 'right', 'animation': 'slideUp', 'trigger': 'auto', 'delay': 0.4, 'duration': 0.6}
        ]
    }
}


def convert_outline_to_editor_state(outline):
    """
    Convert an AI-generated outline to a frontend-compatible editorState.

    Args:
        outline (dict): AI-generated outline with theme and slides.

    Returns:
        dict: Editor state with slides, elements, and animations.
    """
    theme = outline.get('theme', 'modern')
    slides_data = outline.get('slides', [])

    slides = []
    all_animations = []

    for idx, slide_data in enumerate(slides_data):
        slide_type = slide_data.get('type', 'title')
        slide_id = f'slide_{idx + 1}'

        layout = LAYOUT_CONFIGS.get(slide_type, LAYOUT_CONFIGS['title'])

        elements = []
        for elem_config in layout['elements']:
            elem_id = f'{elem_config["id_prefix"]}_{idx + 1}'
            content = slide_data.get(elem_config['content_key'], '')

            # Convert list content to string representation
            if isinstance(content, list):
                import json
                content = json.dumps(content)

            elements.append({
                'id': elem_id,
                'type': elem_config['type'],
                'content': content,
                'x': elem_config['x'],
                'y': elem_config['y'],
                'width': elem_config['width'],
                'height': elem_config['height']
            })

        slides.append({
            'id': slide_id,
            'title': slide_data.get('title', f'Slide {idx + 1}'),
            'type': slide_type,
            'elements': elements
        })

        # Build animations for this slide
        for anim_config in layout['animations']:
            elem_id = f'{anim_config["element_prefix"]}_{idx + 1}'
            all_animations.append({
                'element': elem_id,
                'animation': anim_config['animation'],
                'trigger': anim_config['trigger'],
                'delay': anim_config['delay'],
                'duration': anim_config['duration']
            })

    return {
        'template_id': None,
        'theme': theme,
        'slides': slides,
        'animations': all_animations
    }
