"""
services/logging_config.py
Structured logging configuration for the PPT Template Designer backend.

Production (Render): stdout only — Render captures stdout/stderr automatically.
Development: console + rotating file handler.
"""
import os
import sys
import logging
from logging.handlers import RotatingFileHandler

from config import Config


def setup_logging(app):
    """
    Configure structured logging for the Flask app.

    - Production: stdout-only with structured format (Render captures it).
    - Development: console + file logging with rotating handler.
    """
    log_level = logging.DEBUG if app.debug else logging.INFO

    # Formatter
    formatter = logging.Formatter(
        '[%(asctime)s] %(levelname)s in %(module)s: %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # Console / stdout handler (always present)
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(log_level)
    console_handler.setFormatter(formatter)

    app.logger.setLevel(log_level)
    app.logger.addHandler(console_handler)

    # File handler — only in development (Render has ephemeral filesystem)
    if not Config.IS_PRODUCTION:
        log_dir = os.path.join(app.root_path, 'logs')
        os.makedirs(log_dir, exist_ok=True)

        file_handler = RotatingFileHandler(
            os.path.join(log_dir, 'app.log'),
            maxBytes=10 * 1024 * 1024,  # 10MB
            backupCount=5
        )
        file_handler.setLevel(log_level)
        file_handler.setFormatter(formatter)
        app.logger.addHandler(file_handler)

    # Suppress noisy libraries
    logging.getLogger('werkzeug').setLevel(logging.WARNING)
    logging.getLogger('sqlalchemy').setLevel(logging.WARNING)

    env_label = 'PRODUCTION (Render)' if Config.IS_PRODUCTION else 'DEVELOPMENT'
    app.logger.info(f'Logging configured — {env_label}')
