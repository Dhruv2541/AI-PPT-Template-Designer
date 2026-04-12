"""
tests/conftest.py
Shared pytest fixtures for integration testing.
Creates an in-memory SQLite test database with fresh schema per session.
"""
import os
import sys
import pytest

# Ensure backend module is importable
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

# Override env BEFORE importing app
os.environ['DATABASE_URL'] = 'sqlite://'  # In-memory
os.environ['SECRET_KEY'] = 'test-secret-key-for-integration-tests'
os.environ['FRONTEND_ORIGIN'] = 'http://localhost:3000'
os.environ['OPENROUTER_API_KEY'] = ''
os.environ['SUPABASE_URL'] = ''
os.environ['SUPABASE_KEY'] = ''


@pytest.fixture(scope='session')
def app():
    """Create Flask app with test config."""
    from app import create_app

    application = create_app()
    application.config.update({
        'TESTING': True,
        'SQLALCHEMY_DATABASE_URI': 'sqlite://',  # In-memory per connection
        'SECRET_KEY': 'test-secret-key-for-integration-tests',
        'RATELIMIT_ENABLED': False,  # Disable rate limits in tests
    })

    yield application


@pytest.fixture(scope='function')
def client(app):
    """Fresh test client and fresh DB schema per test."""
    from models import db

    with app.app_context():
        db.create_all()
        
        with app.test_client() as c:
            yield c
            
        db.session.remove()
        db.drop_all()


@pytest.fixture(scope='function')
def db_session(app):
    """Direct DB session access for assertions."""
    from models import db
    with app.app_context():
        yield db.session


@pytest.fixture
def register_user(client):
    """Register a test user and return (response_data, token)."""
    def _register(email='test@example.com', password='testpass123'):
        resp = client.post('/auth/register', json={
            'email': email,
            'password': password
        })
        data = resp.get_json()
        return data, data.get('token')
    return _register


@pytest.fixture
def auth_headers(register_user):
    """Get Authorization headers for an authenticated user."""
    def _headers(email='test@example.com', password='testpass123'):
        data, token = register_user(email, password)
        return {'Authorization': f'Bearer {token}', 'Content-Type': 'application/json'}
    return _headers


@pytest.fixture
def sample_template_data():
    """Returns valid template payload for saving."""
    return {
        'name': 'Test Presentation',
        'editor_state_version': 1,
        'slides': [
            {
                'type': 'title',
                'elements': [
                    {
                        'id': 'title_1',
                        'type': 'text',
                        'content': 'Hello World',
                        'x': 0.5,
                        'y': 0.15,
                        'width': 0.8,
                        'height': 0.1,
                        'animations': [
                            {
                                'animation': 'fadeIn',
                                'trigger': 'auto',
                                'delay': 0.0,
                                'duration': 0.6
                            }
                        ]
                    },
                    {
                        'id': 'subtitle_1',
                        'type': 'text',
                        'content': 'Subtitle text here',
                        'x': 0.5,
                        'y': 0.35,
                        'width': 0.6,
                        'height': 0.08,
                        'animations': [
                            {
                                'animation': 'slideUp',
                                'trigger': 'auto',
                                'delay': 0.3,
                                'duration': 0.5
                            }
                        ]
                    }
                ]
            },
            {
                'type': 'content',
                'elements': [
                    {
                        'id': 'body_1',
                        'type': 'text',
                        'content': 'Body content for slide 2',
                        'x': 0.5,
                        'y': 0.5,
                        'width': 0.8,
                        'height': 0.4,
                        'animations': [
                            {
                                'animation': 'fadeIn',
                                'trigger': 'auto',
                                'delay': 0.0,
                                'duration': 0.8
                            }
                        ]
                    }
                ]
            }
        ],
        'animations': [
            {
                'element': 'title_1',
                'animation': 'pulse',
                'trigger': 'auto',
                'delay': 1.0,
                'duration': 0.4
            }
        ]
    }


@pytest.fixture
def saved_template(client, auth_headers, sample_template_data):
    """Save a template and return (template_dict, headers)."""
    headers = auth_headers()
    resp = client.post('/save-template', json=sample_template_data, headers=headers)
    data = resp.get_json()
    return data['template'], headers
