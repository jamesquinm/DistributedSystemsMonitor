import pytest
import os
from unittest.mock import patch
from app import create_app, db
from app.models import User

@pytest.fixture
def app():
    """Create and configure a new app instance for each test."""
    # Bulletproof way to stop Flask-Admin from crashing Pytest
    with patch('flask_admin.Admin.init_app'), patch('flask_admin.Admin.add_view'):
        app = create_app()
        
        # Use a temporary file DB so data persists across context switches
        app.config.update({
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": "sqlite:///test_database.db",
            "WTF_CSRF_ENABLED": False
        })

        with app.app_context():
            db.create_all()
            
            # Seed test users
            admin = User(username='admin_test', email='admin@test.com', type='Admin')
            user = User(username='user_test', email='user@test.com', type='User')
            db.session.add_all([admin, user])
            db.session.commit()
            
        yield app
        
        # Cleanup the test database file after the test finishes
        with app.app_context():
            db.session.remove()
            db.drop_all()
        if os.path.exists("instance/test_database.db"):
            os.remove("instance/test_database.db")

@pytest.fixture
def client(app):
    """A test client for the app."""
    return app.test_client()
