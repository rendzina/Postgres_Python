"""
setup_simple.py

Simple setup: connects to PostgreSQL, creates basic customers and addresses tables
(if not present), and inserts 50 fictitious UK/London records. Uses Faker (en_GB)
and London postcodes; fetches latitude/longitude via the postcodes.io API.

Uses psycopg2: the PostgreSQL database adapter for Python; used for connections,
cursor execution and commits. Database credentials from environment variables
(see .env.example).

Professor Stephen Hallett, 27/2/2026
"""

import os
import psycopg2
from faker import Faker
import random
import requests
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

# London postcodes (valid with postcodes.io) for UK/London address examples
VALID_POSTCODES = [
    "SW1A 1AA", "W1A 1AA", "E1 6AN", "EC1A 1BB", "SE1 0AA",
    "NW1 6XE", "SE1 7PB", "SW7 2DD", "SE10 8XJ", "SW1W 0NY",
    "E14 5AB", "WC2H 9JQ", "N1C 4QP", "SE1 9GF", "W2 2UH",
]

# Function to create tables
def create_tables():
    """Drop existing tables if present, then create customers and addresses tables."""
    try:
        conn = psycopg2.connect(**DB_PARAMS)
        cur = conn.cursor()
        # Drop existing tables (addresses first due to foreign key)
        cur.execute("""
            DROP TABLE IF EXISTS addresses CASCADE;
            DROP TABLE IF EXISTS customers CASCADE;
        """)
        # Create tables
        cur.execute("""
            CREATE TABLE customers (
                customer_id SERIAL PRIMARY KEY,
                first_name VARCHAR(50),
                last_name VARCHAR(50),
                email VARCHAR(100)
            )
        """)
        cur.execute("""
            CREATE TABLE addresses (
                address_id SERIAL PRIMARY KEY,
                customer_id INTEGER REFERENCES customers(customer_id),
                address_type VARCHAR(50),
                line1 VARCHAR(100),
                line2 VARCHAR(100),
                city VARCHAR(50),
                county VARCHAR(50),
                postcode VARCHAR(10),
                latitude FLOAT,
                longitude FLOAT
            )
        """)
        cur.close()
        conn.commit()
        conn.close()
        print("Tables created successfully.")
    except Exception as e:
        print(f"Error creating tables: {str(e)}")

# Function to get latitude and longitude from postcodes.io
def get_lat_lon(postcode):
    """Fetch latitude and longitude for a given postcode using the postcodes.io API."""
    try:
        response = requests.get(f"https://api.postcodes.io/postcodes/{postcode}")
        if response.status_code == 200:
            data = response.json()
            return data['result']['latitude'], data['result']['longitude']
        else:
            print(f"Error fetching data for postcode {postcode}: {response.status_code}")
            return None, None
    except Exception as e:
        print(f"Exception occurred: {str(e)}")
        return None, None

# Function to insert data
def insert_data():
    """Insert fictitious UK/London customer and address data into the database."""
    fake = Faker('en_GB')  # UK locale: UK names, addresses
    try:
        # Connect to the database
        conn = psycopg2.connect(**DB_PARAMS)
        cur = conn.cursor()
        for _ in range(50):
            # Generate customer data (UK names)
            first_name = fake.first_name()
            last_name = fake.last_name()
            email = fake.email()
            
            # Insert customer into the database
            cur.execute(
                """
                INSERT INTO customers (first_name, last_name, email)
                VALUES (%s, %s, %s) RETURNING customer_id
                """,
                (first_name, last_name, email)
            )
            customer_id = cur.fetchone()[0]
            
            # Generate address data (UK/London style)
            address_type = random.choice(['Home', 'Work'])
            line1 = fake.street_address()
            line2 = fake.secondary_address()
            city = 'London'
            county = 'Greater London'
            postcode = random.choice(VALID_POSTCODES)
            # Fetch latitude and longitude
            latitude, longitude = get_lat_lon(postcode)
            
            # Insert address into the database
            cur.execute(
                """
                INSERT INTO addresses (customer_id, address_type, line1, line2, city, county, postcode, latitude, longitude)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (customer_id, address_type, line1, line2, city, county, postcode, latitude, longitude)
            )
        cur.close()
        conn.commit()
        conn.close()
        print("Data inserted successfully.")
    except Exception as e:
        print(f"Error inserting data: {str(e)}")

# Main function
def main():
    """Main function to create tables and insert data."""
    print("Creating tables...")
    create_tables()
    print("Inserting data...")
    insert_data()

if __name__ == "__main__":
    main()
