import os
import json
import hashlib
import requests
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

def load_config(filepath="aiDB_config.json"):
    """Load configuration from a JSON file."""
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"Config file not found: {filepath}. Using defaults/empty.")
        return {}

def load_skip_domains(filepath="skip_domains.md"):
    """Load skip domains from a markdown file (parsing bullet points)."""
    if not os.path.exists(filepath):
        return []
    try:
        domains = []
        with open(filepath, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line.startswith("- "):
                    # Extract domain: "- domain (comment)" -> "domain"
                    content = line[2:].strip()
                    # Split by space to get just the domain part before any comments/parentheses
                    domain = content.split(' ')[0] 
                    if domain:
                        domains.append(domain)
        return domains
    except Exception as e:
        print(f"Error loading skip domains: {e}")
        return []

def fetch_html(url, timeout=15):
    """
    Fetch HTML content from a URL with robust headers and error handling.
    Returns response content (bytes) or None if failed.
    Handles 403 logging automatically.
    """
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
    """
    try:
        return googlenewsdecoder.new_decoderv1(google_url)
    except Exception as e:
        print(f"googlenewsdecoder error: {e}")
        return f"googlenewsdecoder error: {e}"

