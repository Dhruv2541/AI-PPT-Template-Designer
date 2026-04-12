"""
config.py
Central configuration loader for the PPT Template Designer backend.
Loads settings from .env file.
"""
import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    # Environment detection (Render sets RENDER=true automatically)
    IS_PRODUCTION = os.getenv('RENDER', '') == 'true'

    # Database — Render provides postgres:// but SQLAlchemy needs postgresql://
    _db_url = os.getenv('DATABASE_URL', 'sqlite:///ppt_designer.db')
    if _db_url.startswith('postgres://'):
        _db_url = _db_url.replace('postgres://', 'postgresql://', 1)
    SQLALCHEMY_DATABASE_URI = _db_url
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Security
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    MAX_CONTENT_LENGTH = 2 * 1024 * 1024  # 2MB request size limit

    # JWT
    JWT_EXPIRATION_HOURS = 24

    # CORS
    FRONTEND_ORIGIN = os.getenv('FRONTEND_ORIGIN', 'http://localhost:3000')

    # NVIDIA DeepSeek AI Integration
    NVIDIA_API_KEY = os.getenv('NVIDIA_API_KEY', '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')
    NVIDIA_BASE_URL = 'https://integrate.api.nvidia.com/v1'
    AI_MODEL = 'deepseek-ai/deepseek-v3.1'

    # NVIDIA Flux Image Generation
    FLUX_API_KEY = os.getenv('FLUX_API_KEY', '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')
    FLUX_FALLBACK_API_KEY = os.getenv('FLUX_FALLBACK_API_KEY', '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')
    FLUX_API_URL = os.getenv('FLUX_API_URL', 'https://ai.api.nvidia.com/v1/genai/black-forest-labs/flux.1-dev')

    # Supabase Storage
    SUPABASE_URL = os.getenv('SUPABASE_URL', '')
    SUPABASE_KEY = os.getenv('SUPABASE_KEY', '')
    SUPABASE_BUCKET_IMAGES = 'images'
    SUPABASE_BUCKET_EXPORTS = 'exports'
    SUPABASE_BUCKET_TEMPLATES = 'ppt-templates'

    # Rate Limiting
    RATE_LIMIT_AI = '10/hour'
    RATE_LIMIT_IMAGE = '20/hour'
    RATE_LIMIT_EXPORT = '15/hour'
    RATE_LIMIT_DEFAULT = '100/hour'
