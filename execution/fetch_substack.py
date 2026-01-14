import os
import json
import hashlib
import requests
import feedparser
import psycopg2
from datetime import datetime
from email.utils import parsedate_to_datetime
from bs4 import BeautifulSoup
from dotenv import load_dotenv
from llm_client import LLMClient

load_dotenv()

# DB Config
DB_NAME = os.getenv("DB_NAME", "aidb")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "password")
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")

def get_db_connection():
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
    """Log forbidden or empty content URLs to a file."""
    try:
        with open("url_error.txt", "a", encoding="utf-8") as f:
            f.write(f"{datetime.now().isoformat()} - {reason} - {url}\n")
    except Exception as e:
        print(f"Error logging failed URL: {e}")

def fetch_content_from_url(url):
    """Fetch article content using requests and BeautifulSoup (Fallback)."""
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        # Substack often loads content via JS, but basic scraping might work for static snapshots or if RSS is just short.
        # However, Substack anti-bot is strong. Relying on RSS content is preferred.
        response = requests.get(url, headers=headers, timeout=10)
        
        try:
            response.raise_for_status()
        except requests.exceptions.HTTPError as e:
            if response.status_code == 403:
                log_error_url(url, "Forbidden (403)")
            raise e
            
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Substack content usually in div class="available-content" or "post-bate-content" (for paywalled)
        # or main article tag
        article_body = soup.find('div', class_='available-content')
        if not article_body:
             article_body = soup.find('article')
        
        if article_body:
            text = article_body.get_text(separator='\n') # Get all text
        else:
             # Fallback generic
             text = soup.get_text(separator='\n')
             
        # Cleanup
        lines = [line.strip() for line in text.split('\n') if len(line.strip()) > 30]
        return "\n".join(lines)
        
    except Exception as e:
        print(f"      Error scraping content from {url}: {e}")
        return None

def fetch_substack_feeds(targets, skip_domains=None):
    conn = get_db_connection()
    conn.autocommit = True
    cursor = conn.cursor()
    
    llm = LLMClient()
    SKIP_DOMAINS = skip_domains or []

    for target in targets:
        name = target.get("name")
        feed_url = target.get("url")
        note = target.get("note", "")
        
        # Check if target is enabled (default True)
        if target.get("enabled", True) is False:
            print(f"Skipping disabled target: {name}")
            continue
        
        print(f"\nFetching Substack: {name} ({note})")
        print(f"  Feed: {feed_url}")
        
        feed = feedparser.parse(feed_url)
        
        if not feed.entries:
            print("    No entries found (or parse error).")
            continue

        # Process entries
        print(f"    Total entries: {len(feed.entries)}")
        for entry in feed.entries:
            title = entry.title
            link = entry.link
            pub_date_str = entry.get("published")
            print(f"    Processing: {title}")
            print(f"      URL: {link}")
            
            # Date Parsing & Filter
            try:
                published_at = parsedate_to_datetime(pub_date_str)
                # Remove timezone for calculation if needed, or rely on timedelta
                if published_at.tzinfo:
                     now_aware = datetime.now().astimezone(published_at.tzinfo)
                     delta = now_aware - published_at
                else:
                     delta = datetime.now() - published_at
            except Exception as e:
                print(f"    Date warning: {e}")
                print(f"    Url: {link}") 
                continue

            content_summary = entry.get("summary", "")
            content_full = ""
            
            # Substack RSS often has "content" field with full HTML
            if "content" in entry:
                 content_full_list = [c.value for c in entry.content]
                 content_full = "\n".join(content_full_list)
            
            # Clean up HTML tags from RSS content
            if content_full:
                soup = BeautifulSoup(content_full, 'html.parser')
                text_content = soup.get_text(separator='\n')
            else:
                 # Fallback to description/summary
                 soup = BeautifulSoup(content_summary, 'html.parser')
                 text_content = soup.get_text(separator='\n')

            # If RSS content is suspiciously short, try fetching
            if len(text_content) < 500:
                print(f"    RSS content short ({len(text_content)} chars). Attempting web scrape...")
                web_content = fetch_content_from_url(link)
                if web_content and len(web_content) > len(text_content):
                    text_content = web_content
            
            if len(text_content) < 100:
                 print(f"    Skipping: Content too short. {link}")
                 log_error_url(link, f"Content too short (n={len(text_content)})")
                 continue

            # Deduplication
            url_hash = get_url_hash(link)
            cursor.execute("SELECT 1 FROM data WHERE hash = %s", (url_hash,))
            if cursor.fetchone():
                # print(f"    Skipping duplicate: {title}")
                continue
            
            # LLM Summarization
            print(f"      Published At: {published_at}")
            print(f"      Generating summary (text length={len(text_content)}) ...")
            try:
                # Add note regarding the blog's focus to context? Maybe not needed, LLM is smart.
                summary_data = llm.generate_summary(
                    text_content, 
                    model="gemma3:27b-it-qat", 
                    format="json",
                    summary_instruction="約 1000 字"
                )
                
                summary_text = summary_data.get("summary", "")
                keywords_list = summary_data.get("keywords", []) 

                print(f"      Summary: n={len(summary_text)} {summary_text}")

                # skip to write db if summary is empty
                if not summary_text:
                    log_error_url(link, f"Summary too short (n={len(summary_text)})")
                    continue
                
                # Insert DB
                metadata = {"rss_source": feed_url, "blog_name": name, "note": note}
                
                cursor.execute("""
                    INSERT INTO data (source, title, keywords, summary, url, hash, metadata, published_at)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """, (
                    "substack",
                    title,
                    keywords_list,
                    summary_text,
                    link,
                    url_hash,
                    json.dumps(metadata),
                    published_at
                ))
                print(f"      Saved to DB.")

            except Exception as e:
                print(f"      Error processing entry: {e}")
                continue

    cursor.close()
    conn.close()

def load_config():
    try:
        with open("aiDB_config.json", "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        print("Config file not found.")
        return {}

if __name__ == "__main__":
    config = load_config()
    TARGETS = config.get("substack_targets", [])
    SKIP_DOMAINS = config.get("skip_domains", [])
    
    if not TARGETS:
        print("No substack_targets found in config.")
    else:
        fetch_substack_feeds(TARGETS, SKIP_DOMAINS)
