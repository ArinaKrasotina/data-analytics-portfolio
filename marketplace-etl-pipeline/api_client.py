import logging
import requests
from typing import List, Dict

# Configure logging
logger = logging.getLogger(__name__)

BASE_URL = "http://final-project.simulative.ru/data"

def get_data_for_date(date: str) -> List[Dict]:
    """
    Fetch sales data from the remote API for a specific date.
    
    Args:
        date: Date string in 'YYYY-MM-DD' format.
    Returns:
        A list of dictionaries containing raw sales data.
    """
    params = {"date": date}
    
    try:
        response = requests.get(BASE_URL, params=params, timeout=30)
        response.raise_for_status()
        
        data = response.json()
        
        if not data:
            logger.warning(f"No data received from API for {date}")
            return []
            
        return data
        
    except requests.exceptions.RequestException as e:
        logger.error(f"API request failed for {date}: {e}")
        raise

if __name__ == "__main__":
    # Configure basic logging for standalone testing
    logging.basicConfig(level=logging.INFO)
    try:
        sample_data = get_data_for_date("2023-01-01")
        print(f"Received {len(sample_data)} records. First 3: {sample_data[:3]}")
    except Exception as e:
        print(f"Test failed: {e}")
