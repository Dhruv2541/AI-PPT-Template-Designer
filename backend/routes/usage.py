from flask import Blueprint, jsonify
from services.auth_service import token_required
from services.usage_service import get_or_create_usage

usage_bp = Blueprint('usage', __name__)

@usage_bp.route('/usage', methods=['GET'])
@token_required
def get_usage(current_user):
    """
    Returns the user's current 24-hour API usage counts cleanly formatted.
    """
    usage = get_or_create_usage(current_user.id)
    return jsonify(usage.to_dict()), 200
