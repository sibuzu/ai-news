import os
import psycopg2
from dotenv import load_dotenv

load_dotenv()

def get_size():
    try:
        conn = psycopg2.connect(
            dbname=os.getenv("DB_NAME", "ai_news"),
            user=os.getenv("DB_USER", "postgres"),
            password=os.getenv("DB_PASSWORD", "password"),
            host=os.getenv("DB_HOST", "localhost"),
            port=os.getenv("DB_PORT", "5432")
        )
        cursor = conn.cursor()
        
        # DB Size
        cursor.execute("SELECT pg_size_pretty(pg_database_size(current_database()));")
        db_size = cursor.fetchone()[0]
        
        # Table Sizes
        cursor.execute("""
            SELECT relname, pg_size_pretty(pg_total_relation_size(relid)) 
            FROM pg_catalog.pg_statio_user_tables 
            ORDER BY pg_total_relation_size(relid) DESC;
        """)
        tables = cursor.fetchall()
        
        print(f"Database Size: {db_size}")
        print("-" * 30)
        print(f"{'Table':<20} | {'Size':<10}")
        print("-" * 30)
        for name, size in tables:
            print(f"{name:<20} | {size:<10}")
            
        cursor.close()
        conn.close()
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    get_size()
