"""
tests/test_db_consistency.py
Integration tests for database consistency: cascade deletes, FK integrity,
model relationships, and data roundtrip.
"""
import pytest


class TestCascadeDeletes:
    """Verify cascade deletes work across all model layers."""

    def test_delete_template_cascades_to_slides(self, app, saved_template):
        template_dict, headers = saved_template
        tid = template_dict['id']

        with app.app_context():
            from models import db, Template, Slide
            slide_count = Slide.query.filter_by(template_id=tid).count()
            assert slide_count == 2  # We created 2 slides

            template = Template.query.get(tid)
            db.session.delete(template)
            db.session.commit()

            assert Slide.query.filter_by(template_id=tid).count() == 0

    def test_delete_template_cascades_to_elements(self, app, saved_template):
        template_dict, headers = saved_template
        tid = template_dict['id']

        with app.app_context():
            from models import db, Template, Slide, Element
            slides = Slide.query.filter_by(template_id=tid).all()
            slide_ids = [s.id for s in slides]
            elem_count = Element.query.filter(Element.slide_id.in_(slide_ids)).count()
            assert elem_count >= 3  # title_1, subtitle_1, body_1

            template = Template.query.get(tid)
            db.session.delete(template)
            db.session.commit()

            assert Element.query.filter(Element.slide_id.in_(slide_ids)).count() == 0

    def test_delete_template_cascades_to_animations(self, app, saved_template):
        template_dict, headers = saved_template
        tid = template_dict['id']

        with app.app_context():
            from models import db, Template, Slide, Element, Animation
            slides = Slide.query.filter_by(template_id=tid).all()
            slide_ids = [s.id for s in slides]
            elements = Element.query.filter(Element.slide_id.in_(slide_ids)).all()
            elem_ids = [e.id for e in elements]
            anim_count = Animation.query.filter(Animation.element_id.in_(elem_ids)).count()
            assert anim_count >= 3  # At least one per element + top-level

            template = Template.query.get(tid)
            db.session.delete(template)
            db.session.commit()

            assert Animation.query.filter(Animation.element_id.in_(elem_ids)).count() == 0

    def test_delete_user_cascades_to_templates(self, app, client, sample_template_data):
        with app.app_context():
            from models import db, User, Template

            # Register and save template
            resp = client.post('/auth/register', json={
                'email': 'cascade_user@test.com', 'password': 'pass123'
            })
            token = resp.get_json()['token']
            headers = {'Authorization': f'Bearer {token}', 'Content-Type': 'application/json'}
            client.post('/save-template', json=sample_template_data, headers=headers)

            user = User.query.filter_by(email='cascade_user@test.com').first()
            uid = user.id
            assert Template.query.filter_by(user_id=uid).count() >= 1

            db.session.delete(user)
            db.session.commit()
            assert Template.query.filter_by(user_id=uid).count() == 0


class TestDataRoundtrip:
    """Verify data saved matches data retrieved."""

    def test_template_name_roundtrip(self, client, auth_headers, sample_template_data):
        headers = auth_headers()
        resp = client.post('/save-template', json=sample_template_data, headers=headers)
        tid = resp.get_json()['template']['id']

        resp2 = client.get(f'/template/{tid}', headers=headers)
        assert resp2.get_json()['template']['name'] == 'Test Presentation'

    def test_slide_count_roundtrip(self, client, auth_headers, sample_template_data):
        headers = auth_headers()
        resp = client.post('/save-template', json=sample_template_data, headers=headers)
        tid = resp.get_json()['template']['id']

        resp2 = client.get(f'/template/{tid}', headers=headers)
        assert len(resp2.get_json()['template']['slides']) == 2

    def test_element_content_roundtrip(self, client, auth_headers, sample_template_data):
        headers = auth_headers()
        resp = client.post('/save-template', json=sample_template_data, headers=headers)
        tid = resp.get_json()['template']['id']

        resp2 = client.get(f'/template/{tid}', headers=headers)
        slides = resp2.get_json()['template']['slides']
        title_elem = slides[0]['elements'][0]
        assert title_elem['content'] == 'Hello World'
        assert title_elem['element_id'] == 'title_1'

    def test_animation_data_roundtrip(self, client, auth_headers, sample_template_data):
        headers = auth_headers()
        resp = client.post('/save-template', json=sample_template_data, headers=headers)
        tid = resp.get_json()['template']['id']

        resp2 = client.get(f'/template/{tid}', headers=headers)
        slides = resp2.get_json()['template']['slides']
        title_anims = slides[0]['elements'][0]['animations']
        assert len(title_anims) >= 1
        anim = title_anims[0]
        assert anim['animation_type'] == 'fadeIn'
        assert anim['trigger'] == 'auto'
        assert anim['duration'] == 0.6

    def test_position_data_roundtrip(self, client, auth_headers, sample_template_data):
        headers = auth_headers()
        resp = client.post('/save-template', json=sample_template_data, headers=headers)
        tid = resp.get_json()['template']['id']

        resp2 = client.get(f'/template/{tid}', headers=headers)
        elem = resp2.get_json()['template']['slides'][0]['elements'][0]
        assert abs(elem['x_position'] - 0.5) < 0.01
        assert abs(elem['y_position'] - 0.15) < 0.01


class TestModelRelationships:
    """Verify SQLAlchemy relationship integrity."""

    def test_user_has_templates(self, app, saved_template):
        template_dict, _ = saved_template
        with app.app_context():
            from models import User, Template
            template = Template.query.get(template_dict['id'])
            user = User.query.get(template.user_id)
            assert user.templates.count() >= 1

    def test_template_has_slides(self, app, saved_template):
        template_dict, _ = saved_template
        with app.app_context():
            from models import Template
            template = Template.query.get(template_dict['id'])
            assert template.slides.count() == 2

    def test_slide_has_elements(self, app, saved_template):
        template_dict, _ = saved_template
        with app.app_context():
            from models import Template
            template = Template.query.get(template_dict['id'])
            slide = template.slides.first()
            assert slide.elements.count() >= 1

    def test_element_has_animations(self, app, saved_template):
        template_dict, _ = saved_template
        with app.app_context():
            from models import Template
            template = Template.query.get(template_dict['id'])
            slide = template.slides.first()
            elements = slide.elements.all()
            total_anims = sum(e.animations.count() for e in elements)
            assert total_anims >= 1

    def test_slide_order_preserved(self, app, saved_template):
        template_dict, _ = saved_template
        with app.app_context():
            from models import Template
            template = Template.query.get(template_dict['id'])
            slides = template.slides.all()
            assert slides[0].slide_index == 0
            assert slides[1].slide_index == 1
            assert slides[0].layout_type == 'title'
            assert slides[1].layout_type == 'content'
