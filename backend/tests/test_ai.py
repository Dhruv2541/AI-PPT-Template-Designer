"""
tests/test_ai.py
Integration tests for AI generation endpoint.
Uses mock responses since no real API key is available in tests.
"""
import pytest
from unittest.mock import patch, MagicMock


class TestAIGeneration:
    """Test /generate-template API endpoint."""

    def test_ai_requires_auth(self, client):
        resp = client.post('/generate-template', json={'prompt': 'test'})
        assert resp.status_code == 401

    def test_ai_requires_prompt(self, client, auth_headers):
        headers = auth_headers()
        resp = client.post('/generate-template', json={}, headers=headers)
        assert resp.status_code == 400

    def test_ai_empty_prompt_rejected(self, client, auth_headers):
        headers = auth_headers()
        resp = client.post('/generate-template', json={'prompt': ''}, headers=headers)
        assert resp.status_code == 400

    @patch('routes.ai.generate_slide_outline')
    @patch('routes.ai.convert_outline_to_editor_state')
    def test_ai_success_with_mock(self, mock_convert, mock_outline, client, auth_headers):
        """Mock AI service to test full flow."""
        mock_outline.return_value = {
            'title': 'Test Presentation',
            'slides': [
                {'title': 'Slide 1', 'content': ['Point 1', 'Point 2']},
                {'title': 'Slide 2', 'content': ['Point 3']}
            ]
        }
        mock_convert.return_value = {
            'slides': [
                {'type': 'title', 'elements': []},
                {'type': 'content', 'elements': []}
            ]
        }

        headers = auth_headers()
        resp = client.post('/generate-template', json={
            'prompt': 'Create a marketing presentation'
        }, headers=headers)

        assert resp.status_code == 200
        data = resp.get_json()
        assert data['success'] is True
        assert 'editor_state' in data
        assert 'outline' in data

    @patch('routes.ai.generate_slide_outline')
    def test_ai_handles_service_failure(self, mock_outline, client, auth_headers):
        """AI service returns None → 500 error."""
        mock_outline.return_value = None

        headers = auth_headers()
        resp = client.post('/generate-template', json={
            'prompt': 'Create a presentation'
        }, headers=headers)

        assert resp.status_code == 500

    @patch('routes.ai.generate_slide_outline')
    def test_ai_handles_exception(self, mock_outline, client, auth_headers):
        """AI service raises exception → 500 with error message."""
        mock_outline.side_effect = Exception('API timeout')

        headers = auth_headers()
        resp = client.post('/generate-template', json={
            'prompt': 'Create a presentation'
        }, headers=headers)

        assert resp.status_code == 500
        assert 'AI generation failed' in resp.get_json()['error']
