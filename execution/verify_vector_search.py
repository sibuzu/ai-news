import psycopg2
import os
import sys
from dotenv import load_dotenv

# Path setup to find local modules
sys.path.append(os.getcwd())
try:
    from execution.llm_client import LLMClient
except ImportError:
    sys.path.append(os.path.join(os.getcwd(), '..'))
    from execution.llm_client import LLMClient

load_dotenv()

def get_db_connection():
    return psycopg2.connect(
        dbname=os.getenv("DB_NAME", "ai_news"),
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD", "password"),
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5432")
    )

def verify():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        # 1. Check embeddings count
        cursor.execute("SELECT count(*) FROM data WHERE embedding IS NOT NULL;")
        total_embeddings = cursor.fetchone()[0]
        print(f"Total records with embeddings: {total_embeddings}")

        # Show recently added
        print("\n=== Recent items with embeddings ===")
        cursor.execute("SELECT title, published_at FROM data WHERE embedding IS NOT NULL ORDER BY id DESC LIMIT 5;")
        for row in cursor.fetchall():
            print(f" - {row[0]} ({row[1]})")

        # 2. Vector Search
        query = "TSMC earning"
        print(f"\n=== Performing vector search for: '{query}' ===")
        
        llm = LLMClient()
        print("Generating embedding for query...")
        query_vec = llm.embed_text(query, model="embeddinggemma:300m")
        
        if not query_vec:
            print("Failed to generate query embedding.")
            return

        # Cosine distance (<=>)
        # Similarity = 1 - distance
        sql = """
            SELECT title, summary, 1 - (embedding <=> %s::vector) as similarity, published_at
            FROM data
            WHERE embedding IS NOT NULL
            ORDER BY embedding <=> %s::vector
            LIMIT 5;
        """
        cursor.execute(sql, (query_vec, query_vec))
        results = cursor.fetchall()
        
        print(f"\nTop 5 Results for '{query}':")
        for title, summary, sim, pub_at in results:
            print(f"[{sim:.4f}] {title} ({pub_at})")
            # print(f"       {summary[:100]}...")

        cursor.close()
        conn.close()
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    verify()
