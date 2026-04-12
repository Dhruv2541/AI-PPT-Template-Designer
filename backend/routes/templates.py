"""
routes/templates.py
Template CRUD: save, list, get, delete.
All operations enforce user ownership for multi-user data isolation.
"""
import json
from flask import Blueprint, request, jsonify, current_app

from models import db, Template, Slide, Element, Animation
from auth import token_required
from services.validation import validate_editor_state

templates_bp = Blueprint('templates', __name__)


@templates_bp.route('/save-template', methods=['POST'])
@token_required
def save_template(current_user):
    """
    Save or update a template from the frontend editorState.
    Uses SELECT FOR UPDATE to prevent concurrent writes to the same template.
    """
    data = request.get_json()
    if not data:
        return jsonify({'error': 'No data provided'}), 400

    # Validate input
    errors = validate_editor_state(data)
    if errors:
        return jsonify({'error': 'Validation failed', 'details': errors}), 400

    template_id = data.get('template_id')
    template_name = data.get('name', 'Untitled')
    state_version = int(data.get('editor_state_version', 1))

    try:
        # Update existing or create new
        if template_id:
            # Lock the row for concurrent write safety
            template = Template.query.filter_by(
                id=template_id, user_id=current_user.id
            ).with_for_update().first()

            if not template:
                return jsonify({'error': 'Template not found'}), 404

            # Optimistic concurrency check
            client_version = data.get('expected_version')
            if client_version is not None:
                if template.editor_state_version != int(client_version):
                    return jsonify({
                        'error': 'Template was modified by another session',
                        'code': 'CONFLICT',
                        'server_version': template.editor_state_version
                    }), 409

            template.name = template_name
            template.editor_state_version = state_version

            # Delete old slides (cascade deletes elements & animations)
            Slide.query.filter_by(template_id=template.id).delete()
        else:
            template = Template(
                user_id=current_user.id,
                name=template_name,
                editor_state_version=state_version
            )
            db.session.add(template)
            db.session.flush()  # Get the template ID

        # Insert slides
        slides_data = data.get('slides', [])
        for idx, slide_data in enumerate(slides_data):
            slide = Slide(
                template_id=template.id,
                slide_index=idx,
                layout_type=slide_data.get('type', slide_data.get('layout_type', 'title'))
            )
            db.session.add(slide)
            db.session.flush()

            # Insert elements
            elements_data = slide_data.get('elements', [])
            for elem_data in elements_data:
                content = elem_data.get('content', '')
                if isinstance(content, (dict, list)):
                    content = json.dumps(content)

                element = Element(
                    slide_id=slide.id,
                    element_id=elem_data.get('id', elem_data.get('element_id', '')),
                    element_type=elem_data.get('type', elem_data.get('element_type', 'text')),
                    content=content,
                    x_position=float(elem_data.get('x', elem_data.get('x_position', 0))),
                    y_position=float(elem_data.get('y', elem_data.get('y_position', 0))),
                    width=float(elem_data.get('width', 1.0)),
                    height=float(elem_data.get('height', 1.0))
                )
                db.session.add(element)
                db.session.flush()

                # Insert animations for this element
                animations_data = elem_data.get('animations', [])
                for anim_data in animations_data:
                    animation = Animation(
                        element_id=element.id,
                        animation_type=anim_data.get('animation', anim_data.get('animation_type', 'fadeIn')),
                        trigger=anim_data.get('trigger', 'auto'),
                        delay=float(anim_data.get('delay', 0)),
                        duration=float(anim_data.get('duration', 0.6))
                    )
                    db.session.add(animation)

        # Handle top-level animations array (from editorState)
        # Scoped to this template's elements only (prevents IDOR)
        top_animations = data.get('animations', [])
        for anim_data in top_animations:
            target_element_id = anim_data.get('element', '')
            # Only match elements belonging to THIS template (ownership enforced)
            element = Element.query.join(Slide).filter(
                Slide.template_id == template.id,
                Element.element_id == target_element_id
            ).first()
            if element:
                animation = Animation(
                    element_id=element.id,
                    animation_type=anim_data.get('animation', 'fadeIn'),
                    trigger=anim_data.get('trigger', 'auto'),
                    delay=float(anim_data.get('delay', 0)),
                    duration=float(anim_data.get('duration', 0.6))
                )
                db.session.add(animation)

        db.session.commit()

        return jsonify({
            'success': True,
            'template': template.to_dict(include_slides=True)
        }), 200

    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f'[Templates] Save error: {e}')
        return jsonify({'error': 'Failed to save template'}), 500


@templates_bp.route('/templates', methods=['GET'])
@token_required
def list_templates(current_user):
    """List all templates belonging to the current user."""
    templates = Template.query.filter_by(user_id=current_user.id)\
        .order_by(Template.updated_at.desc()).all()

    return jsonify({
        'templates': [t.to_dict() for t in templates]
    }), 200


@templates_bp.route('/template/<int:template_id>', methods=['GET'])
@token_required
def get_template(current_user, template_id):
    """Get a full template with all slides, elements, and animations."""
    template = Template.query.filter_by(id=template_id, user_id=current_user.id).first()

    if not template:
        return jsonify({'error': 'Template not found'}), 404

    return jsonify({
        'template': template.to_dict(include_slides=True)
    }), 200


@templates_bp.route('/template/<int:template_id>', methods=['DELETE'])
@token_required
def delete_template(current_user, template_id):
    """Delete a template. Only the owner can delete their template."""
    template = Template.query.filter_by(id=template_id, user_id=current_user.id).first()

    if not template:
        return jsonify({'error': 'Template not found'}), 404

    try:
        db.session.delete(template)  # Cascade deletes slides, elements, animations
        db.session.commit()

        current_app.logger.info(
            f'[Templates] Deleted template {template_id} by user {current_user.id}'
        )

        return jsonify({
            'success': True,
            'message': 'Template deleted'
        }), 200

    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f'[Templates] Delete error: {e}')
        return jsonify({'error': 'Failed to delete template'}), 500
