import os
import logging
import psycopg2
from dotenv import load_dotenv

# Configure logging
logger = logging.getLogger(__name__)

load_dotenv()

class PGDatabase:
    """Helper class for PostgreSQL database operations."""
    
    def __init__(self, host=None, database=None, user=None, password=None, port=5432):
        self.params = {
            'host': host or os.getenv("DB_HOST"),
            'database': database or os.getenv("DB_NAME"),
            'user': user or os.getenv("DB_USER"),
            'password': password or os.getenv("DB_PASSWORD"),
            'port': port or os.getenv("DB_PORT", 5432)
        }
        self.connection = None
        self.cursor = None

    def connect(self):
        """Establish database connection."""
        try:
            self.connection = psycopg2.connect(**self.params)
            self.connection.autocommit = True
            self.cursor = self.connection.cursor()
            return True
        except Exception as e:
            logger.error(f"Database connection error: {e}")
            return False

    def execute_query(self, query: str, args: tuple = ()):
        """Execute a single SQL query."""
        if not self.connection:
            if not self.connect():
                return False
        
        try:
            self.cursor.execute(query, args)
            return True
        except Exception as e:
            logger.error(f"Query execution error: {e}")
            return False

    def close(self):
        """Close the database connection."""
        if self.cursor:
            self.cursor.close()
        if self.connection:
            self.connection.close()
            logger.info("Database connection closed.")
