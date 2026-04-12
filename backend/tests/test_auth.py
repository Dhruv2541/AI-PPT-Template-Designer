"""
tests/test_auth.py
Integration tests for authentication flow: register, login, token validation.
"""
import pytest


class TestRegister:
    """Registration endpoint tests."""

    def test_register_success(self, client):
        resp = client.post('/auth/register', json={
            'email': 'new@test.com',
            'password': 'password123'
        })
        assert resp.status_code == 201
        data = resp.get_json()
        assert 'token' in data
        assert data['user']['email'] == 'new@test.com'

    def test_register_duplicate_email(self, client):
        client.post('/auth/register', json={
            'email': 'dup@test.com',
            'password': 'password123'
        })
        resp = client.post('/auth/register', json={
            'email': 'dup@test.com',
            'password': 'password456'
        })
        assert resp.status_code == 409
        assert 'already registered' in resp.get_json()['error']

    def test_register_missing_email(self, client):
        resp = client.post('/auth/register', json={
            'password': 'password123'
        })
        assert resp.status_code == 400

    def test_register_missing_password(self, client):
        resp = client.post('/auth/register', json={
            'email': 'nopass@test.com'
        })
        assert resp.status_code == 400

    def test_register_password_too_short(self, client):
        resp = client.post('/auth/register', json={
            'email': 'short@test.com',
            'password': '12345'
        })
        assert resp.status_code == 400
        assert '6 characters' in resp.get_json()['error']

    def test_register_email_case_insensitive(self, client):
        client.post('/auth/register', json={
            'email': 'CaseTest@example.com',
            'password': 'password123'
        })
        resp = client.post('/auth/register', json={
            'email': 'casetest@example.com',
            'password': 'password456'
        })
        assert resp.status_code == 409


class TestLogin:
    """Login endpoint tests."""

    def test_login_success(self, client, register_user):
        register_user('login@test.com', 'mypass123')
        resp = client.post('/auth/login', json={
            'email': 'login@test.com',
            'password': 'mypass123'
        })
        assert resp.status_code == 200
        data = resp.get_json()
        assert 'token' in data
        assert data['user']['email'] == 'login@test.com'

    def test_login_wrong_password(self, client, register_user):
        register_user('wrong@test.com', 'mypass123')
        resp = client.post('/auth/login', json={
            'email': 'wrong@test.com',
            'password': 'wrongpass'
        })
        assert resp.status_code == 401

    def test_login_nonexistent_user(self, client):
        resp = client.post('/auth/login', json={
            'email': 'ghost@test.com',
            'password': 'whatever'
        })
        assert resp.status_code == 401

    def test_login_missing_fields(self, client):
        resp = client.post('/auth/login', json={'email': ''})
        assert resp.status_code == 400


class TestTokenValidation:
    """Token middleware tests."""

    def test_protected_route_no_token(self, client):
        resp = client.get('/templates')
        assert resp.status_code == 401
        assert 'Token is missing' in resp.get_json()['error']

    def test_protected_route_invalid_token(self, client):
        resp = client.get('/templates', headers={
            'Authorization': 'Bearer invalid.token.here'
        })
        assert resp.status_code == 401

    def test_protected_route_valid_token(self, client, auth_headers):
        headers = auth_headers()
        resp = client.get('/templates', headers=headers)
        assert resp.status_code == 200

    def test_expired_token_rejected(self, client, app):
        """Manually create an expired token and test rejection."""
        import jwt
        from datetime import datetime, timedelta, timezone

        payload = {
            'user_id': 999,
            'exp': datetime.now(timezone.utc) - timedelta(hours=1),
            'iat': datetime.now(timezone.utc) - timedelta(hours=2)
        }
        expired_token = jwt.encode(payload, app.config['SECRET_KEY'], algorithm='HS256')

        resp = client.get('/templates', headers={
            'Authorization': f'Bearer {expired_token}'
        })
        assert resp.status_code == 401
        assert 'expired' in resp.get_json()['error'].lower()
