
import psycopg2
import os
import logging
import requests
import json
from time import sleep
import sys
from bs4 import BeautifulSoup
from dotenv import load_dotenv

# Ensure we can import from local execution module
sys.path.append(os.getcwd())
# Ensure we can import from local execution module
sys.path.append(os.getcwd())
try:
    from execution.fetch_common import fetch_html, extract_text_from_html
    from execution.llm_client import LLMClient
except ImportError:
    # Fallback if running from within execution dir
    sys.path.append(os.path.join(os.getcwd(), '..'))
    from execution.fetch_common import fetch_html, extract_text_from_html
    from execution.llm_client import LLMClient

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# Global LLM Client
llm_client = LLMClient()

def get_db_connection():
    try:
        load_dotenv()
    except Exception:
        pass

    return psycopg2.connect(
        dbname=os.getenv("DB_NAME", "ai_news"),
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD", "password"),
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5432")
    )

def generate_embedding(text, model="embeddinggemma:300m"):
    """
    Call LLMClient to generate embedding for the given text.
    """
    return llm_client.embed_text(text, model=model)



def backfill_embeddings(batch_size=50): # Reduce batch size as fetching takes time
    conn = get_db_connection()
    if not conn:
        return

    try:
        logging.info("Starting Embedding Backfill (with URL fetch)...")
        
        while True:
            cursor = conn.cursor()
            
            # 1. Fetch items with NULL embedding and NOT paywalled
            cursor.execute("""
                SELECT id, title, summary, url 
                FROM data 
                WHERE embedding IS NULL 
                  AND (paywalled IS FALSE OR paywalled IS NULL)
                  AND (summary IS NOT NULL AND summary != '')
                ORDER BY published_at DESC 
                LIMIT %s;
            """, (batch_size,))
            
            rows = cursor.fetchall()
            if not rows:
                logging.info("No more items needing embeddings. Backfill complete.")
                break
            
            logging.info(f"Processing batch of {len(rows)} items...")
            
            updates = []
            for row in rows:
                item_id, title, summary, item_url = row
                
                # Use Summary directly, no URL fetch
                text_part = summary or ""

                # Construct text for embedding: Title + Summary
                text_content = f"Title: {title or ''}\nContent: {text_part}"
                
                if not text_content.strip():
                    logging.warning(f"Item {item_id} has empty content, skipping calculation.")
                    continue

                vector = generate_embedding(text_content)
                if vector:
                    updates.append((vector, item_id))
                else:
                    logging.error(f"Failed to generate embedding for item {item_id}")

            # 2. Update DB
            if updates:
                for vec, iid in updates:
                    cursor.execute("UPDATE data SET embedding = %s WHERE id = %s", (vec, iid))
                
                conn.commit()
                logging.info(f"Committed {len(updates)} embeddings.")
            else:
                logging.info("No successful embeddings generated in this batch.")
            
            cursor.close()

    except Exception as e:
        logging.error(f"Error during backfill: {e}")
        if conn:
            conn.rollback()
    finally:
        if conn:
            conn.close()
        
        # sleep for 1 seconds
        sleep(1)

if __name__ == "__main__":
    backfill_embeddings()
