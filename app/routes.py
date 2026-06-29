"""
Main application routes.
"""
from datetime import datetime, timedelta
from flask import Blueprint, render_template, request, flash, jsonify, redirect, url_for
from flask_login import login_required, current_user
from sqlalchemy import func

from .models import User, db, MetricLogs
# REMOVED: from .collector import ... (This was causing the circular import)

main_bp = Blueprint('main', __name__)

@main_bp.route('/')
def index():
    return render_template('login.html')

@main_bp.route('/dashboard')
@login_required
def dashboard():
    # Import inside the function to prevent circularity
    from .collector import get_tailscale_ips
    ips = get_tailscale_ips()
    ip_string = ", ".join(ips)
    return render_template('dashboard.html', tailscale_ips=ip_string)

@main_bp.route('/unauthorized')
def unauthorized():
    return render_template('unauthorized.html')

@main_bp.route('/manage_users', methods=['GET', 'POST'])
@login_required
def manage_users():
    if request.method == 'POST':
        email = request.form.get('email')
        user_type = request.form.get('user_type', 'User')
        if email:
            user = User.query.filter_by(email=email).first()
            if user:
                user.type = user_type
            else:
                user = User(username=email.split('@')[0], email=email, type=user_type)
                db.session.add(user)
            db.session.commit()
            flash('User updated successfully.', 'success')
    users = User.query.all()
    return render_template('manage_users.html', users=users)

@main_bp.route('/toggle_role', methods=['POST'])
@login_required
def toggle_role():
    if current_user.type == 'Admin':
        current_user.type = 'User'
    else:
        current_user.type = 'Admin'
    db.session.commit()
    return redirect(url_for('main.dashboard'))

@main_bp.route('/api/trigger-collection', methods=['POST'])
@login_required
def trigger_collection():
    if current_user.type != 'Admin':
        return jsonify({"error": "Unauthorized"}), 403
    
    try:
        # Import inside the function
        from .collector import collect_all_metrics
        collect_all_metrics()
        return jsonify({"status": "success", "message": "Collection triggered successfully"})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@main_bp.route('/api/metrics')
@login_required
def metrics():
    try:
        # 1. CLUSTER DATA
        subq = db.session.query(
            MetricLogs.machine_ip,
            func.max(MetricLogs.timestamp).label('max_time')
        ).group_by(MetricLogs.machine_ip).subquery()

        latest_logs = db.session.query(MetricLogs).join(
            subq,
            (MetricLogs.machine_ip == subq.c.machine_ip) &
            (MetricLogs.timestamp == subq.c.max_time)
        ).all()

        cluster_data = []
        for log in latest_logs:
            cpu_total = (log.cpu_user or 0) + (log.cpu_system or 0)
            mem_total = (log.mem_used or 0) + (log.mem_free or 0) + (log.mem_cached or 0)
            mem_percent = (log.mem_used / mem_total * 100) if mem_total and mem_total > 0 else 0
            
            cluster_data.append({
                "ip": log.machine_ip,
                "status": "UP", 
                "cpu": round(cpu_total, 2),
                "mem_percent": round(mem_percent, 2),
                "net_in": round(log.net_recv or 0, 2),
                "net_out": round(abs(log.net_sent or 0), 2),
                "disk_read": round(log.disk_read or 0, 2),
                "disk_write": round(abs(log.disk_write or 0), 2),
                "timestamp": log.timestamp.strftime('%H:%M:%S') if log.timestamp else "N/A"
            })

        # 2. HISTORY DATA
        one_hour_ago = datetime.utcnow() - timedelta(hours=1)
        history_logs = MetricLogs.query.filter(MetricLogs.timestamp >= one_hour_ago).order_by(MetricLogs.timestamp.asc()).all()
        
        history_data = []
        for log in history_logs:
            # Calculate RAM percentage
            mem_total = (log.mem_used or 0) + (log.mem_free or 0) + (log.mem_cached or 0)
            mem_percent = (log.mem_used / mem_total * 100) if mem_total and mem_total > 0 else 0

            history_data.append({
                "time": log.timestamp.strftime('%H:%M') if log.timestamp else "",
                "cpu": round((log.cpu_user or 0) + (log.cpu_system or 0), 2),
                "mem": round(mem_percent, 2), # <-- Now uses percentage instead of raw MB
                "disk_r": round(log.disk_read or 0, 2),
                "disk_w": round(abs(log.disk_write or 0), 2),
                "net_in": round(log.net_recv or 0, 2),
                "net_out": round(abs(log.net_sent or 0), 2)
            })

        # 3. DETAILS DATA
        details_data = {"cpu_user": 0, "cpu_system": 0, "cpu_idle": 0, "mem_used": 0, "mem_free": 0, "mem_cached": 0}
        if history_logs:
            count = len(history_logs)
            details_data = {
                "cpu_user": round(sum(l.cpu_user or 0 for l in history_logs) / count, 2),
                "cpu_system": round(sum(l.cpu_system or 0 for l in history_logs) / count, 2),
                "cpu_idle": round(sum(l.cpu_idle or 0 for l in history_logs) / count, 2),
                "mem_used": round(sum(l.mem_used or 0 for l in history_logs) / count, 2),
                "mem_free": round(sum(l.mem_free or 0 for l in history_logs) / count, 2),
                "mem_cached": round(sum(l.mem_cached or 0 for l in history_logs) / count, 2)
            }

        # 4. COMPARISON DATA
        seven_days_ago = datetime.utcnow() - timedelta(days=7)
        top_machines = db.session.query(
            MetricLogs.machine_ip,
            func.avg(MetricLogs.cpu_user + MetricLogs.cpu_system).label('avg_cpu'),
            func.avg(MetricLogs.mem_used).label('avg_ram')
        ).filter(MetricLogs.timestamp >= seven_days_ago).group_by(MetricLogs.machine_ip).order_by(func.avg(MetricLogs.cpu_user + MetricLogs.cpu_system).desc()).limit(5).all()

        comparison_data = {
            'ips': [m.machine_ip for m in top_machines],
            'cpu': [round(m.avg_cpu or 0, 2) for m in top_machines],
            'mem': [round(m.avg_ram or 0, 2) for m in top_machines]
        }

        return jsonify({
            "cluster": cluster_data,
            "history": history_data,
            "comparison": comparison_data,
            "details": details_data
        })
        
    except Exception as e:
        # If there's an error, return empty but real structures
        return jsonify({
            "cluster": [], 
            "history": [], 
            "comparison": {"ips": [], "cpu": [], "mem": []}, 
            "details": {}
        })
