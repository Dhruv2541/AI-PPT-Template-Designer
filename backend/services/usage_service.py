import logging
from datetime import datetime, timezone, timedelta
from models import db, ApiUsage

logger = logging.getLogger(__name__)

# Configured quotas per 24 hours
QUOTAS = {
    'ai': 10,
    'image': 20,
    'export': 15
}

def get_or_create_usage(user_id):
    """
    Retrieve the ApiUsage record for a user.
    Automatically resets counters to 0 if last_reset_at is older than 24 hours.
    """
    usage = ApiUsage.query.filter_by(user_id=user_id).first()
    
    if not usage:
        usage = ApiUsage(user_id=user_id)
        db.session.add(usage)
        db.session.commit()
        return usage
        
    # Check for 24-hour rollover
    now = datetime.now(timezone.utc)
    # Ensure usage.last_reset_at is offset-aware
    last_reset = usage.last_reset_at
    if last_reset.tzinfo is None:
        last_reset = last_reset.replace(tzinfo=timezone.utc)

    if now - last_reset >= timedelta(hours=24):
        logger.info(f"Resetting 24h API quotas for user_id {user_id}")
        usage.ai_requests_count = 0
        usage.image_requests_count = 0
        usage.export_count = 0
        usage.last_reset_at = now
        db.session.commit()
        
    return usage

def check_user_quota(user_id, usage_type):
    """
    Checks whether a user is within their 24-hour quota allowance.
    :param usage_type: 'ai', 'image', or 'export'
    :return: True if allowed, False if exceeded limit.
    """
    if usage_type not in QUOTAS:
        return False
        
    usage = get_or_create_usage(user_id)
    limit = QUOTAS[usage_type]
    
    if usage_type == 'ai':
        return usage.ai_requests_count < limit
    elif usage_type == 'image':
        return usage.image_requests_count < limit
    elif usage_type == 'export':
        return usage.export_count < limit
        
    return False

def increment_usage(user_id, usage_type):
    """
    Safely increments the usage counter for a specific resource type after a successful generation.
    """
    if usage_type not in QUOTAS:
        return
        
    usage = get_or_create_usage(user_id)
    
    if usage_type == 'ai':
        usage.ai_requests_count += 1
    elif usage_type == 'image':
        usage.image_requests_count += 1
    elif usage_type == 'export':
        usage.export_count += 1
        
    db.session.commit()
