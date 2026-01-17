import os
import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
from dotenv import load_dotenv

load_dotenv()

DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "password")
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")

def get_con():
    conn = psycopg2.connect(
        dbname="postgres",
        user=DB_USER,
        password=DB_PASSWORD,
        host=DB_HOST,
        port=DB_PORT
    )
    conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
    return conn

def migrate():
    try:
        conn = get_con()
        cursor = conn.cursor()
        
        # Check databases
        cursor.execute("SELECT datname FROM pg_database WHERE datname IN ('aidb', 'ai_news');")
        rows = cursor.fetchall()
        dbs = [row[0] for row in rows]
        
        print(f"Found databases: {dbs}")
        
        if 'aidb' in dbs:
            if 'ai_news' in dbs:
                print("Target 'ai_news' already exists. Checking if it is safe to overwrite (empty?)...")
                # Check table count in ai_news
                conn_target = psycopg2.connect(
                    dbname="ai_news",
                    user=DB_USER,
                    password=DB_PASSWORD,
                    host=DB_HOST,
                    port=DB_PORT
                )
                cur_t = conn_target.cursor()
                cur_t.execute("SELECT count(*) FROM information_schema.tables WHERE table_schema='public';")
                count = cur_t.fetchone()[0]
                conn_target.close()
                
                if count == 0:
                    print("Target 'ai_news' is empty. Dropping it to rename 'aidb'...")
                    cursor.execute("DROP DATABASE ai_news;")
                    print("Dropped 'ai_news'.")
                    print("Renaming 'aidb' to 'ai_news'...")
                    cursor.execute("ALTER DATABASE aidb RENAME TO ai_news;")
                    print("Success: Renamed 'aidb' to 'ai_news'.")
                else:
                    print(f"ERROR: Target 'ai_news' exists and has {count} tables. Aborting migration to avoid data loss.")
                    print("Please manually merge or drop 'ai_news' if you want to proceed.")
            else:
                print("Renaming 'aidb' to 'ai_news'...")
                cursor.execute("ALTER DATABASE aidb RENAME TO ai_news;")
                print("Success: Renamed 'aidb' to 'ai_news'.")
        else:
            if 'ai_news' in dbs:
                print("Source 'aidb' not found, but 'ai_news' exists. Migration might have already happened.")
            else:
                print("Neither 'aidb' nor 'ai_news' found. Nothing to do.")

        conn.close()
        
    except Exception as e:
        print(f"Migration Error: {e}")

if __name__ == "__main__":
    migrate()
