"""
app.py
Flask application factory for PPT Template Designer backend.
"""

import os
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
from flask_migrate import Migrate

from extensions import limiter, _rate_limit_key

from config import Config
from models import db
from auth import auth_bp
from routes.templates import templates_bp
from routes.prebuilt_templates import prebuilt_templates_bp
from routes.ai import ai_bp
from routes.export import export_bp
from routes.usage import usage_bp
from services.logging_config import setup_logging


def _validate_env(app):
    """Validate required environment variables on startup."""
    warnings = []

    if not app.config.get('NVIDIA_API_KEY'):
        warnings.append('NVIDIA_API_KEY not set — AI generation will use mock data')

    if app.config.get('SECRET_KEY', '').startswith('dev-secret'):
        warnings.append('SECRET_KEY is using default dev value — change in production')

    if not app.config.get('SUPABASE_URL'):
        warnings.append('SUPABASE_URL not set — files will be stored locally')

    db_uri = app.config.get('SQLALCHEMY_DATABASE_URI', '')
    if 'sqlite' in db_uri:
        warnings.append('DATABASE_URL using SQLite — use PostgreSQL in production')

    for w in warnings:
        app.logger.warning(f'[CONFIG] {w}')

    app.logger.info(f'[STARTUP] Mode: {"DEBUG" if app.debug else "PRODUCTION"}')
    app.logger.info(f'[STARTUP] DB: {db_uri[:40]}...')
    app.logger.info(f'[STARTUP] CORS origin: {app.config.get("FRONTEND_ORIGIN")}')
    app.logger.info(f'[STARTUP] AI key: {"set" if app.config.get("NVIDIA_API_KEY") else "missing (demo mode)"}')


def create_app():
    """Application factory."""
    app = Flask(__name__)
    app.config.from_object(Config)

    # ── Security ──────────────────────────────────────
    # Request size limit (2MB)
    app.config['MAX_CONTENT_LENGTH'] = Config.MAX_CONTENT_LENGTH

    # CORS — restricted to frontend origin
    CORS(app, origins=[Config.FRONTEND_ORIGIN])

    # ── Database ──────────────────────────────────────
    db.init_app(app)
    migrate = Migrate(app, db)

    # ── Rate Limiting ─────────────────────────────────
    limiter.init_app(app)
    # Default limits are set to RATE_LIMIT_DEFAULT if a route applies blanket limits,
    # but we will precisely control individual routes using decorators.

    # ── Logging ───────────────────────────────────────
    setup_logging(app)
    
    @app.after_request
    def log_api_usage(response):
        """Audit log API endpoint metrics to strictly track per-user access"""
        # Skip health checks and static files
        if request.path.startswith('/health') or request.path.startswith('/static'):
            return response
            
        identity = _rate_limit_key()
        app.logger.info(f'[API Usage] {identity} -> {request.method} {request.path} ({response.status_code})')
        return response

    # ── Startup Validation ──────────────────────
    with app.app_context():
        _validate_env(app)

    # ── Blueprints ────────────────────────────────────
    app.register_blueprint(auth_bp)
    app.register_blueprint(templates_bp)
    app.register_blueprint(prebuilt_templates_bp)
    app.register_blueprint(ai_bp)
    app.register_blueprint(export_bp)
    app.register_blueprint(usage_bp)

    # ── Static Frontend Serving ────────────────────────
    # Serve frontend files from ../frontend directory
    frontend_dir = os.path.join(os.path.dirname(__file__), '..', 'frontend')

    @app.route('/')
    def serve_index():
        """Serve the main frontend index.html"""
        return send_from_directory(frontend_dir, 'index.html')

    @app.route('/js/<path:filename>')
    def serve_js(filename):
        """Serve JavaScript files"""
        return send_from_directory(os.path.join(frontend_dir, 'js'), filename)

    @app.route('/Videos/<path:filename>')
    def serve_videos(filename):
        """Serve video files"""
        return send_from_directory(os.path.join(frontend_dir, 'Videos'), filename)

    # ── Health Endpoints ──────────────────────────────
    @app.route('/health', methods=['GET'])
    def health():
        return jsonify({'status': 'ok'}), 200

    @app.route('/health/db', methods=['GET'])
    def health_db():
        try:
            db.session.execute(db.text('SELECT 1'))
            return jsonify({
                'status': 'healthy',
                'database': 'connected'
            }), 200
        except Exception as e:
            return jsonify({
                'status': 'unhealthy',
                'database': 'disconnected',
                'error': str(e)
            }), 503

    # ── Error Handlers ────────────────────────────────
    @app.errorhandler(400)
    def bad_request(e):
        return jsonify({'error': 'Bad request'}), 400

    @app.errorhandler(401)
    def unauthorized(e):
        return jsonify({'error': 'Unauthorized'}), 401

    @app.errorhandler(404)
    def not_found(e):
        return jsonify({'error': 'Not found'}), 404

    @app.errorhandler(413)
    def payload_too_large(e):
        return jsonify({'error': 'Request too large (max 2MB)'}), 413

    @app.errorhandler(429)
    def rate_limit_exceeded(e):
        return jsonify({'error': 'Rate limit exceeded. Try again later.'}), 429

    @app.errorhandler(500)
    def internal_error(e):
        return jsonify({'error': 'Internal server error'}), 500

    return app


# ── Entry Point ───────────────────────────────────────
app = create_app()

if __name__ == '__main__':
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
