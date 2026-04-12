"""
tests/test_templates.py
Integration tests for template CRUD: save, load, list, delete, ownership isolation.
"""
import pytest


class TestSaveTemplate:
    """Save template endpoint tests."""

    def test_save_new_template(self, client, auth_headers, sample_template_data):
        headers = auth_headers()
        resp = client.post('/save-template', json=sample_template_data, headers=headers)
        assert resp.status_code == 200
        data = resp.get_json()
        assert data['success'] is True
        assert data['template']['name'] == 'Test Presentation'
        assert data['template']['id'] is not None

    def test_save_creates_slides(self, client, auth_headers, sample_template_data):
        headers = auth_headers()
        resp = client.post('/save-template', json=sample_template_data, headers=headers)
        data = resp.get_json()
        template = data['template']
        assert len(template['slides']) == 2
        assert template['slides'][0]['layout_type'] == 'title'
        assert template['slides'][1]['layout_type'] == 'content'

    def test_save_creates_elements(self, client, auth_headers, sample_template_data):
        headers = auth_headers()
        resp = client.post('/save-template', json=sample_template_data, headers=headers)
        data = resp.get_json()
        slide0 = data['template']['slides'][0]
        assert len(slide0['elements']) == 2
        assert slide0['elements'][0]['element_id'] == 'title_1'
        assert slide0['elements'][0]['content'] == 'Hello World'

    def test_save_creates_animations(self, client, auth_headers, sample_template_data):
        headers = auth_headers()
        resp = client.post('/save-template', json=sample_template_data, headers=headers)
        data = resp.get_json()
        elements = data['template']['slides'][0]['elements']
        # title_1 should have embedded animation + top-level pulse
        title_anims = elements[0]['animations']
        assert len(title_anims) >= 1
        assert title_anims[0]['animation_type'] == 'fadeIn'

    def test_update_existing_template(self, client, auth_headers, sample_template_data):
        headers = auth_headers()
        # Create
        resp1 = client.post('/save-template', json=sample_template_data, headers=headers)
        tid = resp1.get_json()['template']['id']
        # Update
        updated = dict(sample_template_data)
        updated['template_id'] = tid
        updated['name'] = 'Updated Name'
        resp2 = client.post('/save-template', json=updated, headers=headers)
        assert resp2.status_code == 200
        assert resp2.get_json()['template']['name'] == 'Updated Name'

    def test_save_no_data(self, client, auth_headers):
        headers = auth_headers()
        resp = client.post('/save-template', json=None, headers=headers,
                          content_type='application/json')
        assert resp.status_code == 400

    def test_save_requires_auth(self, client, sample_template_data):
        resp = client.post('/save-template', json=sample_template_data)
        assert resp.status_code == 401


class TestLoadTemplate:
    """Get template endpoint tests."""

    def test_get_template_by_id(self, client, saved_template):
        template, headers = saved_template
        resp = client.get(f'/template/{template["id"]}', headers=headers)
        assert resp.status_code == 200
        data = resp.get_json()
        assert data['template']['id'] == template['id']
        assert len(data['template']['slides']) == 2

    def test_get_nonexistent_template(self, client, auth_headers):
        headers = auth_headers()
        resp = client.get('/template/99999', headers=headers)
        assert resp.status_code == 404

    def test_list_templates(self, client, auth_headers, sample_template_data):
        headers = auth_headers()
        # Save two templates
        client.post('/save-template', json=sample_template_data, headers=headers)
        data2 = dict(sample_template_data)
        data2['name'] = 'Second Template'
        client.post('/save-template', json=data2, headers=headers)

        resp = client.get('/templates', headers=headers)
        assert resp.status_code == 200
        templates = resp.get_json()['templates']
        assert len(templates) == 2


class TestDeleteTemplate:
    """Delete template endpoint tests."""

    def test_delete_template(self, client, saved_template):
        template, headers = saved_template
        resp = client.delete(f'/template/{template["id"]}', headers=headers)
        assert resp.status_code == 200
        assert resp.get_json()['success'] is True

        # Verify it's gone
        resp2 = client.get(f'/template/{template["id"]}', headers=headers)
        assert resp2.status_code == 404

    def test_delete_nonexistent(self, client, auth_headers):
        headers = auth_headers()
        resp = client.delete('/template/99999', headers=headers)
        assert resp.status_code == 404


class TestOwnershipIsolation:
    """Multi-user isolation tests."""

    def test_user_cannot_see_other_users_templates(self, client, sample_template_data):
        # User A
        resp_a = client.post('/auth/register', json={
            'email': 'userA@test.com', 'password': 'pass123'
        })
        token_a = resp_a.get_json()['token']
        headers_a = {'Authorization': f'Bearer {token_a}', 'Content-Type': 'application/json'}

        # User B
        resp_b = client.post('/auth/register', json={
            'email': 'userB@test.com', 'password': 'pass123'
        })
        token_b = resp_b.get_json()['token']
        headers_b = {'Authorization': f'Bearer {token_b}', 'Content-Type': 'application/json'}

        # A saves a template
        client.post('/save-template', json=sample_template_data, headers=headers_a)

        # B list should be empty
        resp = client.get('/templates', headers=headers_b)
        assert len(resp.get_json()['templates']) == 0

    def test_user_cannot_access_other_users_template(self, client, sample_template_data):
        # User A saves template
        resp_a = client.post('/auth/register', json={
            'email': 'ownerA@test.com', 'password': 'pass123'
        })
        token_a = resp_a.get_json()['token']
        headers_a = {'Authorization': f'Bearer {token_a}', 'Content-Type': 'application/json'}
        save_resp = client.post('/save-template', json=sample_template_data, headers=headers_a)
        tid = save_resp.get_json()['template']['id']

        # User B tries to access it
        resp_b = client.post('/auth/register', json={
            'email': 'intruderB@test.com', 'password': 'pass123'
        })
        token_b = resp_b.get_json()['token']
        headers_b = {'Authorization': f'Bearer {token_b}', 'Content-Type': 'application/json'}

        resp = client.get(f'/template/{tid}', headers=headers_b)
        assert resp.status_code == 404  # Not found (not forbidden - security by obscurity)

    def test_user_cannot_delete_other_users_template(self, client, sample_template_data):
        # User A saves template
        resp_a = client.post('/auth/register', json={
            'email': 'delOwner@test.com', 'password': 'pass123'
        })
        headers_a = {'Authorization': f'Bearer {resp_a.get_json()["token"]}', 'Content-Type': 'application/json'}
        save_resp = client.post('/save-template', json=sample_template_data, headers=headers_a)
        tid = save_resp.get_json()['template']['id']

        # User B tries to delete
        resp_b = client.post('/auth/register', json={
            'email': 'delIntruder@test.com', 'password': 'pass123'
        })
        headers_b = {'Authorization': f'Bearer {resp_b.get_json()["token"]}', 'Content-Type': 'application/json'}

        resp = client.delete(f'/template/{tid}', headers=headers_b)
        assert resp.status_code == 404

        # Verify template still exists for owner
        resp_check = client.get(f'/template/{tid}', headers=headers_a)
        assert resp_check.status_code == 200


class TestConcurrency:
    """Optimistic concurrency control tests."""

    def test_version_conflict_rejected(self, client, auth_headers, sample_template_data):
        headers = auth_headers()
        # Save version 1
        resp1 = client.post('/save-template', json=sample_template_data, headers=headers)
        tid = resp1.get_json()['template']['id']
        ver = resp1.get_json()['template']['editor_state_version']

        # Simulate stale write (expected_version doesn't match)
        stale = dict(sample_template_data)
        stale['template_id'] = tid
        stale['expected_version'] = ver + 100  # Wrong version
        stale['editor_state_version'] = ver + 1

        resp2 = client.post('/save-template', json=stale, headers=headers)
        assert resp2.status_code == 409
        assert 'CONFLICT' in resp2.get_json().get('code', '')
