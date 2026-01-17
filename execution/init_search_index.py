
import psycopg2
import os
import logging
from dotenv import load_dotenv

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def get_db_connection():
    """Establish database connection using environment variables."""
    # Try to load .env if not in docker environment
    try:
        load_dotenv()
    except Exception:
        pass

    try:
        return psycopg2.connect(
            dbname=os.getenv("DB_NAME", "ai_news"),
            user=os.getenv("DB_USER", "postgres"),
            password=os.getenv("DB_PASSWORD", "password"),
            host=os.getenv("DB_HOST", "localhost"),
            port=os.getenv("DB_PORT", "5432")
        )
    except Exception as e:
        logging.error(f"Failed to connect to DB: {e}")
        return None

def init_search_optimization():
    conn = get_db_connection()
    if not conn:
        return

    conn.autocommit = True
    cursor = conn.cursor()

    try:
        logging.info("Starting Search Optimization Initialization...")

        # 1. Enable pgvector extension
        logging.info("1. Enabling 'vector' extension...")
        cursor.execute("CREATE EXTENSION IF NOT EXISTS vector;")
        
        # 2. Add embedding column if not exists
        # Model: embeddinggemma:300m -> Dimension: 768
        logging.info("2. Adding 'embedding' column (vector(768))...")
        cursor.execute("ALTER TABLE data ADD COLUMN IF NOT EXISTS embedding vector(768);")

        # 3. Create Time-based Index (B-tree) on published_at
        logging.info("3. Creating B-tree index on 'published_at'...")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_data_published_at ON data USING btree (published_at DESC);")

        # 4. Create Vector Index (HNSW) on embedding
        # access method: vector_cosine_ops (Cosine Similarity)
        logging.info("4. Creating HNSW index on 'embedding'...")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_data_embedding_hnsw ON data USING hnsw (embedding vector_cosine_ops);")

        logging.info("Search Optimization Initialization Completed Successfully!")

    except Exception as e:
        logging.error(f"Error during initialization: {e}")
    finally:
        cursor.close()
        conn.close()

if __name__ == "__main__":
    init_search_optimization()
