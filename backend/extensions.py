"""
extensions.py
Flask extensions registry to avoid circular imports.
"""
from flask import request, current_app
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

def _rate_limit_key():
    """Rate limit by user_id (from JWT) if authenticated, else by IP."""
    auth_header = request.headers.get('Authorization', '')
    if auth_header.startswith('Bearer '):
        try:
            import jwt as _jwt
            token = auth_header.split(' ')[1]
            payload = _jwt.decode(token, current_app.config['SECRET_KEY'], algorithms=['HS256'])
            return f'user:{payload["user_id"]}'
        except Exception:
            pass
    return f'ip:{get_remote_address()}'

limiter = Limiter(
    key_func=_rate_limit_key,
    storage_uri='memory://'
)
