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

def check_stats():
    conn = get_db_connection()
    if not conn:
        print("Failed to connect to database.")
        return

    try:
        cursor = conn.cursor()
        
        # 1. Total News
        cursor.execute("SELECT COUNT(*) FROM data;")
        total_count = cursor.fetchone()[0]
        
        # 2. Paywalled = False
        cursor.execute("SELECT COUNT(*) FROM data WHERE paywalled IS FALSE;")
        pw_false_count = cursor.fetchone()[0]
        
        # 3. Has Vector
        cursor.execute("SELECT COUNT(*) FROM data WHERE embedding IS NOT NULL;")
        vector_count = cursor.fetchone()[0]
        
        print(f"Total News: {total_count}")
        print(f"Paywalled = False: {pw_false_count}")
        print(f"Has Vector: {vector_count}")
        
    except Exception as e:
        print(f"Error checking stats: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    check_stats()
