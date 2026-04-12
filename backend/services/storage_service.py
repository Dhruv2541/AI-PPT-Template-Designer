"""
services/storage_service.py
File storage abstraction.

Production: Supabase Storage (required).
Development: falls back to local static/ directory.
"""
import os
import uuid
import tempfile
from flask import current_app

from config import Config


def upload_file(file_path, bucket='exports'):
    """
    Upload a file to Supabase Storage.

    In production, Supabase credentials are required — raises RuntimeError if missing.
    In development, falls back to local static/ URL.

    Args:
        file_path (str): Local path of the file to upload.
        bucket (str): Supabase Storage bucket name.

    Returns:
        str: Public URL of the uploaded file.
    """
    supabase_url = current_app.config.get('SUPABASE_URL', '')
    supabase_key = current_app.config.get('SUPABASE_KEY', '')

    if not supabase_url or not supabase_key:
        if Config.IS_PRODUCTION:
            raise RuntimeError(
                'SUPABASE_URL and SUPABASE_KEY are required in production. '
                'Set them in Render environment variables.'
            )
        current_app.logger.warning('Supabase not configured — using local storage (dev only)')
        return _get_local_url(file_path)

    try:
        from supabase import create_client
        supabase = create_client(supabase_url, supabase_key)

        filename = os.path.basename(file_path)
        remote_path = f'{uuid.uuid4().hex}/{filename}'

        with open(file_path, 'rb') as f:
            supabase.storage.from_(bucket).upload(
                remote_path,
                f.read(),
                file_options={'content-type': _get_content_type(filename)}
            )

        public_url = supabase.storage.from_(bucket).get_public_url(remote_path)
        current_app.logger.info(f'Uploaded {file_path} to Supabase bucket "{bucket}": {remote_path}')
        return public_url

    except Exception as e:
        if Config.IS_PRODUCTION:
            current_app.logger.error(f'Supabase upload failed: {e}')
            raise
        current_app.logger.error(f'Supabase upload failed: {e}, falling back to local')
        return _get_local_url(file_path)


def create_temp_file(suffix='', prefix='ppt_'):
    """
    Create a temporary file that is safe for Render's ephemeral FS.

    Returns:
        str: Path to the temporary file.
    """
    fd, path = tempfile.mkstemp(suffix=suffix, prefix=prefix)
    os.close(fd)
    return path


def _get_local_url(file_path):
    """
    Get a locally-served URL for a file in the static directory.
    Used only in development mode.
    """
    static_dir = os.path.join(current_app.root_path, 'static')

    if file_path.startswith(static_dir):
        relative = os.path.relpath(file_path, static_dir)
        return f'/static/{relative.replace(os.sep, "/")}'

    # Copy to static/exports/
    filename = os.path.basename(file_path)
    dest_dir = os.path.join(static_dir, 'exports')
    os.makedirs(dest_dir, exist_ok=True)

    dest_path = os.path.join(dest_dir, filename)
    if file_path != dest_path:
        import shutil
        shutil.copy2(file_path, dest_path)

    return f'/static/exports/{filename}'


def _get_content_type(filename):
    """Get MIME type from filename."""
    ext = filename.rsplit('.', 1)[-1].lower() if '.' in filename else ''
    types = {
        'png': 'image/png',
        'jpg': 'image/jpeg',
        'jpeg': 'image/jpeg',
        'pptx': 'application/vnd.openxmlformats-officedocument.presentationml.presentation',
        'pdf': 'application/pdf'
    }
    return types.get(ext, 'application/octet-stream')
