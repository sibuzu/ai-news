import os
import requests
import xml.etree.ElementTree as ET
from datetime import datetime
from email.utils import parsedate_to_datetime
import psycopg2
import json
from urllib.parse import quote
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

def ensure_source_exists(cursor, name, source_type="web", base_url="https://news.google.com"):
    cursor.execute("INSERT INTO sources (name, type, base_url) VALUES (%s, %s, %s) ON CONFLICT (name) DO NOTHING RETURNING id;", (name, source_type, base_url))
    row = cursor.fetchone()
    if row:
        return row[0]
    else:
        cursor.execute("SELECT id FROM sources WHERE name = %s;", (name,))
        result = cursor.fetchone()
        return result[0] if result else None

def fetch_google_news(keywords):
    conn = get_db_connection()
    conn.autocommit = True
    cursor = conn.cursor()

    source_id = ensure_source_exists(cursor, "Google News")

    for keyword in keywords:
        print(f"Fetching Google News for '{keyword}'...")
        encoded_keyword = quote(keyword)
        rss_url = f"https://news.google.com/rss/search?q={encoded_keyword}&hl=zh-TW&gl=TW&ceid=TW:zh-Hant"
        
        try:
            response = requests.get(rss_url, timeout=10)
            if response.status_code != 200:
                print(f"Failed to fetch RSS for {keyword}: {response.status_code}")
                continue
            
            # content is XML
            root = ET.fromstring(response.content)
            
            # Iterate over items
            # Structure: channel -> item -> title, link, pubDate, description, source
            channel = root.find("channel")
            if channel is None: 
                continue

            for item in channel.findall("item"):
                title = item.find("title").text if item.find("title") is not None else "No Title"
                link = item.find("link").text if item.find("link") is not None else ""
                pub_date_str = item.find("pubDate").text if item.find("pubDate") is not None else ""
                
                if not link:
                    continue

                # Check duplicate
                cursor.execute("SELECT 1 FROM items WHERE url = %s", (link,))
                if cursor.fetchone():
                    continue
                
                # Parse date (RFC 822)
                try:
                    published_dt = parsedate_to_datetime(pub_date_str)
                except:
                    published_dt = datetime.now()
                
                # Insert
                cursor.execute("""
                    INSERT INTO items (source_id, title, url, content, published_at, metadata)
                    VALUES (%s, %s, %s, %s, %s, %s)
                """, (
                    source_id,
                    title,
                    link,
                    "", # Content empty
                    published_dt,
                    json.dumps({"keyword": keyword, "rss_source": "Google News"})
                ))
                print(f"Saved: {title}")

        except Exception as e:
            print(f"Error fetching for {keyword}: {e}")

    cursor.close()
    conn.close()

def load_config():
    try:
        with open("aiDB_config.json", "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        print("Config file not found. Using defaults.")
        return {"google_keywords": ["人工智慧", "台積電", "NVIDIA", "加密貨幣", "生成式AI"]}

if __name__ == "__main__":
    config = load_config()
    KEYWORDS = config.get("google_keywords", [])
    fetch_google_news(KEYWORDS)
