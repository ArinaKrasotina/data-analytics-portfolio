import os
import sys
import logging
from datetime import datetime, timedelta
from typing import List, Tuple, Optional, Dict

import psycopg2
from dotenv import load_dotenv
from api_client import get_data_for_date

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

load_dotenv()

def get_db_connection():
    """Establish and return a database connection."""
    try:
        return psycopg2.connect(
            host=os.getenv("DB_HOST"),
            database=os.getenv("DB_NAME"),
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD"),
            port=os.getenv("DB_PORT", 5432)
        )
    except Exception as e:
        logger.error(f"Failed to connect to database: {e}")
        raise

def clean_row(row: Dict) -> Optional[Tuple]:
    """Validate and transform raw API record before database insertion."""
    if row.get("quantity", 0) <= 0 or row.get("price_per_item", 0) < 0:
        return None

    total_price = row["quantity"] * (
        row["price_per_item"] - row.get("discount_per_item", 0)
    )

    return (
        row["client_id"],
        row["gender"],
        row["product_id"],
        row["quantity"],
        row["price_per_item"],
        row.get("discount_per_item", 0),
        total_price,
        row["purchase_datetime"],
        row["purchase_time_as_seconds_from_midnight"]
    )

def load_day(date_str: str):
    """Fetch data for a specific date, clean it, and perform batch insertion."""
    logger.info(f"Starting ETL for date: {date_str}")

    try:
        data = get_data_for_date(date_str)
    except Exception as e:
        logger.error(f"Error fetching data for {date_str}: {e}")
        return

    rows_to_insert = []
    skipped = 0

    for row in data:
        cleaned = clean_row(row)
        if cleaned:
            rows_to_insert.append(cleaned)
        else:
            skipped += 1

    if not rows_to_insert:
        logger.info(f"No valid data to insert for {date_str}. Skipped: {skipped}")
        return

    query = """
        INSERT INTO sales (
            client_id, gender, product_id, quantity,
            price_per_item, discount_per_item, total_price,
            purchase_datetime, purchase_time_seconds
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
    """

    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.executemany(query, rows_to_insert)
        conn.commit()
        logger.info(f"Successfully loaded {len(rows_to_insert)} rows for {date_str}. Skipped: {skipped}")
    except Exception as e:
        conn.rollback()
        logger.error(f"Database error during batch insert for {date_str}: {e}")
    finally:
        conn.close()

def load_history(start_date: datetime, end_date: datetime):
    """Load data for a range of dates."""
    current = start_date
    while current <= end_date:
        load_day(current.strftime("%Y-%m-%d"))
        current += timedelta(days=1)

if __name__ == "__main__":
    yesterday = (datetime.today() - timedelta(days=1)).date()
    
    if len(sys.argv) > 1:
        command = sys.argv[1]
        if command == "daily":
            load_day(yesterday.strftime("%Y-%m-%d"))
        elif command == "history":
            load_history(datetime(2023, 1, 1), datetime(2023, 12, 31))
        else:
            logger.warning(f"Unknown command: {command}. Use 'daily' or 'history'.")
    else:
        logger.info("No command provided. Use 'python etl.py daily' or 'python etl.py history'.")
