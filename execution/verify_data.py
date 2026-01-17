import os
import psycopg2
from dotenv import load_dotenv
import json

load_dotenv()

DB_NAME = os.getenv("DB_NAME", "ai_news")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "password")
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")

def verify_data():
    try:
        conn = psycopg2.connect(
            dbname=DB_NAME,
            user=DB_USER,
            password=DB_PASSWORD,
            host=DB_HOST,
            port=DB_PORT
        )
        cursor = conn.cursor()
        
        cursor.execute("SELECT id, title, summary, keywords, published_at FROM data ORDER BY created_at DESC LIMIT 3;")
        rows = cursor.fetchall()
        
        print(f"Found {len(rows)} recent items.")
        for row in rows:
            print("-" * 40)
            print(f"ID: {row[0]}")
            print(f"Title: {row[1]}")
            print(f"Published: {row[4]}")
            print(f"Keywords: {row[3]}")
            print(f"Summary: {row[2][:200]}...") # Truncate summary
            
        cursor.close()
        conn.close()
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    verify_data()
