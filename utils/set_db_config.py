import os
import json
import psycopg2
import re
from configparser import ConfigParser

# Configuration / Schema Definition
TABLES = {
    "config": """
        CREATE TABLE IF NOT EXISTS config (
            key TEXT PRIMARY KEY,
            value JSONB NOT NULL,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """,
    "domains": """
        CREATE TABLE IF NOT EXISTS domains (
            domain TEXT PRIMARY KEY,
            type TEXT NOT NULL, -- 'pw', 'skip'
            metadata JSONB DEFAULT '{}'::jsonb,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """
}

def get_db_connection():
    """Establish database connection using environment variables."""
    # Use load_dotenv logic if not already running in an env where these are set
    # but for simplicity, we assume .env handling happens or we read manually here
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except ImportError:
        pass

    return psycopg2.connect(
        dbname=os.getenv("DB_NAME", "ai_news"),
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD", "password"),
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5432")
    )

def setup_tables(cursor):
    """Create tables if they don't exist."""
    print("Setting up tables...")
    for table_name, ddl in TABLES.items():
        print(f"  Creating/Checking table: {table_name}")
        cursor.execute(ddl)

def load_json_file(filepath):
    """Load JSON content."""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        print(f"Error reading {filepath}: {e}")
        return None

def parse_domain_file(filepath, domain_type):
    """
    Parses a markdown-style domain list.
    Format: "- domain.com (Comment)"
    Returns list of dicts: {'domain': '...', 'type': '...', 'metadata': {'comment': '...'}}
    """
    entries = []
    if not os.path.exists(filepath):
        print(f"Warning: File not found {filepath}")
        return entries
        
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line.startswith("- "):
                    # Remove "- "
                    content = line[2:].strip()
                    
                    # Split domain and comment
                    # Assumption: domain is the first word
                    parts = content.split(' ', 1)
                    domain = parts[0]
                    comment = ""
                    
                    if len(parts) > 1:
                        comment = parts[1].strip("()")
                    
                    if domain:
                        entries.append({
                            "domain": domain,
                            "type": domain_type,
                            "metadata": {"comment": comment}
                        })
    except Exception as e:
        print(f"Error parsing {filepath}: {e}")
        
    return entries

def main():
    conn = None
    try:
        conn = get_db_connection()
        conn.autocommit = False # Use transaction
        cursor = conn.cursor()
        
        # 1. Setup Schema
        setup_tables(cursor)
        
        # 2. Process Config (aiDB_config.json)
        print("\nProcessing aiDB_config.json...")
        config_data = load_json_file("utils/ai_news_config.json")
        if config_data:
            # Flatten or store as single blob? 
            # Plan says: key/value. Let's store top-level keys as separate rows
            # or the whole thing as one 'main_config'? 
            # Storing components allows granular updates.
            
            # Upsert logic
            for key, val in config_data.items():
                print(f"  Upserting config key: {key}")
                cursor.execute("""
                    INSERT INTO config (key, value, updated_at)
                    VALUES (%s, %s, CURRENT_TIMESTAMP)
                    ON CONFLICT (key) 
                    DO UPDATE SET value = EXCLUDED.value, updated_at = CURRENT_TIMESTAMP;
                """, (key, json.dumps(val)))
        
        # 3. Process Domains
        print("\nProcessing Domains...")
        
        # 3a. Clear existing explicit overwrites? 
        # User said "OVERWRITE pg TABLE", so we should truncate or delete relevant types
        # But maybe we want safe upsert? "Set_db_config" implies setting state.
        # Let's TRUNCATE to verify syncing.
        print("  Truncating domains table to ensure clean state...")
        cursor.execute("TRUNCATE TABLE domains;")
        
        domain_files = [
            ("utils/pw_domains.md", "pw"),
            ("utils/skip_domains.md", "skip")
        ]
        
        total_domains = 0
        for fname, dtype in domain_files:
            print(f"  Reading {fname} ({dtype})...")
            entries = parse_domain_file(fname, dtype)
            
            for entry in entries:
                cursor.execute("""
                    INSERT INTO domains (domain, type, metadata, updated_at)
                    VALUES (%s, %s, %s, CURRENT_TIMESTAMP)
                    ON CONFLICT (domain) 
                    DO UPDATE SET type = EXCLUDED.type, metadata = EXCLUDED.metadata, updated_at = CURRENT_TIMESTAMP;
                """, (entry['domain'], entry['type'], json.dumps(entry['metadata'])))
            
            count = len(entries)
            print(f"    Inserted {count} entries.")
            total_domains += count
            
        conn.commit()
        print(f"\nSuccess! DB Config synced. Total domains: {total_domains}")
        
    except Exception as e:
        if conn:
            conn.rollback()
        print(f"\nFAILED: {e}")
    finally:
        if conn:
            conn.close()

if __name__ == "__main__":
    main()
