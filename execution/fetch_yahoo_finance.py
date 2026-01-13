import os
import yfinance as yf
from datetime import datetime
import psycopg2
import json
from dotenv import load_dotenv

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

def ensure_source_exists(cursor, name, source_type="web", base_url="https://finance.yahoo.com"):
    cursor.execute("INSERT INTO sources (name, type, base_url) VALUES (%s, %s, %s) ON CONFLICT (name) DO NOTHING RETURNING id;", (name, source_type, base_url))
    row = cursor.fetchone()
    if row:
        return row[0]
    else:
        cursor.execute("SELECT id FROM sources WHERE name = %s;", (name,))
        result = cursor.fetchone()
        return result[0] if result else None

def fetch_news(tickers):
    conn = get_db_connection()
    conn.autocommit = True
    cursor = conn.cursor()

    source_id = ensure_source_exists(cursor, "Yahoo Finance")
    if not source_id:
        print("Error: Could not get Source ID for Yahoo Finance")
        return

    for ticker_symbol in tickers:
        print(f"Fetching news for {ticker_symbol}...")
        try:
            ticker = yf.Ticker(ticker_symbol)
            news = ticker.news
            
            for item in news:
                title = item.get("title")
                link = item.get("link")
                
                # yfinance news structure can be nested in 'content'
                if not title and "content" in item:
                    content_data = item["content"]
                    title = content_data.get("title")
                    link = content_data.get("clickThroughUrl") or content_data.get("canonicalUrl")

                # Ensure title and link are strings (handles cases where they might be dicts or other objects)
                if title: title = str(title)
                if link: link = str(link)

                publisher = item.get("publisher")
                published = item.get("providerPublishTime") # timestamp
                uuid = item.get("uuid")
                
                # Check for existing item by URL
                cursor.execute("SELECT 1 FROM items WHERE url = %s", (link,))
                if cursor.fetchone():
                    # print(f"Skipping duplicate: {title}")
                    continue

                published_dt = datetime.fromtimestamp(published) if published else datetime.now()
                
                # Insert
                cursor.execute("""
                    INSERT INTO items (source_id, title, url, content, published_at, metadata)
                    VALUES (%s, %s, %s, %s, %s, %s)
                """, (
                    source_id,
                    title,
                    link,
                    "", # Content empty initially
                    published_dt,
                    json.dumps({"ticker": ticker_symbol, "publisher": publisher, "uuid": uuid})
                ))
                print(f"Saved: {title} ({ticker_symbol})")
                
        except Exception as e:
            print(f"Error fetching for {ticker_symbol}: {e}")

    cursor.close()
    conn.close()

def load_config():
    try:
        with open("aiDB_config.json", "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        print("Config file not found. Using defaults.")
        return {"yahoo_targets": ["AAPL", "NVDA", "TSM", "2330.TW", "MSFT", "GOOGL"]}

if __name__ == "__main__":
    config = load_config()
    TARGETS = config.get("yahoo_targets", [])
    fetch_news(TARGETS)
