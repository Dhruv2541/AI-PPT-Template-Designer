"""
routes/export.py
Export route: build .pptx from template and return download URL.
"""
import os

from flask import Blueprint, request, jsonify, current_app

from auth import token_required
from config import Config
from models import Template
from services.pptx_service import build_pptx
from services.storage_service import upload_file
from services.usage_service import check_user_quota, increment_usage
from extensions import limiter

export_bp = Blueprint('export', __name__)


@export_bp.route('/export-ppt', methods=['POST'])
@token_required
@limiter.limit(lambda: current_app.config['RATE_LIMIT_EXPORT'])
def export_ppt(current_user):
    """Export a template as a .pptx file."""
    data = request.get_json()
    if not data or not data.get('template_id'):
        return jsonify({'error': 'template_id is required'}), 400

    if not check_user_quota(current_user.id, 'export'):
        return jsonify({'error': 'Export quota exceeded (15/day). Try again tomorrow.'}), 429

    template_id = data['template_id']
    template = Template.query.filter_by(id=template_id, user_id=current_user.id).first()

    if not template:
        return jsonify({'error': 'Template not found'}), 404

    try:
        # Build the .pptx file
        file_path = build_pptx(template)

        if not file_path:
            return jsonify({'error': 'PPTX generation failed'}), 500

        try:
            # Upload to storage (Supabase required in prod, local fallback in dev)
            download_url = upload_file(file_path, 'exports')
        finally:
            # Clean up temp file in production
            if Config.IS_PRODUCTION and file_path and os.path.exists(file_path):
                os.remove(file_path)

        increment_usage(current_user.id, 'export')

        return jsonify({
            'success': True,
            'download_url': download_url
        }), 200

    except Exception as e:
        current_app.logger.error(f'Export error: {e}')
        return jsonify({'error': 'Export failed'}), 500
