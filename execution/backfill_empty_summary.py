import os
import sys
import json
from time import sleep

# Ensure imports work
sys.path.append(os.getcwd())

from execution.fetch_common import fetch_html, extract_text_from_html, get_db_connection
from execution.llm_client import LLMClient

def backfill_empty_summaries():
    print("Connecting to DB...")
    conn = get_db_connection()
    if not conn:
        print("DB Connection failed.")
        return

    print("Initializing LLM Client...")
    llm = LLMClient()

    try:
        cursor = conn.cursor()
        
        # 1. Find items
        query = """
            SELECT id, title, url 
            FROM data 
            WHERE (paywalled IS FALSE OR paywalled IS NULL)
              AND (summary IS NULL OR summary = '')
        """
        cursor.execute(query)
        rows = cursor.fetchall()
        
        if not rows:
            print("No items found with empty summaries.")
            return

        print(f"Found {len(rows)} items to repair.")
        
        for i, row in enumerate(rows):
            item_id, title, url = row
            print(f"Processing ({i+1}/{len(rows)}): ID {item_id} - {title}")
            
            # 2. Re-fetch Content
            print(f"  Fetching URL: {url}")
            html_content = fetch_html(url, timeout=30)
            
            if not html_content:
                print("  [FAIL] Failed to fetch content (Empty/Blocked). Skipping.")
                continue
                
            text_content = extract_text_from_html(html_content)
            if not text_content or len(text_content) < 200:
                 print(f"  [FAIL] Text content too short ({len(text_content) if text_content else 0} chars). Skipping.")
                 continue

            # NEW: Truncate to 10k chars to avoid OOM/Map-Reduce overhead on large files
            if len(text_content) > 10000:
                print(f"  [WARN] Text too long ({len(text_content)} chars). Truncating to 10,000 chars to avoid OOM.")
                text_content = text_content[:10000]

            # 3. Generate Summary & Keywords
            print("  Generating Summary...")
            result = llm.generate_summary(text_content, format="json", summary_instruction="繁體中文摘要")
            
            summary = ""
            keywords = []
            
            if isinstance(result, dict):
                summary = result.get("summary", "")
                keywords = result.get("keywords", [])
            else:
                 summary = str(result)
            
            if not summary:
                 print("  [FAIL] LLM failed to generate summary.")
                 continue

            # 4. Generate Embedding
            print("  Generating Embedding...")
            embed_input = f"Title: {title}\nContent: {summary}"
            embedding = llm.embed_text(embed_input)
            
            if not embedding:
                 print("  [WARN] Failed to generate embedding. Saving summary only.")
            
            # 5. Update DB
            try:
                if embedding:
                    cursor.execute("""
                        UPDATE data 
                        SET summary = %s, keywords = %s, embedding = %s 
                        WHERE id = %s
                    """, (summary, keywords, embedding, item_id))
                else:
                    cursor.execute("""
                        UPDATE data 
                        SET summary = %s, keywords = %s 
                        WHERE id = %s
                    """, (summary, keywords, item_id))
                
                conn.commit()
                print("  [SUCCESS] Update Success.")
                
            except Exception as e:
                print(f"  [FAIL] DB Update Failed: {e}")
                conn.rollback()

            # Sleep to be polite
            sleep(2)

    except Exception as e:
        print(f"Script Error: {e}")
    finally:
        if conn:
            conn.close()

if __name__ == "__main__":
    backfill_empty_summaries()
