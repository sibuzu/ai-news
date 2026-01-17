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
DB_NAME = os.getenv("DB_NAME", "ai_news")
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

def load_config(filepath="utils/ai_news_config.json"):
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
    Fetch HTML content using a smart strategy:
    1. Check pw_domains -> Playwright direct.
    2. Try curl_cffi.
    3. If empty/blocked/redirect -> Playwright fallback.
    """
    
    # 0. Proactive Routing check (pw_domains)
    pw_domains = load_pw_domains()
    if any(domain in url for domain in pw_domains):
        print(f"    [SmartFetch] Domain matches pw_domains. Mode: Playwright Direct.")
        return _fetch_playwright(url)

    # 1. Try curl_cffi (Fast)
    try:
        from curl_cffi import requests as cffi_requests
        
        # Impersonate Chrome to avoid basic blocking
        response = cffi_requests.get(
            url, 
            impersonate="chrome120", 
            timeout=timeout,
            headers={
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.9'
            }
        )
        
        # 2. Analyze Response
        content_len = len(response.text)
        is_empty = content_len < 1000
        is_blocked = response.status_code in [403, 503, 429] 
        # "window.location" often implies JS redirect (antibot)
        is_redirect_page = "window.location" in response.text or "challenge-platform" in response.text

        if is_empty or is_blocked or is_redirect_page:
            reason = []
            if is_empty: reason.append(f"Small Content ({content_len}b)")
            if is_blocked: reason.append(f"Status {response.status_code}")
            if is_redirect_page: reason.append("JS Redirect Detected")
            
            print(f"    [SmartFetch] Obstacle detected: {', '.join(reason)}. Switching to Playwright...")
            return _fetch_playwright(url)
            
        return response.content
        
    except ImportError:
         print("    [SmartFetch] curl_cffi not found. Falling back to requests.")
         # Fallback to requests if curl_cffi missing (dev safety) or maybe direct PW?
         return _fetch_requests_fallback(url, timeout)
    except Exception as e:
        print(f"    [SmartFetch] Error during fast fetch: {e}. Switching to Playwright...")
        return _fetch_playwright(url)

def _fetch_playwright(url):
    """Helper to load Playwright fetcher dynamically."""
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

def _fetch_requests_fallback(url, timeout):
    """Legacy requests logic for backup."""
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    }
    try:
        response = requests.get(url, headers=headers, timeout=timeout)
        if response.status_code == 403:
             print("    [Legacy] 403 Forbidden.")
             return None
        return response.content
    except Exception as e:
        print(f"    [Legacy] Error: {e}")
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

# --- Vector / Embedding Helpers ---

try:
    from bs4 import BeautifulSoup
except ImportError:
    BeautifulSoup = None

try:
    from .llm_client import LLMClient
except ImportError:
    try:
        from execution.llm_client import LLMClient
    except ImportError:
        LLMClient = None

_global_llm_client = None

def get_llm_client():
    global _global_llm_client
    if _global_llm_client is None and LLMClient:
        _global_llm_client = LLMClient()
    return _global_llm_client

def extract_text_from_html(html_content):
    """
    Extract visible text from HTML content.
    """
    if not html_content or not BeautifulSoup:
        return ""
    try:
        soup = BeautifulSoup(html_content, 'html.parser')
        # Remove script and style elements
        for script in soup(["script", "style"]):
            script.decompose()
        text = soup.get_text(separator=' ', strip=True)
        return text
    except Exception as e:
        print(f"Error parsing HTML: {e}")
        return ""

def compute_embedding_for_content(url, title, summary, paywalled=False):
    """
    Fetches content (if not paywalled) and computes embedding.
    Computes embedding using Title + Summary (avoiding full content to prevent OOM/Timeouts).
    Returns: embedding_vector (list) or None
    """
    if paywalled or not summary:
        return None
        
    client = get_llm_client()
    if not client:
        return None

    # Use Summary instead of full content
    # Fallback to empty string if None
    text_part = summary or ""
        
    # Construct Input: Title + Summary
    text_content = f"Title: {title or ''}\nContent: {text_part}"
    
    if not text_content.strip():
        return None
        
    # Generate
    return client.embed_text(text_content)

