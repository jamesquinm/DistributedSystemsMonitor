"""
Database models for the application.
"""
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from sqlalchemy.sql import func

db = SQLAlchemy()

class User(db.Model, UserMixin):
    """User model for authentication and role management."""
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    type = db.Column(db.String(50), nullable=False, default='User')  # 'Admin' or 'User'

class MetricLogs(db.Model):
    """Model to store metrics logged from machines via Netdata API."""
    id = db.Column(db.Integer, primary_key=True)
    timestamp = db.Column(db.DateTime(timezone=True), server_default=func.now(), nullable=False)
    machine_ip = db.Column(db.String(45), index=True, nullable=False)
    
    # CPU (percentages)
    cpu_user = db.Column(db.Float, nullable=True)
    cpu_system = db.Column(db.Float, nullable=True)
    cpu_idle = db.Column(db.Float, nullable=True)
    
    # Memory (MiB)
    mem_used = db.Column(db.Float, nullable=True)
    mem_free = db.Column(db.Float, nullable=True)
    mem_cached = db.Column(db.Float, nullable=True)
    mem_buffers = db.Column(db.Float, nullable=True)
    
    # Disk I/O (KB/s)
    disk_read = db.Column(db.Float, nullable=True)
    disk_write = db.Column(db.Float, nullable=True)
    
    # Network (kilobits/s)
    net_recv = db.Column(db.Float, nullable=True)
    net_sent = db.Column(db.Float, nullable=True)
