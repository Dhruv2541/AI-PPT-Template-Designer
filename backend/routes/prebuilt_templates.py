"""
routes/prebuilt_templates.py
Prebuilt template endpoints: list, get, download.
Templates are available to all users (no auth required for fetching).
"""
from flask import Blueprint, jsonify, request, current_app

from models import db, PrebuiltTemplate

prebuilt_templates_bp = Blueprint('prebuilt_templates', __name__)

VALID_CATEGORIES = {'business', 'marketing', 'education'}


@prebuilt_templates_bp.route('/prebuilt-templates', methods=['GET'])
def list_prebuilt_templates():
    """
    Get all available prebuilt templates.
    Public endpoint - no authentication required.

    Query params:
        category (str, optional): Filter by category (business, marketing, education)

    Returns:
        JSON array of prebuilt templates with metadata
    """
    try:
        query = PrebuiltTemplate.query

        # Category filtering
        category = request.args.get('category', '').strip().lower()
        if category and category in VALID_CATEGORIES:
            query = query.filter_by(category=category)

        templates = query.order_by(PrebuiltTemplate.created_at.desc()).all()

        return jsonify({
            'success': True,
            'templates': [t.to_dict() for t in templates],
            'count': len(templates),
            'categories': list(VALID_CATEGORIES)
        }), 200

    except Exception as e:
        current_app.logger.error(f'[Prebuilt Templates] list failed: {e}')
        return jsonify({
            'success': False,
            'error': 'Failed to fetch prebuilt templates'
        }), 500


@prebuilt_templates_bp.route('/prebuilt-templates/<int:template_id>', methods=['GET'])
def get_prebuilt_template(template_id):
    """
    Get a specific prebuilt template by ID.
    Public endpoint - no authentication required.

    Args:
        template_id (int): ID of the template

    Returns:
        JSON object with template details and download URL
    """
    try:
        template = PrebuiltTemplate.query.get(template_id)

        if not template:
            return jsonify({
                'success': False,
                'error': 'Template not found'
            }), 404

        return jsonify({
            'success': True,
            'template': template.to_dict()
        }), 200

    except Exception as e:
        current_app.logger.error(f'[Prebuilt Templates] get failed: {e}')
        return jsonify({
            'success': False,
            'error': 'Failed to fetch template'
        }), 500


@prebuilt_templates_bp.route('/download-template/<int:template_id>', methods=['GET'])
def download_template(template_id):
    """
    Download/access a prebuilt template file.
    Returns the PPT file URL stored in Supabase Storage.
    Public endpoint - no authentication required.

    Args:
        template_id (int): ID of the template to download

    Returns:
        JSON with download URL or redirect to file
    """
    try:
        template = PrebuiltTemplate.query.get(template_id)

        if not template:
            return jsonify({
                'success': False,
                'error': 'Template not found'
            }), 404

        if not template.ppt_file_url:
            return jsonify({
                'success': False,
                'error': 'Template file not available'
            }), 404

        # Log the download
        current_app.logger.info(
            f'[Prebuilt Templates] Downloaded: {template.name} (ID: {template_id})'
        )

        # Return the download URL
        return jsonify({
            'success': True,
            'template_id': template_id,
            'template_name': template.name,
            'download_url': template.ppt_file_url,
            'file_type': 'application/vnd.openxmlformats-officedocument.presentationml.presentation'
        }), 200

    except Exception as e:
        current_app.logger.error(f'[Prebuilt Templates] download failed: {e}')
        return jsonify({
            'success': False,
            'error': 'Failed to download template'
        }), 500
