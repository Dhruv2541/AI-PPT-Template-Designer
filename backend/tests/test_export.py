"""
tests/test_export.py
Integration tests for PPT export: file generation, ownership, and animation injection.
"""
import os
import zipfile
import pytest
from lxml import etree


class TestExportEndpoint:
    """Test /export-ppt API endpoint."""

    def test_export_requires_auth(self, client):
        resp = client.post('/export-ppt', json={'template_id': 1})
        assert resp.status_code == 401

    def test_export_requires_template_id(self, client, auth_headers):
        headers = auth_headers()
        resp = client.post('/export-ppt', json={}, headers=headers)
        assert resp.status_code == 400

    def test_export_nonexistent_template(self, client, auth_headers):
        headers = auth_headers()
        resp = client.post('/export-ppt', json={'template_id': 99999}, headers=headers)
        assert resp.status_code == 404

    def test_export_other_users_template_blocked(self, client, sample_template_data):
        """User B cannot export User A's template."""
        # User A creates template
        resp_a = client.post('/auth/register', json={
            'email': 'exportOwner@test.com', 'password': 'pass123'
        })
        headers_a = {'Authorization': f'Bearer {resp_a.get_json()["token"]}', 'Content-Type': 'application/json'}
        save_resp = client.post('/save-template', json=sample_template_data, headers=headers_a)
        tid = save_resp.get_json()['template']['id']

        # User B tries to export
        resp_b = client.post('/auth/register', json={
            'email': 'exportStealer@test.com', 'password': 'pass123'
        })
        headers_b = {'Authorization': f'Bearer {resp_b.get_json()["token"]}', 'Content-Type': 'application/json'}
        resp = client.post('/export-ppt', json={'template_id': tid}, headers=headers_b)
        assert resp.status_code == 404


class TestPPTXGeneration:
    """Test PPTX file generation correctness."""

    @pytest.fixture
    def build_pptx_fn(self, app):
        with app.app_context():
            from services.pptx_service import build_pptx
            return build_pptx

    def test_build_pptx_creates_file(self, app, saved_template, build_pptx_fn):
        template_dict, _ = saved_template
        with app.app_context():
            from models import Template
            template = Template.query.get(template_dict['id'])
            file_path = build_pptx_fn(template)

            assert file_path is not None
            assert os.path.exists(file_path)
            assert file_path.endswith('.pptx')

            # Clean up
            os.remove(file_path)

    def test_pptx_is_valid_zip(self, app, saved_template, build_pptx_fn):
        """A .pptx is a ZIP file with specific structure."""
        template_dict, _ = saved_template
        with app.app_context():
            from models import Template
            template = Template.query.get(template_dict['id'])
            file_path = build_pptx_fn(template)

            assert zipfile.is_zipfile(file_path)

            with zipfile.ZipFile(file_path, 'r') as z:
                names = z.namelist()
                assert '[Content_Types].xml' in names
                # Should have slides
                slide_files = [n for n in names if 'slide' in n.lower() and n.endswith('.xml')]
                assert len(slide_files) >= 2  # We have 2 slides

            os.remove(file_path)

    def test_pptx_contains_animation_xml(self, app, saved_template, build_pptx_fn):
        """Slides with animations should have p:timing XML."""
        template_dict, _ = saved_template
        with app.app_context():
            from models import Template
            template = Template.query.get(template_dict['id'])
            file_path = build_pptx_fn(template)

            with zipfile.ZipFile(file_path, 'r') as z:
                # Check slide1 for timing XML
                slide_files = sorted([
                    n for n in z.namelist()
                    if n.startswith('ppt/slides/slide') and n.endswith('.xml')
                ])

                found_timing = False
                for sf in slide_files:
                    content = z.read(sf).decode('utf-8')
                    if '<p:timing' in content or ':timing' in content:
                        found_timing = True
                        break

                assert found_timing, 'No animation timing XML found in any slide'

            os.remove(file_path)

    def test_pptx_correct_slide_count(self, app, saved_template, build_pptx_fn):
        """PPTX should have same number of slides as template data."""
        template_dict, _ = saved_template
        with app.app_context():
            from models import Template
            template = Template.query.get(template_dict['id'])
            file_path = build_pptx_fn(template)

            with zipfile.ZipFile(file_path, 'r') as z:
                slide_files = [
                    n for n in z.namelist()
                    if n.startswith('ppt/slides/slide') and n.endswith('.xml')
                ]
                assert len(slide_files) == 2

            os.remove(file_path)
