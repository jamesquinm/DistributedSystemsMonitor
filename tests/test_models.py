from app.models import User, MetricLogs
from datetime import datetime

def test_user_creation(app):
    """Test that the OAuth User model creates correctly without a password."""
    with app.app_context():
        user = User.query.filter_by(email='admin@test.com').first()
        assert user.username == 'admin_test'
        assert user.type == 'Admin'
        assert user.is_authenticated is True  # UserMixin property

def test_metric_log_creation(app):
    """Test that missing Netdata metrics safely store as null/None."""
    with app.app_context():
        from app import db
        log = MetricLogs(machine_ip='100.64.0.1', timestamp=datetime.utcnow(), cpu_user=15.5)
        db.session.add(log)
        db.session.commit()
        
        saved_log = MetricLogs.query.filter_by(machine_ip='100.64.0.1').first()
        assert saved_log.cpu_user == 15.5
        assert saved_log.mem_used is None  # Ensures graceful null logging works
