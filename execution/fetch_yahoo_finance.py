import os
import yfinance as yf
from datetime import datetime
import psycopg2
import json
import hashlib
import requests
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

def fetch_content(url):
    """Fetch article content using requests and BeautifulSoup."""
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        response = requests.get(url, headers=headers, timeout=10)
        try:
            response.raise_for_status()
        except requests.exceptions.HTTPError as e:
            if response.status_code == 403:
                log_error_url(url, "Forbidden (403)")
            raise e
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Try to find the main article content. This is a heuristic.
        # Yahoo Finance often puts content in specific classes.
        # Fallback to all paragraph text if specific container not found.
        article_body = soup.find('div', class_='caas-body') # Common Yahoo container
        if not article_body:
             article_body = soup.find('div', class_='body') # Another common one
        
        if article_body:
            paragraphs = article_body.find_all('p')
            text = "\n".join([p.get_text() for p in paragraphs])
        else:
            # Fallback: get all p tags
            paragraphs = soup.find_all('p')
            text = "\n".join([p.get_text() for p in paragraphs])
            
        return text
    except Exception as e:
        print(f"Error fetching content from {url}: {e}")
        return None

def log_error_url(url, reason):
    """Log forbidden or empty content URLs to a file."""
    try:
        with open("url_error.txt", "a", encoding="utf-8") as f:
            f.write(f"{datetime.now().isoformat()} - {reason} - {url}\n")
    except Exception as e:
        print(f"Error logging failed URL: {e}")

def fetch_yahoo_news(tickers, skip_domains=None):
    conn = get_db_connection()
    conn.autocommit = True
    cursor = conn.cursor()
    
    llm = LLMClient()

    for ticker_symbol in tickers:
        print(f"Fetching news for {ticker_symbol}...")
        try:
            ticker = yf.Ticker(ticker_symbol)
            news = ticker.news
            
            for item in news:
                title = item.get("title")
                link = item.get("link")
                
                # yfinance news structure handling
                if not title and "content" in item:
                    content_data = item["content"]
                    title = content_data.get("title")
                    link = content_data.get("clickThroughUrl") or content_data.get("canonicalUrl")

                if not link:
                    continue

                # Handle dict link from yfinance (e.g. {'url': '...', ...})
                if isinstance(link, dict):
                    link = link.get('url')
                elif isinstance(link, str) and link.startswith("{") and "'url':" in link:
                    try:
                        # Fallback if it was already cast to string or came as stringified dict
                        import ast
                        link_dict = ast.literal_eval(link)
                        link = link_dict.get('url')
                    except:
                        pass
                
                if not link: 
                    continue
                    
                if title: title = str(title)
                link = str(link)
                
                # Deduplication check
                url_hash = get_url_hash(link)
                cursor.execute("SELECT 1 FROM data WHERE hash = %s", (url_hash,))
                if cursor.fetchone():
                    # print(f"Skipping duplicate: {title}")
                    continue

                print(f"Processing item: [{ticker_symbol}] {title}")


                # Skip paywalled domains
                SKIP_DOMAINS = skip_domains or []
                if any(domain in link for domain in SKIP_DOMAINS):
                    print(f"  Skipping paywalled content. {link}")
                    continue
                
                # Fetch Content
                content = fetch_content(link)
                if not content or len(content) < 100:
                    print(f"  Skipping: Content too short or empty. {link}")
                    log_error_url(link, f"Content too short/empty (n={len(content) if content else 0})")
                    continue

                # Generate Summary via LLM
                print("  Generating summary...")
                try:
                    summary_json_str = llm._call_generate(content, model="gemma3:27b-it-qat", format="json")
                    # Note: Using gemma2:27b-instruct-q4_K_M or whatever is available/default in llm_client
                    # Explicitly defined in code to override default or ensure consistent model
                    # But llm_client has a default. Let's use the one passed or default.
                    
                    # Correction: llm_client uses 'gemma3:27b-it-qat' by default. 
                    # Let's stick to default if possible or pass specific model.
                    # The prompt earlier used a specific default.
                    # Let's trust the default model of the client or the one from directives if specified.
                    # Directive didn't specify exact model name effectively, but implied standard use.
                    
                    summary_data = json.loads(summary_json_str)
                    
                    summary_text = summary_data.get("summary", "")
                    keywords = summary_data.get("keywords", [])
                    
                    # Extract published_at from metadata
                    provider_publish_time = item.get("providerPublishTime")
                    if provider_publish_time:
                        published_at = datetime.fromtimestamp(provider_publish_time)
                    else:
                        # Fallback try to find pubDate in item or item['content']
                        pubDate = item.get("pubDate")
                        if not pubDate and "content" in item:
                             pubDate = item["content"].get("pubDate")

                        if pubDate:
                             try:
                                 published_at = datetime.strptime(pubDate, "%Y-%m-%dT%H:%M:%SZ")
                             except ValueError:
                                 # Try another common format or just fallback
                                 try:
                                     published_at = datetime.strptime(pubDate, "%Y-%m-%d %H:%M:%S")
                                 except:
                                     print(f"Warning: Failed to parse pubDate: {pubDate}. Using now().")
                                     published_at = datetime.now()
                        else:
                            # Final fallback
                            print("Warning: No date found. Using now().")
                            published_at = datetime.now()

                    print(f"  URL: {link}")
                    print(f"  Summary: {summary_text}")
                    print(f"  Keywords: {keywords}")
                    print(f"  Published At: {published_at}")

                except json.JSONDecodeError:
                    print("  Error: LLM returned invalid JSON.")
                    continue
                except Exception as e:
                    print(f"  Error during LLM generation: {e}")
                    continue

                # Insert into DB
                try:
                    metadata = item.copy()
                    if "link" in metadata: del metadata["link"] # Remove redundant link
                    
                    cursor.execute("""
                        INSERT INTO data (source, title, keywords, summary, url, hash, metadata, published_at)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    """, (
                        "yahoo_finance",
                        title,
                        keywords,
                        summary_text,
                        link,
                        url_hash,
                        json.dumps(metadata),
                        published_at
                    ))
                    print(f"  Saved to DB.")
                except Exception as e:
                     print(f"  Error saving to DB: {e}")

        except Exception as e:
            print(f"Error processing ticker {ticker_symbol}: {e}")

    cursor.close()
    conn.close()

def load_config():
    try:
        with open("aiDB_config.json", "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        print("Config file not found. Using defaults.")
        # Default fallback
        return {"yahoo_targets": ["2330.TW", "NVDA", "TSM"]} 

if __name__ == "__main__":
    config = load_config()
    TARGETS = config.get("yahoo_targets", [])
    if not TARGETS:
        print("No targets found in config.")
    else:
        SKIP_DOMAINS = config.get("skip_domains", [])
        fetch_yahoo_news(TARGETS, SKIP_DOMAINS)
