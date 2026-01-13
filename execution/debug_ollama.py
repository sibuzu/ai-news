import requests
import os
from dotenv import load_dotenv

load_dotenv()

hosts = [
    os.getenv("OLLAMA_HOST"),
    "http://localhost:11434",
    "http://127.0.0.1:11434"
]

def check_host(host):
    if not host: return
    print(f"Checking {host}...")
    try:
        # Check tags
        resp = requests.get(f"{host}/api/tags", timeout=2)
        if resp.status_code == 200:
            print(f"Success connecting to {host}")
            models = resp.json().get('models', [])
            print("Available models:")
            for m in models:
                print(f" - {m.get('name')}")
            return True
        else:
            print(f"Failed {host}: Status {resp.status_code}")
    except Exception as e:
        print(f"Error {host}: {e}")
    return False

for h in hosts:
    if check_host(h):
        break
