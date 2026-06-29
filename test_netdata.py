import requests

def test_netdata(ip="127.0.0.1"):
    print(f"Testing Netdata API on {ip}...")
    
    charts = {
        'cpu': 'system.cpu',
        'ram': 'system.ram',
        'disk': 'system.io',
        'net': 'system.net'
    }

    for name, chart_id in charts.items():
        url = f"http://{ip}:19999/api/v1/data?chart={chart_id}&points=1&format=json"
        try:
            response = requests.get(url, timeout=5)
            response.raise_for_status()
            data = response.json()
            
            labels = data.get('labels', [])
            values = data.get('data', [[]])[0]
            
            print(f"\n--- {name.upper()} ({chart_id}) ---")
            for label, value in zip(labels, values):
                if label != 'time':
                    print(f"  {label}: {value}")
                    
        except requests.exceptions.RequestException as e:
            print(f"\n[!] Failed to fetch {name} from {ip}: {e}")

if __name__ == "__main__":
    test_netdata()
