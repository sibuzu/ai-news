import os
import psycopg2
import pandas as pd
from datetime import datetime, timedelta
import sys

# Add parent directory to path to import execution modules
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from execution.db_init import get_db_connection
from execution.llm_client import LLMClient

class DBClient:
    def __init__(self):
        self.conn = get_db_connection()
        self.llm_client = LLMClient()

    def search_news(self, query_text, days_ago, max_results):
        """
        Search news using vector similarity and time filtering.
        """
        # Calculate date range
        cutoff_date = datetime.now() - timedelta(days=days_ago)
        
        # generating embedding
        query_embedding = self.llm_client.embed_text(query_text)
        if not query_embedding:
            return []

        cursor = self.conn.cursor()
        
        try:
            # Vector search query
            # We join data and vectors. 
            # Note: This assumes vectors table assumes 1:1 or N:1 relation and we want the most relevant chunk.
            # If multiple chunks per doc, we might get duplicates. 
            sql = """
                SELECT 
                    d.title,
                    d.published_at,
                    d.keywords,
                    d.url,
                    d.source,
                    d.summary
                FROM data d
                JOIN vectors v ON d.id = v.data_id
                WHERE d.published_at >= %s
                ORDER BY v.embedding <-> %s::vector
                LIMIT %s;
            """
            
            cursor.execute(sql, (cutoff_date, query_embedding, max_results))
            results = cursor.fetchall()
            
            news_items = []
            seen_urls = set()
            
            for row in results:
                title, date, keywords, url, source, summary = row
                
                # Basic deduplication by URL
                if url in seen_urls:
                    continue
                seen_urls.add(url)
                
                news_items.append({
                    "title": title,
                    "date": date.strftime("%Y-%m-%d") if date else "N/A",
                    "keywords": ", ".join(keywords) if keywords else "",
                    "url": url,
                    "source": source,
                    "summary": summary
                })
                
            return news_items
            
        except Exception as e:
            print(f"Error executing search: {e}")
            return []
        finally:
            cursor.close()

    def close(self):
        self.conn.close()
