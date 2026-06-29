import requests
from app import db
from app.models import MetricLogs

def collect_metrics(app):
    """Fetches metrics from Netdata and saves them to the database."""
    with app.app_context():
        ip = "127.0.0.1"
        
        # Helper function to fetch a specific chart
        def fetch_chart(chart_id):
            url = f"http://{ip}:19999/api/v1/data?chart={chart_id}&points=1&format=json"
            try:
                res = requests.get(url, timeout=5)
                if res.status_code == 200:
                    data = res.json()
                    if data.get('data'):
                        # Map the labels to the values
                        return dict(zip(data['labels'], data['data'][0]))
            except Exception as e:
                print(f"Error fetching {chart_id}: {e}")
            return {}

        # Fetch the live data
        cpu_data = fetch_chart('system.cpu')
        ram_data = fetch_chart('system.ram')
        disk_data = fetch_chart('system.io')
        net_data = fetch_chart('system.net')

        # Create a new database record
        new_log = MetricLogs(
            machine_ip=ip,
            cpu_user=cpu_data.get('user', 0.0),
            cpu_system=cpu_data.get('system', 0.0),
            cpu_idle=cpu_data.get('idle', 100.0),
            
            mem_used=ram_data.get('used', 0.0),
            mem_free=ram_data.get('free', 0.0),
            mem_cached=ram_data.get('cached', 0.0),
            mem_buffers=ram_data.get('buffers', 0.0),
            
            disk_read=disk_data.get('in', 0.0),
            disk_write=disk_data.get('out', 0.0),
            
            net_recv=net_data.get('InOctets', 0.0),
            net_sent=net_data.get('OutOctets', 0.0)
        )
        
        # Save it to the database
        db.session.add(new_log)
        db.session.commit()
        print("[+] Automated metrics successfully saved to database!")
