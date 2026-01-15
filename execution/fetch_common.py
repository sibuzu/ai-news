import os
import json
import hashlib
import requests
import time
import random
import psycopg2
from datetime import datetime
from dotenv import load_dotenv
import base64
import re
import googlenewsdecoder

load_dotenv()

# DB Config
DB_NAME = os.getenv("DB_NAME", "aidb")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "password")
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")

# Global Rate Limiter
LAST_DECODE_CALL_TIME = 0

def get_db_connection():
    """Establish and return a database connection."""
    return psycopg2.connect(
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
        host=DB_HOST,
        port=DB_PORT
    )

def get_url_hash(url):
    """Calculate SHA256 hash of the URL."""
    return hashlib.sha256(url.encode('utf-8')).hexdigest()

def log_error_url(url, reason):
    """Log forbidden, empty, or error URLs to a file."""
    try:
        with open("url_error.txt", "a", encoding="utf-8") as f:
            f.write(f"{datetime.now().isoformat()} - {reason} - {url}\n")
    except Exception as e:
        print(f"Error logging failed URL: {e}")

def load_config(filepath="utils/aiDB_config.json"):
    """Load configuration from DB, fallback to JSON file."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT key, value FROM config")
        rows = cursor.fetchall()
        cursor.close()
        conn.close()
        
        if rows:
            config = {}
            for key, val in rows:
                config[key] = val
            print("  [Config] Loaded from DB.")
            return config
    except Exception as e:
        print(f"  [Config] DB Load Failed: {e}. Falling back to file.")

    # Fallback
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"Config file not found: {filepath}. Using defaults/empty.")
        return {}

def load_skip_domains(filepath="utils/skip_domains.md"):
    """Load skip domains from DB, fallback to markdown file."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT domain FROM domains WHERE type = 'skip'")
        rows = cursor.fetchall()
        cursor.close()
        conn.close()
        
        if rows:
            domains = [r[0] for r in rows]
            # print(f"  [SkipDomains] Loaded {len(domains)} from DB.")
            return domains
    except Exception as e:
        print(f"  [SkipDomains] DB Load Failed: {e}. Falling back to file.")

    # Fallback
    if not os.path.exists(filepath):
        return []
    try:
        domains = []
        with open(filepath, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line.startswith("- "):
                    content = line[2:].strip()
                    domain = content.split(' ')[0] 
                    if domain:
                        domains.append(domain)
        return domains
    except Exception as e:
        print(f"Error loading skip domains: {e}")
        return []

def load_pw_domains(filepath="utils/pw_domains.md"):
    """Load pw domains from DB, fallback to markdown file."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT domain FROM domains WHERE type = 'pw'")
        rows = cursor.fetchall()
        cursor.close()
        conn.close()
        
        if rows:
            domains = [r[0] for r in rows]
            # print(f"  [PWDomains] Loaded {len(domains)} from DB.")
            return domains
    except Exception as e:
        print(f"  [PWDomains] DB Load Failed: {e}. Falling back to file.")

    # Fallback
    if not os.path.exists(filepath):
        return []
    try:
        domains = []
        with open(filepath, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line.startswith("- "):
                    domain = line[2:].strip().split(' ')[0]
                    if domain:
                        domains.append(domain)
        return domains
    except Exception as e:
        print(f"Error loading pw domains: {e}")
        return []

def fetch_html(url, timeout=15):
    """
    Fetch HTML content from a URL with robust headers and error handling.
    Implements proactive routing for domains requiring Playwright.
    """
    # 0. Proactive Routing check
    pw_domains = load_pw_domains()
    if any(domain in url for domain in pw_domains):
        print(f"    [Routing] URL matches pw_domains. Using Playwright...")
        try:
            try:
                from .fetch_playwright import fetch_html_playwright
            except ImportError:
                from fetch_playwright import fetch_html_playwright
                
            content = fetch_html_playwright(url)
            if content:
                print("    [Playwright] Fetch successful.")
                return content.encode('utf-8')
            else:
                 log_error_url(url, "Playwright Fetch Failed")
                 return None
        except Exception as pw_e:
             print(f"    [Playwright] Execution Error: {pw_e}")
             log_error_url(url, "Playwright Error")
             return None

    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.9',
    }
    
    # First attempt
    try:
        response = requests.get(url, headers=headers, timeout=timeout)
        response.raise_for_status()
        return response.content
    except requests.exceptions.HTTPError as e:
        if response.status_code == 403:
            log_error_url(url, "Forbidden (403)")
            return None
        # Don't fail immediately, try verify=False?
        print(f"    HTTP Error {e}. Retrying with verify=False...")
    except Exception as e:
         print(f"    Network Error: {e}. Retrying with verify=False...")

    # Retry with verify=False for certain SSL issues or strict sites
    try:
        import urllib3
        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
        response = requests.get(url, headers=headers, timeout=timeout, verify=False)
        response.raise_for_status()
        return response.content
    except Exception as e:
        print(f"    Failed to fetch {url}: {e}")
        return None

def decode_google_news_url(google_url):
    """
    Decodes Google News RSS URLs using googlenewsdecoder.
    Includes a rate-limit protector: if < 1s since last call, sleeps 1-3s.
    """
    global LAST_DECODE_CALL_TIME
    try:
        # Rate Limiter Protector
        current_time = time.time()
        time_diff = current_time - LAST_DECODE_CALL_TIME
        
        if time_diff < 1.0:
            sleep_time = random.uniform(1.0, 3.0)
            print(f"    [Protector] Sleeping {sleep_time:.2f}s (Last call {time_diff:.2f}s ago)")
            time.sleep(sleep_time)
        
        # Update last call time (after sleep if any)
        LAST_DECODE_CALL_TIME = time.time()

        return googlenewsdecoder.new_decoderv1(google_url)
    except Exception as e:
        print(f"googlenewsdecoder error: {e}")
        return {"status": False, "reason": f"googlenewsdecoder error: {e}"}

def try_local_decode_simple(google_url):
    """
    Attempts a simple local Base64 decode.
    Returns decoded URL if successful (contains 'http'), else None.
    
    NOTE: Fails for 2024+ 'CBM' style URLs which require remote resolution.
    """
    try:
        # 0. Fast-fail for CBM URLs (require remote decoder)
        if "articles/CBM" in google_url:
            return None

        # 1. Extract Base64 part
        if "articles/" not in google_url:
            return None
        
        parts = google_url.split("articles/")
        if len(parts) < 2:
             return None
        
        encoded_str = parts[1].split("?")[0]
        
        # 2. Fix Base64 Padding
        missing_padding = len(encoded_str) % 4
        if missing_padding:
            encoded_str += "=" * (4 - missing_padding)
        
        # 3. Base64 Decode
        try:
            decoded_bytes = base64.urlsafe_b64decode(encoded_str)
        except Exception:
            decoded_bytes = base64.b64decode(encoded_str)

        # 4. Check for URL
        url_pattern = re.compile(rb'https?://[^\x00-\x1f\x7f-\xff\s]+')
        match = url_pattern.search(decoded_bytes)
        if match:
             return match.group().decode('utf-8', errors='ignore')
             
    except Exception:
        pass
    return None

def resolve_redirect_safe(google_url):
    """
    Safely resolves Google News redirects using googlenewsdecoder.
    This acts as a Level 3 fallback for URLs that fail local decoding.
    
    CRITICAL: Includes random sleep to avoid 429 errors from Google.
    Only called for ~10% of traffic (after title dedup and local decode).
    """
    try:
        # 1. Random sleep 1.5-3.5 seconds (Important for 429 avoidance)
        time.sleep(random.uniform(1.5, 3.5))
        
        # 2. Use Remote Decoder
        # googlenewsdecoder handles the complex CBM token resolution internally
        decoded = googlenewsdecoder.new_decoderv1(google_url)
        
        if decoded.get("status"):
            return decoded.get("decoded_url")
        else:
            # print(f"    Remote resolution failed: {decoded.get('status')}")
            return None

    except Exception as e:
        print(f"    Error resolving redirect for {google_url}: {e}")
        return None
