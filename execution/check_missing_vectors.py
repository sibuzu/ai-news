import os
import psycopg2
from dotenv import load_dotenv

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

def check_missing():
    conn = get_db_connection()
    if not conn:
        print("Failed to connect to database.")
        return

    try:
        cursor = conn.cursor()
        
        # Query: Not Paywalled AND No Embedding
        query = """
            SELECT id, title, summary, url, paywalled
            FROM data 
            WHERE embedding IS NULL 
              AND (paywalled IS FALSE OR paywalled IS NULL);
        """
        cursor.execute(query)
        rows = cursor.fetchall()
        
        print(f"[{len(rows)}] Items found with No Embedding and Paywalled=False:")
        print("-" * 60)
        
        missing_summary_count = 0
        
        for row in rows:
            item_id, title, summary, url, pw = row
            has_summary = bool(summary and summary.strip())
            
            if not has_summary:
                missing_summary_count += 1
            
            # Print first 10 items or just summary stats?
            # User wants to know "Find out", so listing some details is good.
            summary_status = "OK" if has_summary else "EMPTY/NULL"
            print(f"ID: {item_id} | PW: {pw} | Summary: {summary_status}")
            print(f"  Title: {title}")
            print(f"  URL: {url}")
            print("-" * 60)

        print(f"\nAnalysis:")
        print(f"Total Missing Vectors (PW=False): {len(rows)}")
        print(f"of which have Empty/Null Summary: {missing_summary_count}")
        
    except Exception as e:
        print(f"Error checking stats: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    check_missing()
