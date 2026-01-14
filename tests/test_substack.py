import json
import requests
import feedparser

def load_config():
    try:
        with open("aiDB_config.json", "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        print("Config file not found.")
        return {}

def test_substack_feeds():
    config = load_config()
    targets = config.get("substack_targets", [])
    
    if not targets:
        print("No substack_targets found in config.")
        return

    print(f"Testing {len(targets)} Substack feeds...\n")
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }

    for target in targets:
        name = target.get("name")
        feed_url = target.get("url")
        
        # Check if target is enabled (default True)
        if target.get("enabled", True) is False:
             print(f"Skipping disabled target: {name}")
             continue
        
        print(f"Checking: {name} ({feed_url})")
        
        # 1. Check HTTP Status
        try:
            resp = requests.get(feed_url, headers=headers, timeout=10)
            status = resp.status_code
        except Exception as e:
            print(f"  [FAIL] HTTP Request Error: {e}")
            continue
            
        if status != 200:
            print(f"  [FAIL] HTTP Status: {status}")
            continue
            
        # 2. Check Feed Parsing
        feed = feedparser.parse(resp.content)
        
        if feed.bozo:
             print(f"  [WARN] Feed Parse Error (Bozo): {feed.bozo_exception}")
        
        if not feed.entries:
             print(f"  [FAIL] No entries found!")
        else:
             latest = feed.entries[0]
             print(f"  [PASS] OK. Latest: {latest.title} ({latest.get('published', 'No Date')})")

if __name__ == "__main__":
    test_substack_feeds()
