"""
services/pptx_service.py
Build PowerPoint files from template data using python-pptx.
Injects animation XML via animation_xml module.
Includes image compression and robust error handling.
"""
import os
import json
import uuid
import io
from io import BytesIO

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from flask import current_app

from services.animation_xml import inject_animations

# Slide dimensions (16:9 widescreen)
SLIDE_WIDTH = Inches(13.333)
SLIDE_HEIGHT = Inches(7.5)

# Theme colors
THEMES = {
    'modern': {
        'bg': RGBColor(0x1E, 0x1B, 0x4B),
        'title': RGBColor(0xFF, 0xFF, 0xFF),
        'body': RGBColor(0xC7, 0xD2, 0xFE),
        'accent': RGBColor(0x63, 0x66, 0xF1),
    },
    'minimal': {
        'bg': RGBColor(0xFF, 0xFF, 0xFF),
        'title': RGBColor(0x0F, 0x17, 0x2A),
        'body': RGBColor(0x64, 0x74, 0x8B),
        'accent': RGBColor(0x63, 0x66, 0xF1),
    },
    'bold': {
        'bg': RGBColor(0x7F, 0x1D, 0x1D),
        'title': RGBColor(0xFF, 0xFF, 0xFF),
        'body': RGBColor(0xFE, 0xCA, 0xCA),
        'accent': RGBColor(0xEF, 0x44, 0x44),
    },
    'creative': {
        'bg': RGBColor(0x06, 0x5F, 0x46),
        'title': RGBColor(0xFF, 0xFF, 0xFF),
        'body': RGBColor(0xA7, 0xF3, 0xD0),
        'accent': RGBColor(0x10, 0xB9, 0x81),
    },
    'corporate': {
        'bg': RGBColor(0x1F, 0x29, 0x37),
        'title': RGBColor(0xFF, 0xFF, 0xFF),
        'body': RGBColor(0x9C, 0xA3, 0xAF),
        'accent': RGBColor(0x3B, 0x82, 0xF6),
    }
}


def build_pptx(template):
    """
    Build a .pptx file from a Template model instance.
    Returns file path on success or None on failure.
    """
    try:
        prs = Presentation()
        prs.slide_width = SLIDE_WIDTH
        prs.slide_height = SLIDE_HEIGHT

        theme_name = 'modern'
        theme = THEMES.get(theme_name, THEMES['modern'])

        slides = template.slides.order_by('slide_index').all()

        if not slides:
            current_app.logger.warning(f'Template {template.id} has no slides — exporting empty pptx')

        for slide_model in slides:
            slide_layout = prs.slide_layouts[6]  # Blank
            slide = prs.slides.add_slide(slide_layout)

            # Background
            fill = slide.background.fill
            fill.solid()
            fill.fore_color.rgb = theme['bg']

            shape_id_map = {}
            elements = slide_model.elements.all()

            for element in elements:
                try:
                    shape = _add_element(slide, element, theme)
                    if shape:
                        shape_id_map[element.element_id] = shape.shape_id
                except Exception as e:
                    current_app.logger.warning(f'Skipping element {element.element_id}: {e}')
                    continue

            # Collect and validate animations
            slide_animations = []
            for element in elements:
                for anim in element.animations.all():
                    # Validate animation data
                    if not _validate_animation(anim, element.element_id, shape_id_map):
                        continue
                    slide_animations.append({
                        'element_id': element.element_id,
                        'animation_type': anim.animation_type,
                        'trigger': anim.trigger,
                        'start_time': max(0.0, float(anim.delay or 0)),
                        'delay': max(0.0, float(anim.delay or 0)),
                        'duration': max(0.1, float(anim.duration or 0.6))
                    })

            if slide_animations:
                try:
                    inject_animations(slide, slide_animations, shape_id_map)
                except Exception as e:
                    current_app.logger.warning(f'Animation injection failed for slide {slide_model.id}: {e}')

        # Save output
        output_dir = os.path.join(current_app.root_path, 'static', 'exports')
        os.makedirs(output_dir, exist_ok=True)

        filename = f'{_safe_filename(template.name)}_{uuid.uuid4().hex[:8]}.pptx'
        file_path = os.path.join(output_dir, filename)
        prs.save(file_path)

        current_app.logger.info(f'PPTX generated: {filename} ({len(slides)} slides)')
        return file_path

    except Exception as e:
        current_app.logger.error(f'PPTX build error for template {template.id}: {e}')
        return None


def _validate_animation(anim, element_id, shape_id_map):
    """Check animation data is valid before injecting."""
    if element_id not in shape_id_map:
        return False
    if not anim.animation_type:
        return False
    try:
        delay = float(anim.delay or 0)
        duration = float(anim.duration or 0.6)
        if duration <= 0:
            return False
    except (ValueError, TypeError):
        return False
    return True


def _safe_filename(name):
    """Strip unsafe characters from filename."""
    safe = ''.join(c if c.isalnum() or c in '-_ ' else '_' for c in (name or 'template'))
    return safe.strip().replace(' ', '_')[:40]


def _add_element(slide, element, theme):
    """Add an element to a slide based on type and relative position."""
    # Validate coordinates
    x_pos = _clamp(float(element.x_position or 0.5), 0.0, 1.0)
    y_pos = _clamp(float(element.y_position or 0.5), 0.0, 1.0)
    width = _clamp(float(element.width or 0.5), 0.05, 1.0)
    height = _clamp(float(element.height or 0.15), 0.02, 1.0)

    # Convert relative → EMU (anchored at top-left of bounding box)
    left = int((x_pos - width / 2) * int(SLIDE_WIDTH))
    top = int((y_pos - height / 2) * int(SLIDE_HEIGHT))
    w = int(width * int(SLIDE_WIDTH))
    h = int(height * int(SLIDE_HEIGHT))

    # Keep within slide bounds
    left = max(0, min(left, int(SLIDE_WIDTH) - w))
    top = max(0, min(top, int(SLIDE_HEIGHT) - h))

    if element.element_type == 'text':
        return _add_text_element(slide, element, theme, left, top, w, h)
    elif element.element_type == 'grid':
        return _add_grid_element(slide, element, theme, left, top, w, h)
    elif element.element_type == 'image':
        return _add_image_element(slide, element, theme, left, top, w, h)
    return None


def _clamp(val, lo, hi):
    return max(lo, min(val, hi))


def _add_text_element(slide, element, theme, left, top, width, height):
    txBox = slide.shapes.add_textbox(left, top, width, height)
    tf = txBox.text_frame
    tf.word_wrap = True

    content = element.content or ''
    is_title = 'title' in element.element_id.lower() and 'sub' not in element.element_id.lower()

    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    run = p.add_run()
    run.text = content
    run.font.color.rgb = theme['title']
    run.font.size = Pt(36) if is_title else Pt(20)
    run.font.bold = is_title
    return txBox


def _add_grid_element(slide, element, theme, left, top, width, height):
    txBox = slide.shapes.add_textbox(left, top, width, height)
    tf = txBox.text_frame
    tf.word_wrap = True

    content = element.content or ''
    items = []

    try:
        parsed = json.loads(content)
        if isinstance(parsed, list):
            items = parsed
        elif isinstance(parsed, str):
            items = [parsed]
    except (json.JSONDecodeError, TypeError):
        items = [line.strip() for line in content.split('\n') if line.strip()]

    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.LEFT

        if isinstance(item, dict):
            text = f"{item.get('icon', '•')} {item.get('text', '')}"
        else:
            text = f'• {item}'

        run = p.add_run()
        run.text = text
        run.font.color.rgb = theme['body']
        run.font.size = Pt(16)

    return txBox


def _add_image_element(slide, element, theme, left, top, width, height):
    content = element.content or ''

    # Try inserting as a local file
    if os.path.isfile(content):
        try:
            # Compress image before inserting
            compressed = _compress_image(content)
            if compressed:
                pic = slide.shapes.add_picture(compressed, left, top, width, height)
                return pic
        except Exception as e:
            current_app.logger.warning(f'Image insert failed: {e}')

    # Fallback text box
    txBox = slide.shapes.add_textbox(left, top, width, height)
    tf = txBox.text_frame
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    run = p.add_run()
    run.text = f'[Image: {content[:60]}]'
    run.font.color.rgb = theme['body']
    run.font.size = Pt(14)
    return txBox


def _compress_image(path, max_size=(1024, 576), quality=80):
    """
    Compress an image to reduce PPT file size.
    Returns path to compressed temp file, or None.
    """
    try:
        from PIL import Image
        img = Image.open(path)
        img.thumbnail(max_size, Image.LANCZOS)

        # Save to temp file
        base, ext = os.path.splitext(path)
        compressed_path = f'{base}_compressed{ext}'
        img.save(compressed_path, optimize=True, quality=quality)
        return compressed_path
    except ImportError:
        # Pillow not installed — return original
        return path
    except Exception:
        return path
