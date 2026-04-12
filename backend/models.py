"""
models.py
SQLAlchemy database models for the PPT Template Designer.
Tables: users, templates, slides, elements, animations.
"""
from datetime import datetime, timezone
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    templates = db.relationship('Template', backref='owner', lazy='dynamic', cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'email': self.email,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class ApiUsage(db.Model):
    __tablename__ = 'api_usage'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), unique=True, nullable=False, index=True)
    ai_requests_count = db.Column(db.Integer, default=0, nullable=False)
    image_requests_count = db.Column(db.Integer, default=0, nullable=False)
    export_count = db.Column(db.Integer, default=0, nullable=False)
    last_reset_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    user = db.relationship('User', backref=db.backref('api_usage', uselist=False))

    def to_dict(self):
        return {
            'ai_used': self.ai_requests_count,
            'image_used': self.image_requests_count,
            'export_used': self.export_count
        }


class Template(db.Model):
    __tablename__ = 'templates'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    name = db.Column(db.String(255), nullable=False, default='Untitled')
    editor_state_version = db.Column(db.Integer, nullable=False, default=1)  # Schema versioning
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))

    slides = db.relationship('Slide', backref='template', lazy='dynamic',
                             cascade='all, delete-orphan', order_by='Slide.slide_index')

    def to_dict(self, include_slides=False):
        data = {
            'id': self.id,
            'user_id': self.user_id,
            'name': self.name,
            'editor_state_version': self.editor_state_version,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'slides_count': self.slides.count()
        }
        if include_slides:
            data['slides'] = [s.to_dict(include_elements=True) for s in self.slides.all()]
        return data


class Slide(db.Model):
    __tablename__ = 'slides'

    id = db.Column(db.Integer, primary_key=True)
    template_id = db.Column(db.Integer, db.ForeignKey('templates.id'), nullable=False, index=True)
    slide_index = db.Column(db.Integer, nullable=False, default=0)
    layout_type = db.Column(db.String(50), nullable=False, default='title')

    elements = db.relationship('Element', backref='slide', lazy='dynamic',
                               cascade='all, delete-orphan')

    def to_dict(self, include_elements=False):
        data = {
            'id': self.id,
            'template_id': self.template_id,
            'slide_index': self.slide_index,
            'layout_type': self.layout_type
        }
        if include_elements:
            data['elements'] = [e.to_dict(include_animations=True) for e in self.elements.all()]
        return data


class Element(db.Model):
    __tablename__ = 'elements'

    id = db.Column(db.Integer, primary_key=True)
    slide_id = db.Column(db.Integer, db.ForeignKey('slides.id'), nullable=False, index=True)
    element_id = db.Column(db.String(100), nullable=False)  # e.g. "title_1"
    element_type = db.Column(db.String(50), nullable=False)  # e.g. "text", "grid", "image"
    content = db.Column(db.Text, default='')
    x_position = db.Column(db.Float, default=0.0)
    y_position = db.Column(db.Float, default=0.0)
    width = db.Column(db.Float, default=1.0)
    height = db.Column(db.Float, default=1.0)

    animations = db.relationship('Animation', backref='element', lazy='dynamic',
                                 cascade='all, delete-orphan')

    def to_dict(self, include_animations=False):
        data = {
            'id': self.id,
            'slide_id': self.slide_id,
            'element_id': self.element_id,
            'element_type': self.element_type,
            'content': self.content,
            'x_position': self.x_position,
            'y_position': self.y_position,
            'width': self.width,
            'height': self.height
        }
        if include_animations:
            data['animations'] = [a.to_dict() for a in self.animations.all()]
        return data


class Animation(db.Model):
    __tablename__ = 'animations'

    id = db.Column(db.Integer, primary_key=True)
    element_id = db.Column(db.Integer, db.ForeignKey('elements.id'), nullable=False, index=True)
    animation_type = db.Column(db.String(50), nullable=False)  # e.g. "fadeIn", "slideUp"
    trigger = db.Column(db.String(20), nullable=False, default='auto')  # "auto" or "click"
    delay = db.Column(db.Float, default=0.0)
    duration = db.Column(db.Float, default=0.6)

    def to_dict(self):
        return {
            'id': self.id,
            'element_id': self.element_id,
            'animation_type': self.animation_type,
            'trigger': self.trigger,
            'delay': self.delay,
            'duration': self.duration
        }


class PrebuiltTemplate(db.Model):
    __tablename__ = 'prebuilt_templates'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), nullable=False, unique=True, index=True)
    description = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(50), nullable=False, default='business', index=True)
    preview_image_url = db.Column(db.String(512), nullable=True)
    ppt_file_url = db.Column(db.String(512), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'category': self.category,
            'preview_image_url': self.preview_image_url,
            'ppt_file_url': self.ppt_file_url,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
