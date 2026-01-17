import unittest
import psycopg2
import os
import sys
from dotenv import load_dotenv

# Add project root to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

load_dotenv()

class TestDatabase(unittest.TestCase):
    def setUp(self):
        self.db_name = os.getenv("DB_NAME", "ai_news")
        self.db_user = os.getenv("DB_USER", "postgres")
        self.db_password = os.getenv("DB_PASSWORD", "password")
        self.db_host = os.getenv("DB_HOST", "localhost")
        self.db_port = os.getenv("DB_PORT", "5432")
        
        try:
            self.conn = psycopg2.connect(
                dbname=self.db_name,
                user=self.db_user,
                password=self.db_password,
                host=self.db_host,
                port=self.db_port
            )
        except Exception as e:
            self.fail(f"Could not connect to database: {e}")

    def tearDown(self):
        if hasattr(self, 'conn') and self.conn:
            self.conn.close()

    def test_connection(self):
        """Test simple ping"""
        cursor = self.conn.cursor()
        cursor.execute("SELECT 1;")
        result = cursor.fetchone()
        self.assertEqual(result[0], 1)
        cursor.close()

    def test_tables_exist(self):
        """Test that required tables exist"""
        required_tables = ["sources", "items", "summaries", "vectors"]
        cursor = self.conn.cursor()
        
        cursor.execute("""
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = 'public'
        """)
        rows = cursor.fetchall()
        existing_tables = [row[0] for row in rows]
        
        for table in required_tables:
            self.assertIn(table, existing_tables, f"Table {table} missing")
        
        cursor.close()

    def test_inspect_database(self):
        """Inspect and print database details requested by user"""
        cursor = self.conn.cursor()
        print("\n" + "="*50)
        print(f"I. Current Database: {self.db_name}")
        print("="*50)

        # 1. List all Databases
        print("\n[Databases]")
        cursor.execute("SELECT datname FROM pg_database WHERE datistemplate = false;")
        dbs = cursor.fetchall()
        for db in dbs:
            print(f" - {db[0]}")

        # 2. Extensions
        print("\n[Extensions]")
        cursor.execute("SELECT extname, extversion FROM pg_extension;")
        exts = cursor.fetchall()
        for ext in exts:
            print(f" - {ext[0]} (v{ext[1]})")

        # 3. Tables, Counts, and Columns
        print("\n[Tables in 'public' schema]")
        cursor.execute("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public' 
            ORDER BY table_name;
        """)
        tables = cursor.fetchall()

        if not tables:
            print(" (No tables found)")

        for table_row in tables:
            table_name = table_row[0]
            
            # Row count
            cursor.execute(f"SELECT COUNT(*) FROM {table_name};")
            count = cursor.fetchone()[0]
            print(f"\nTable: {table_name} (Rows: {count})")
            
            # Columns
            cursor.execute(f"""
                SELECT column_name, data_type, is_nullable
                FROM information_schema.columns
                WHERE table_name = '{table_name}'
                ORDER BY ordinal_position;
            """)
            columns = cursor.fetchall()
            print("  Columns:")
            for col in columns:
                print(f"   - {col[0]:<15} {col[1]:<15} (Nullable: {col[2]})")

        print("\n" + "="*50 + "\n")
        cursor.close()

if __name__ == '__main__':
    unittest.main()
