import requests
import subprocess
import json
from datetime import datetime
from apscheduler.schedulers.background import BackgroundScheduler
from app.models import MetricLogs

def get_tailscale_ips():
    """Dynamically fetches peer IPs using the Tailscale CLI."""
    try:
        # Ask the OS for the tailscale status in JSON format
        result = subprocess.run(['tailscale', 'status', '--json'], capture_output=True, text=True)
        if result.returncode == 0:
            data = json.loads(result.stdout)
            # Extract the first Tailscale IP for each peer in the network
            ips = [peer['TailscaleIPs'][0] for peer in data.get('Peer', {}).values() if peer.get('TailscaleIPs')]
            return ['127.0.0.1'] + ips
    except Exception as e:
        print(f"Error fetching Tailscale IPs: {e}")
    
    # Fallback to just localhost if the command fails
    return ['127.0.0.1']

def fetch_netdata(ip):
    """Pulls data from a single Netdata API and returns a parsed dictionary."""
    base_url = f"http://{ip}:19999/api/v1/data?chart="
    timeout = 3
    
    try:
        cpu = requests.get(base_url + "system.cpu&points=1", timeout=timeout).json()
        ram = requests.get(base_url + "system.ram&points=1", timeout=timeout).json()
        disk = requests.get(base_url + "system.io&points=1", timeout=timeout).json()
        net = requests.get(base_url + "system.net&points=1", timeout=timeout).json()

        # Helper function to safely extract data without crashing if a label is missing
        def safe_get(json_obj, label_name, multiplier=1):
            try:
                idx = json_obj['labels'].index(label_name)
                return json_obj['data'][0][idx] * multiplier
            except ValueError:
                return 0.0  # Default to 0 if the label doesn't exist

        return {
            'cpu_user': safe_get(cpu, 'user'),
            'cpu_system': safe_get(cpu, 'system'),
            'cpu_idle': safe_get(cpu, 'idle'),
            'mem_used': safe_get(ram, 'used'),
            'mem_free': safe_get(ram, 'free'),
            'mem_cached': safe_get(ram, 'cached'),
            'disk_read': safe_get(disk, 'in'),
            'disk_write': safe_get(disk, 'out', -1),
            'net_recv': safe_get(net, 'received'),
            'net_sent': safe_get(net, 'sent', -1)
        }
    except Exception as e:
        print(f"Failed to fetch from {ip}: {e}")
        return None

def collect_all_metrics():
    """Loops through all Tailscale IPs and saves data to the DB."""
    from app import db, create_app
    from flask import has_app_context
    
    targets = get_tailscale_ips()

    def _do_collection():
        for ip in targets:
            data = fetch_netdata(ip)
            if data:
                log = MetricLogs(machine_ip=ip, timestamp=datetime.utcnow(), **data)
            else:
                log = MetricLogs(machine_ip=ip, timestamp=datetime.utcnow()) 
            db.session.add(log)
        db.session.commit()
        print(f"[{datetime.utcnow()}] Metrics collection complete for {len(targets)} nodes.")

    # If triggered manually by Admin, use the existing app context
    if has_app_context():
        _do_collection()
    # If triggered by the background scheduler, create a temporary context
    else:
        app = create_app()
        with app.app_context():
            _do_collection()

def start_scheduler():
    scheduler = BackgroundScheduler()
    scheduler.add_job(func=collect_all_metrics)
    scheduler.add_job(func=collect_all_metrics, trigger="interval", minutes=10)
    scheduler.start()
