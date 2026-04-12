"""
services/validation.py
Input validation for API endpoints.
"""


def validate_editor_state(data):
    """
    Validate the editor state JSON from the frontend.

    Args:
        data (dict): Editor state payload.

    Returns:
        list: List of error strings, empty if valid.
    """
    errors = []

    if not isinstance(data, dict):
        return ['Data must be a JSON object']

    # Name check
    name = data.get('name', '')
    if name and len(name) > 255:
        errors.append('Template name must be 255 characters or less')

    # Slides check
    slides = data.get('slides', [])
    if not isinstance(slides, list):
        errors.append('slides must be an array')
    elif len(slides) > 50:
        errors.append('Maximum 50 slides allowed')

    for idx, slide in enumerate(slides):
        if not isinstance(slide, dict):
            errors.append(f'Slide {idx} must be an object')
            continue

        elements = slide.get('elements', [])
        if not isinstance(elements, list):
            errors.append(f'Slide {idx} elements must be an array')
        elif len(elements) > 20:
            errors.append(f'Slide {idx} has too many elements (max 20)')

    # Animations check
    animations = data.get('animations', [])
    if not isinstance(animations, list):
        errors.append('animations must be an array')
    elif len(animations) > 200:
        errors.append('Maximum 200 animations allowed')

    return errors


def validate_prompt(prompt):
    """
    Validate an AI generation prompt.

    Args:
        prompt (str): User prompt text.

    Returns:
        list: List of error strings, empty if valid.
    """
    errors = []

    if not prompt or not isinstance(prompt, str):
        errors.append('Prompt must be a non-empty string')
        return errors

    prompt = prompt.strip()

    if len(prompt) < 3:
        errors.append('Prompt must be at least 3 characters')

    if len(prompt) > 1000:
        errors.append('Prompt must be 1000 characters or less')

    return errors


def validate_ai_response(data):
    """
    Validate the AI-generated slide outline JSON.

    Args:
        data (dict): AI response.

    Returns:
        list: List of error strings, empty if valid.
    """
    errors = []

    if not isinstance(data, dict):
        return ['AI response must be a JSON object']

    slides = data.get('slides', [])
    if not isinstance(slides, list) or len(slides) == 0:
        errors.append('AI response must contain a non-empty slides array')
        return errors

    valid_types = {'title', 'bullets', 'image', 'stats', 'comparison'}

    for idx, slide in enumerate(slides):
        if not isinstance(slide, dict):
            errors.append(f'Slide {idx} must be an object')
            continue

        slide_type = slide.get('type', '')
        if slide_type not in valid_types:
            errors.append(f'Slide {idx} has invalid type: {slide_type}')

        if not slide.get('title'):
            errors.append(f'Slide {idx} is missing a title')

    return errors
