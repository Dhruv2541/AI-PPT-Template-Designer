"""
services/ai_service.py
OpenRouter GPT-5.2 integration — with retry logic, caching, and strict validation.
"""
import json
import time
import hashlib
from flask import current_app
from openai import OpenAI
from services.validation import validate_ai_response

# Simple in-process LRU cache (prompt hash → outline)
_cache = {}
_CACHE_MAX = 50

SYSTEM_PROMPT = """You are an AI that generates structured JSON for presentation slides.

RULES:
1. Return ONLY valid JSON in this exact format, no markdown, no explanation:

{
  "theme": "string",
  "slides": [
    {
      "type": "title | bullets | image",
      "title": "string",
      "subtitle": "string",
      "bullets": ["string"],
      "image_prompt": "string"
    }
  ]
}

2. Generate 5-8 slides per presentation.
3. Make content professional, engaging, and relevant to the topic.
4. For "image" slides, write a descriptive image_prompt for AI image generation.
5. Theme options: "modern", "minimal", "bold", "creative", "corporate"
"""

MAX_RETRIES = 2
WAIT_TIMEOUT = 30  # seconds


def _get_openai_client():
    api_key = current_app.config.get('NVIDIA_API_KEY', '')
    base_url = current_app.config.get('NVIDIA_BASE_URL')
    
    if not api_key:
        return None
        
    return OpenAI(
        base_url=base_url,
        api_key=api_key
    )


def extract_json_from_response(content):
    """Safely extract JSON block even if model returned reasoning or markdown fences."""
    content = content.strip()
    
    # If wrapped in markdown code blocks, extract it
    if '```json' in content:
        content = content.split('```json')[1]
        if '```' in content:
            content = content.split('```')[0]
    elif '```' in content:
        # Generic code block
        parts = content.split('```')
        if len(parts) >= 3:
            content = parts[1]
            
    # Sometimes DeepSeek returns reasoning inside <think> tags. Find the first '{' and last '}'
    start_idx = content.find('{')
    end_idx = content.rfind('}')
    
    if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
        return content[start_idx:end_idx+1]
        
    return content


def generate_slide_outline(prompt):
    """
    Send a prompt to DeepSeek and get structured slide JSON.
    Retries up to MAX_RETRIES times on failure. Caches results by prompt hash.
    Records response time and success/failure.
    """
    client = _get_openai_client()
    model = current_app.config.get('AI_MODEL')

    if not client:
        current_app.logger.warning('NVIDIA API key not set, returning mock data')
        return _mock_outline(prompt)

    # Check cache first
    cache_key = hashlib.md5(prompt.strip().lower().encode()).hexdigest()
    if cache_key in _cache:
        current_app.logger.info(f'Cache hit for prompt: {prompt[:50]}')
        return _cache[cache_key]

    last_error = None
    
    for attempt in range(1, MAX_RETRIES + 1):
        start_time = time.time()
        try:
            current_app.logger.info(f'DeepSeek generation attempt {attempt}/{MAX_RETRIES} for: {prompt[:50]}')
            
            completion = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.2,
                top_p=0.7,
                max_tokens=8192,
                extra_body={"chat_template_kwargs": {"thinking": True}}
            )
            
            elapsed = time.time() - start_time
            
            if not getattr(completion, "choices", None):
                raise ValueError("API returned no choices object")
                
            raw_content = completion.choices[0].message.content
            
            if not raw_content:
                raise ValueError("API returned empty content")
                
            # Extract and parse JSON
            json_str = extract_json_from_response(raw_content)
            outline = json.loads(json_str)

            # Validate structure
            errors = validate_ai_response(outline)
            if errors:
                raise ValueError(f"Invalid structure: {errors}")

            # Store in cache (evict oldest if full)
            if len(_cache) >= _CACHE_MAX:
                oldest = next(iter(_cache))
                del _cache[oldest]
            _cache[cache_key] = outline

            current_app.logger.info(f'SUCCESS [Time: {elapsed:.2f}s] AI generated {len(outline.get("slides", []))} slides')
            return outline

        except Exception as e:
            elapsed = time.time() - start_time
            last_error = str(e)
            current_app.logger.warning(f'FAILURE [Time: {elapsed:.2f}s] Attempt {attempt} failed: {last_error}')

    current_app.logger.error(f'DeepSeek failed after {MAX_RETRIES} attempts. Fallback used. Last error: {last_error}')
    return _mock_outline(prompt)


def generate_ai_edit(prompt, current_text, command):
    """
    Lightweight AI editing using DeepSeek.
    """
    client = _get_openai_client()
    model = current_app.config.get('AI_MODEL')

    if not client:
        return current_text  # No-op in demo mode

    command_prompts = {
        'improve': f'Improve this text to be more professional and engaging:\n\n{current_text}\n\nReturn only the improved text, no explanation.',
        'shorten': f'Shorten this text to be more concise while keeping the key points:\n\n{current_text}\n\nReturn only the shortened text.',
        'add_bullet': f'Add one more relevant bullet point to this list:\n\n{current_text}\n\nReturn the full list including the new item.',
        'add_example': f'Add a concrete example to this content:\n\n{current_text}\n\nReturn the content with the example added.',
    }

    instruction = command_prompts.get(command, command_prompts['improve'])

    start_time = time.time()
    try:
        completion = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "user", "content": instruction}
            ],
            temperature=0.3,
            max_tokens=500
        )
        elapsed = time.time() - start_time
        result = completion.choices[0].message.content.strip()
        current_app.logger.info(f'SUCCESS [Time: {elapsed:.2f}s] AI edited text (cmd: {command})')
        return result
    except Exception as e:
        elapsed = time.time() - start_time
        current_app.logger.error(f'FAILURE [Time: {elapsed:.2f}s] AI edit error: {e}')
        return current_text  # Safe fallback


def _mock_outline(prompt):
    """Return a rich mock outline for demo/dev mode without API key."""
    return {
        '_is_fallback': True,
        'theme': 'modern',
        'slides': [
            {
                'type': 'title',
                'title': f'{prompt[:50]}' if prompt else 'Your Presentation',
                'subtitle': 'AI-Generated Presentation Template'
            },
            {
                'type': 'bullets',
                'title': 'Key Points',
                'bullets': [
                    'First important insight or finding',
                    'Second critical point to highlight',
                    'Third supporting argument',
                    'Fourth key takeaway'
                ]
            },
            {
                'type': 'image',
                'title': 'Visual Overview',
                'image_prompt': f'professional illustration about {prompt[:30] if prompt else "business"}'
            },
            {
                'type': 'bullets',
                'title': 'Details & Evidence',
                'bullets': [
                    'Supporting data point one',
                    'Supporting data point two',
                    'Supporting data point three'
                ]
            },
            {
                'type': 'bullets',
                'title': 'Next Steps',
                'bullets': [
                    'Immediate action item',
                    'Short-term goal',
                    'Long-term objective'
                ]
            },
            {
                'type': 'title',
                'title': 'Thank You',
                'subtitle': 'Questions & Discussion'
            }
        ]
    }
