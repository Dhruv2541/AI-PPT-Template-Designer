"""
routes/ai.py
AI routes: generate template, generate image, AI editing commands, predefined template library.
"""
from flask import Blueprint, request, jsonify, current_app

from auth import token_required
from services.ai_service import generate_slide_outline, generate_ai_edit
from services.image_service import generate_image
from services.template_engine import convert_outline_to_editor_state
from services.usage_service import check_user_quota, increment_usage
from services.validation import validate_prompt
from extensions import limiter

ai_bp = Blueprint('ai', __name__)


@ai_bp.route('/generate-template', methods=['POST'])
@token_required
@limiter.limit(lambda: current_app.config['RATE_LIMIT_AI'])
def generate_template(current_user):
    """Generate an AI template from a text prompt."""
    data = request.get_json()
    if not data or not data.get('prompt'):
        return jsonify({'error': 'Prompt is required'}), 400

    if not check_user_quota(current_user.id, 'ai'):
        return jsonify({'error': 'AI text quota exceeded (10/day). Try again tomorrow.'}), 429

    prompt = data['prompt']
    errors = validate_prompt(prompt)
    if errors:
        return jsonify({'error': 'Validation failed', 'details': errors}), 400

    try:
        outline = generate_slide_outline(prompt)

        if not outline:
            return jsonify({'error': 'AI failed to generate outline'}), 500

        is_fallback = outline.pop('_is_fallback', False)
        editor_state = convert_outline_to_editor_state(outline)
        
        increment_usage(current_user.id, 'ai')

        return jsonify({
            'success': True,
            'is_fallback': is_fallback,
            'outline': outline,
            'editor_state': editor_state
        }), 200

    except Exception as e:
        current_app.logger.error(f'AI generation error: {e}')
        return jsonify({'error': 'AI generation failed'}), 500


@ai_bp.route('/generate-image', methods=['POST'])
@token_required
@limiter.limit(lambda: current_app.config['RATE_LIMIT_IMAGE'])
def generate_image_route(current_user):
    """Generate an image from a text prompt using SDXL."""
    data = request.get_json()
    if not data or not data.get('image_prompt'):
        return jsonify({'error': 'image_prompt is required'}), 400

    if not check_user_quota(current_user.id, 'image'):
        return jsonify({'error': 'Image quota exceeded (20/day). Try again tomorrow.'}), 429

    prompt = data['image_prompt']

    try:
        image_url = generate_image(prompt)
        if not image_url:
            return jsonify({'error': 'Image generation failed'}), 500

        is_fallback = 'placehold.co' in image_url
        increment_usage(current_user.id, 'image')

        return jsonify({'success': True, 'image_url': image_url, 'is_fallback': is_fallback}), 200

    except Exception as e:
        current_app.logger.error(f'Image generation error: {e}')
        return jsonify({'error': 'Image generation failed'}), 500


@ai_bp.route('/ai-edit', methods=['POST'])
@token_required
@limiter.limit(lambda: current_app.config['RATE_LIMIT_DEFAULT'])
def ai_edit(current_user):
    """
    AI editing command — lightweight in-editor AI actions.
    Commands: improve, shorten, add_bullet, add_example
    """
    data = request.get_json()
    if not data:
        return jsonify({'error': 'No data provided'}), 400

    command = data.get('command', 'improve')
    current_text = data.get('text', '')
    context = data.get('context', '')

    valid_commands = {'improve', 'shorten', 'add_bullet', 'add_example'}
    if command not in valid_commands:
        return jsonify({'error': f'Invalid command. Must be one of: {", ".join(valid_commands)}'}), 400

    if not current_text:
        return jsonify({'error': 'text is required'}), 400

    try:
        new_text = generate_ai_edit(context, current_text, command)
        return jsonify({
            'success': True,
            'original': current_text,
            'result': new_text,
            'command': command
        }), 200

    except Exception as e:
        current_app.logger.error(f'AI edit error: {e}')
        return jsonify({'error': 'AI edit failed', 'details': str(e)}), 500


@ai_bp.route('/templates/library', methods=['GET'])
@token_required
def get_template_library(current_user):
    """Return the predefined template library for quick start."""
    library = [
        {
            'id': 'business_pitch',
            'name': 'Business Pitch Deck',
            'description': '10-slide investor pitch with problem, solution, market, traction',
            'theme': 'corporate',
            'prompt': 'Startup business pitch deck for investors with problem statement, solution, market opportunity, business model, traction, and team'
        },
        {
            'id': 'marketing',
            'name': 'Marketing Presentation',
            'description': 'Brand campaign overview with strategy, channels, and metrics',
            'theme': 'bold',
            'prompt': 'Marketing strategy presentation with campaign overview, target audience, channels, content plan, and KPIs'
        },
        {
            'id': 'education',
            'name': 'Education Lesson Slides',
            'description': 'Structured lesson with objectives, content, activities, and summary',
            'theme': 'modern',
            'prompt': 'Education lesson slides with learning objectives, key concepts, examples, activities, and summary'
        },
        {
            'id': 'product_launch',
            'name': 'Product Launch',
            'description': 'Product reveal with features, benefits, pricing, and launch plan',
            'theme': 'creative',
            'prompt': 'Product launch presentation with product overview, key features, target users, pricing, competitive analysis, and go-to-market strategy'
        }
    ]
    return jsonify({'library': library}), 200


@ai_bp.route('/templates/library/<template_id>/generate', methods=['POST'])
@token_required
@limiter.limit(lambda: current_app.config['RATE_LIMIT_AI'])
def generate_from_library(current_user, template_id):
    """Generate a predefined template from the library."""
    # Map template_id to prompt
    prompts = {
        'business_pitch': 'Startup business pitch deck for investors with problem statement, solution, market opportunity, business model, traction, and team',
        'marketing': 'Marketing strategy presentation with campaign overview, target audience, channels, content plan, and KPIs',
        'education': 'Education lesson slides with learning objectives, key concepts, examples, activities, and summary',
        'product_launch': 'Product launch presentation with product overview, key features, target users, pricing, competitive analysis, and go-to-market strategy',
    }

    prompt = prompts.get(template_id)
    if not prompt:
        return jsonify({'error': 'Unknown template ID'}), 404

    try:
        outline = generate_slide_outline(prompt)
        if not outline:
            return jsonify({'error': 'Generation failed'}), 500

        editor_state = convert_outline_to_editor_state(outline)
        return jsonify({
            'success': True,
            'template_id': template_id,
            'editor_state': editor_state
        }), 200

    except Exception as e:
        current_app.logger.error(f'Library template generation error: {e}')
        return jsonify({'error': 'Generation failed', 'details': str(e)}), 500
