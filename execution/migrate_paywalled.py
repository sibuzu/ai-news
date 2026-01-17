import psycopg2
from dotenv import load_dotenv
import os

load_dotenv()

DB_NAME = os.getenv("DB_NAME", "ai_news")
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

def migrate():
    print("Starting migration: Add 'paywalled' column...")
    conn = get_db_connection()
    conn.autocommit = True
    cursor = conn.cursor()

    try:
        # Check if column exists
        cursor.execute("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name='data' AND column_name='paywalled';
        """)
        if cursor.fetchone():
            print("Column 'paywalled' already exists.")
        else:
            print("Adding column 'paywalled'...")
            cursor.execute("ALTER TABLE data ADD COLUMN paywalled BOOLEAN DEFAULT FALSE;")
            print("Column added.")
            
        # Update nulls if any (though DEFAULT handles new ones, old ones might need init if not default)
        # The ALTER TABLE with DEFAULT usually updates existing rows in Postgres 11+, but let's be safe/explicit if needed.
        # Actually, adding a column with a default value updates the table effectively.
        
        # Verify
        cursor.execute("SELECT COUNT(*) FROM data WHERE paywalled IS NULL;")
        null_count = cursor.fetchone()[0]
        if null_count > 0:
            print(f"Updating {null_count} rows with NULL paywalled to FALSE...")
            cursor.execute("UPDATE data SET paywalled = FALSE WHERE paywalled IS NULL;")
        
        print("Migration complete.")

    except Exception as e:
        print(f"Migration failed: {e}")
    finally:
        cursor.close()
        conn.close()

if __name__ == "__main__":
    migrate()
