import os
import time
import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
from dotenv import load_dotenv

load_dotenv()

DB_NAME = os.getenv("DB_NAME", "aidb")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "password")
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")

# Embedding dimension matching the model we plan to use (e.g., nomic-embed-text is 768)
EMBEDDING_DIM = 768 

def get_base_connection():
    """Connect to the default 'postgres' database to create the new database."""
    return psycopg2.connect(
        dbname="postgres",
        user=DB_USER,
        password=DB_PASSWORD,
        host=DB_HOST,
        port=DB_PORT
    )

def get_db_connection():
    """Connect to the project database."""
    return psycopg2.connect(
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
        host=DB_HOST,
        port=DB_PORT
    )

def create_database():
    """Create the database if it does not exist."""
    print(f"Checking if database '{DB_NAME}' exists...")
    conn = get_base_connection()
    conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
    cursor = conn.cursor()
    
    try:
        cursor.execute(f"SELECT 1 FROM pg_database WHERE datname = '{DB_NAME}';")
        exists = cursor.fetchone()
        if not exists:
            print(f"Creating database '{DB_NAME}'...")
            cursor.execute(f"CREATE DATABASE {DB_NAME};")
            print(f"Database '{DB_NAME}' created.")
        else:
            print(f"Database '{DB_NAME}' already exists.")
    except Exception as e:
        print(f"Error creating database: {e}")
    finally:
        cursor.close()
        conn.close()

def init_schema():
    """Initialize tables and extensions."""
    print(f"Initializing schema for '{DB_NAME}'...")
    conn = get_db_connection()
    conn.autocommit = True
    cursor = conn.cursor()

    try:
        # Enable pgvector extension
        print("Enabling 'vector' extension...")
        cursor.execute("CREATE EXTENSION IF NOT EXISTS vector;")
        
        # Sources Table
        print("Creating table 'sources'...")
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sources (
                id SERIAL PRIMARY KEY,
                name TEXT NOT NULL UNIQUE,
                type TEXT NOT NULL,
                base_url TEXT,
                config JSONB DEFAULT '{}'::jsonb,
                created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
            );
        """)

        # Items Table
        print("Creating table 'items'...")
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS items (
                id SERIAL PRIMARY KEY,
                source_id INTEGER REFERENCES sources(id),
                title TEXT,
                url TEXT,
                content TEXT,
                published_at TIMESTAMP WITH TIME ZONE,
                hash TEXT UNIQUE,
                metadata JSONB DEFAULT '{}'::jsonb,
                created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
            );
        """)

        # Summaries Table
        print("Creating table 'summaries'...")
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS summaries (
                id SERIAL PRIMARY KEY,
                item_id INTEGER REFERENCES items(id) ON DELETE CASCADE,
                summary TEXT NOT NULL,
                model_name TEXT,
                created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
            );
        """)

        # Vectors Table
        print(f"Creating table 'vectors' with dimension {EMBEDDING_DIM}...")
        cursor.execute(f"""
            CREATE TABLE IF NOT EXISTS vectors (
                id SERIAL PRIMARY KEY,
                item_id INTEGER REFERENCES items(id) ON DELETE CASCADE,
                embedding vector({EMBEDDING_DIM}),
                model_name TEXT,
                created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
            );
        """)

        # HNSW Index for vectors
        print("Creating HNSW index on 'vectors'...")
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS vectors_embedding_idx 
            ON vectors USING hnsw (embedding vector_cosine_ops);
        """)

        print("Schema initialization complete.")

    except Exception as e:
        print(f"Error initializing schema: {e}")
    finally:
        cursor.close()
        conn.close()

if __name__ == "__main__":
    create_database()
    # Tiny sleep to ensure DB is ready if just created (usually not needed but safe)
    time.sleep(1)
    init_schema()
