from functools import wraps
from flask import request, jsonify

# Simple token_required decorator (temporary)

def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get("Authorization")

        if not token:
            return jsonify({"error": "Token missing"}), 401

        # You can later verify JWT here
        return f(*args, **kwargs)

    return decorated