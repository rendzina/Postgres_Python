"""
mapper_simple.py

Simple mapper: fetches customer and address data from PostgreSQL and builds a basic
interactive map with Folium (red circle markers). Saves timestamped HTML under maps/.

Uses psycopg2 for the database connection and pandas for query results. Database
credentials are loaded from environment variables (see .env.example).

Professor Stephen Hallett, 27/2/2026
"""

import os
from datetime import datetime

import folium
import pandas as pd
import psycopg2
from dotenv import load_dotenv

load_dotenv()

# Database connection parameters (from .env only; no defaults in code)
# Copy .env.example to .env and set your values (do not commit .env)
DB_PARAMS = {
    'dbname': os.getenv('DB_NAME'),
    'user': os.getenv('DB_USER'),
    'password': os.getenv('DB_PASSWORD'),
    'host': os.getenv('DB_HOST'),
    'port': os.getenv('DB_PORT'),
}

_required = [k for k, v in DB_PARAMS.items() if not v]
if _required:
    raise SystemExit(
        f"Missing env: {', '.join(_required)}. Copy .env.example to .env and set your database credentials."
    )

# Function to fetch data from the database
def fetch_data():
    """Fetch customer and address data from the database."""
    try:
        # Connect to the database
        conn = psycopg2.connect(**DB_PARAMS)
        query = """
        SELECT c.first_name, c.last_name, a.line1, a.city, a.postcode, a.latitude, a.longitude
        FROM customers c
        JOIN addresses a ON c.customer_id = a.customer_id
        WHERE a.latitude IS NOT NULL AND a.longitude IS NOT NULL
        """
        # Execute query and load data into a DataFrame
        df = pd.read_sql_query(query, conn)
        conn.close()
        return df
    except Exception as e:
        print(f"Error fetching data: {str(e)}")
        return pd.DataFrame()

# Function to create map
def create_map(data):
    """Create a simple map with customer locations as red dots."""
    # Create a map centred around the UK
    m = folium.Map(location=[54.5, -3.5], zoom_start=6)
    
    # Add red dots for each customer location
    for _, row in data.iterrows():
        folium.CircleMarker(
            location=(row['latitude'], row['longitude']),
            radius=5,
            color='red',
            fill=True,
            fill_color='red',
            fill_opacity=0.6,
            popup=f"{row['first_name']} {row['last_name']}<br>{row['line1']}<br>{row['city']}<br>{row['postcode']}"
        ).add_to(m)
    
    return m

# Main function
def main():
    """Main function to fetch data and create map."""
    print("Fetching data...")
    data = fetch_data()
    if not data.empty:
        print("Creating map...")
        map_obj = create_map(data)
        os.makedirs('maps', exist_ok=True)
        timestamp = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
        filepath = f'maps/{timestamp}_customer_map.html'
        map_obj.save(filepath)
        print(f"Map saved to {filepath}")
    else:
        print("No data available to create map.")

if __name__ == "__main__":
    main()
