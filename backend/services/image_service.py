"""
services/image_service.py
Flux image generation service via NVIDIA AI.

Production: saves to temp file, uploads to Supabase Storage.
Development: saves to static/images/ with optional Supabase upload.
"""
import os
import uuid
import base64
import tempfile
import requests
from flask import current_app

from config import Config
from services.storage_service import upload_file


def generate_image(prompt):
    """
    Generate an image from a text prompt using Flux (NVIDIA API).
    Includes 1 retry sequence using a fallback API key on failure.

    Args:
        prompt (str): Description of the image to generate.

    Returns:
        str: URL of the generated image, or a placeholder on total failure.
    """
    api_url = current_app.config.get('FLUX_API_URL', '')
    
    primary_key = current_app.config.get('FLUX_API_KEY', '')
    fallback_key = current_app.config.get('FLUX_FALLBACK_API_KEY', '')
    
    keys_to_try = [primary_key, fallback_key]
    keys_to_try = [k for k in keys_to_try if k] # Filter out empties
    
    if not keys_to_try:
        current_app.logger.warning('Flux API keys not set, returning placeholder')
        return _placeholder_image(prompt)

    payload = {
        "prompt": prompt,
        "mode": "base",
        "cfg_scale": 3.5,
        "width": 1024,
        "height": 576,  # Used 1024x576 for 16:9 slides instead of square
        "seed": 0,
        "steps": 40  # lowered to 40 for speed while retaining quality
    }
    
    last_error = None
    
    for attempt, api_key in enumerate(keys_to_try, 1):
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Accept": "application/json",
            "Content-Type": "application/json"
        }
        
        try:
            current_app.logger.info(f'Flux API generation attempt {attempt} for: {prompt[:50]}')
            response = requests.post(api_url, headers=headers, json=payload, timeout=60)
            response.raise_for_status()

            result = response.json()
            
            # NVIDIA Flux endpoint returns JSON with 'artifacts' or 'data'[0]['b64_json'].
            # Using standard NVIDIA generic structures:
            image_data = None
            if 'artifacts' in result:
                image_data = result['artifacts'][0]['base64']
            elif 'data' in result and len(result['data']) > 0 and 'b64_json' in result['data'][0]:
                image_data = result['data'][0]['b64_json']
            elif 'image' in result: # Some endpoints use 'image' direct payload
                image_data = result['image']
                
            if not image_data:
                raise ValueError("Could not extract b64_json or base64 string from API response")

            # Save to temp file, then upload
            filename = f'{uuid.uuid4().hex}.png'
            file_path = _save_image(image_data, filename)

            try:
                image_url = upload_file(file_path, 'images')
            finally:
                # Clean up temp file in production
                if Config.IS_PRODUCTION and os.path.exists(file_path):
                    os.remove(file_path)

            current_app.logger.info(f'SUCCESS Image generated: {filename} for prompt: {prompt[:50]}')
            return image_url

        except requests.exceptions.RequestException as e:
            last_error = f'HTTP Request failed: {e}'
            current_app.logger.warning(f'Flux API error on attempt {attempt}: {last_error}')
        except Exception as e:
            last_error = f'Parse/Extrication failed: {e}'
            current_app.logger.warning(f'Flux parsing error on attempt {attempt}: {last_error}')

    current_app.logger.error(f'Flux generation failed completely. Fallback to placeholder. Last error: {last_error}')
    return _placeholder_image(prompt)


def _save_image(base64_data, filename):
    """
    Save base64 image data to a file.

    Production: uses tempfile (ephemeral FS).
    Development: saves to static/images/ for local serving.
    """
    if Config.IS_PRODUCTION:
        fd, file_path = tempfile.mkstemp(suffix=f'_{filename}', prefix='ppt_img_')
        os.close(fd)
        with open(file_path, 'wb') as f:
            f.write(base64.b64decode(base64_data))
        return file_path

    # Dev: save to static/images/
    images_dir = os.path.join(current_app.root_path, 'static', 'images')
    os.makedirs(images_dir, exist_ok=True)

    file_path = os.path.join(images_dir, filename)
    with open(file_path, 'wb') as f:
        f.write(base64.b64decode(base64_data))

    return file_path


def _placeholder_image(prompt):
    """Return a placeholder image URL for fallback."""
    current_app.logger.info(f'Returning placeholder image for: {prompt[:50]}')
    return f'https://placehold.co/1024x576/6366f1/ffffff?text={prompt[:20].replace(" ", "+")}'
