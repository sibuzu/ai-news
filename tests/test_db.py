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
        self.db_name = os.getenv("DB_NAME", "aidb")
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

    def test_vector_extension(self):
        """Test that vector extension is installed"""
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM pg_extension WHERE extname = 'vector';")
        self.assertIsNotNone(cursor.fetchone(), "Vector extension not found")
        cursor.close()

if __name__ == '__main__':
    unittest.main()
