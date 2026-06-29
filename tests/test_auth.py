import pytest
from unittest.mock import MagicMock
from app.models import User
from app import db

def test_login_redirect(client):
    """Test that the login route redirects to Google."""
    response = client.get('/login')
    # Should be a 302 Redirect to Google's OAuth portal
    assert response.status_code == 302 

def test_logout(client):
    """Test the logout route redirects to the index."""
    response = client.get('/logout')
    assert response.status_code == 302
    assert '/' in response.headers['Location']

def test_oauth_callback(client, app):
    """Test that a successful Google login creates a standard User."""
    with app.app_context():
        # 1. Create a fake Google OAuth client to bypass real internet requests
        fake_google = MagicMock()
        fake_google.authorize_access_token.return_value = {
            'userinfo': {'email': 'test_student@fsu.edu'}
        }
        
        # 2. Inject the fake client into your app's extensions
        app.extensions['authlib.integrations.flask_client'].google = fake_google
        
        # 3. Simulate Google sending the user back to your callback URL
        response = client.get('/callback')
        
        # 4. Should redirect to the dashboard after logging in
        assert response.status_code == 302
        assert '/dashboard' in response.headers['Location']
        
        # 5. Verify the user was created in the database with the correct role!
        user = User.query.filter_by(email='test_student@fsu.edu').first()
        assert user is not None
        assert user.type == 'User'  # This test will fail if you didn't fix line 24!
