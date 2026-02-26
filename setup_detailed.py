#!/usr/bin/env python3
"""
setup_detailed.py

Detailed setup: drops and recreates tables with a richer schema (phone, date of birth,
gender, timestamps, country), populates with UK/London sample data via Faker (en_GB),
and updates latitude/longitude using the postcodes.io API.

Uses psycopg2 for database connections, cursor execution and commits. Database
credentials are loaded from environment variables (see .env.example).

Professor Stephen Hallett, 27/2/2026
"""

import os
import random
import time
from typing import Dict, List, Tuple

import psycopg2
from psycopg2 import sql
import requests
from faker import Faker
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

# Initialise Faker with UK locale
fake = Faker('en_GB')

# London postcodes (valid with postcodes.io) for UK/London address examples
VALID_POSTCODES = [
    "SW1A 1AA", "W1A 1AA", "E1 6AN", "EC1A 1BB", "SE1 0AA",
    "NW1 6XE", "SE1 7PB", "SW7 2DD", "SE10 8XJ", "SW1W 0NY",
    "E14 5AB", "WC2H 9JQ", "N1C 4QP", "SE1 9GF", "W2 2UH",
]

def get_valid_postcode() -> str:
    """Return a random valid UK postcode from our list."""
    return random.choice(VALID_POSTCODES)

def create_tables(conn) -> None:
    """Create the necessary tables (drop existing first)."""
    with conn.cursor() as cur:
        # Drop existing tables
        cur.execute("""
            DROP TABLE IF EXISTS addresses CASCADE;
            DROP TABLE IF EXISTS customers CASCADE;
        """)
        
        # Create customers table (rich schema)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS customers (
                customer_id SERIAL PRIMARY KEY,
                first_name VARCHAR(50) NOT NULL,
                last_name VARCHAR(50) NOT NULL,
                email VARCHAR(100) UNIQUE NOT NULL,
                phone_number VARCHAR(20) NOT NULL,
                date_of_birth DATE NOT NULL,
                gender VARCHAR(10) NOT NULL,
                created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create addresses table (includes country)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS addresses (
                address_id SERIAL PRIMARY KEY,
                customer_id INTEGER REFERENCES customers(customer_id),
                address_type VARCHAR(20) NOT NULL,
                line1 VARCHAR(100) NOT NULL,
                line2 VARCHAR(100),
                city VARCHAR(50) NOT NULL,
                county VARCHAR(50) NOT NULL,
                postcode VARCHAR(10) NOT NULL,
                country VARCHAR(50) NOT NULL,
                latitude DECIMAL(9,6),
                longitude DECIMAL(9,6)
            )
        """)
        
        conn.commit()

def generate_dummy_data(num_records: int = 50) -> Tuple[List[Dict], List[Dict]]:
    """Generate dummy customer and address data using Faker (UK/London)."""
    customers = []
    addresses = []
    
    for i in range(num_records):
        # Generate customer data
        first_name = fake.first_name()
        last_name = fake.last_name()
        email = fake.email()
        phone = fake.phone_number()
        dob = fake.date_of_birth(minimum_age=18, maximum_age=80)
        gender = random.choice(['Male', 'Female', 'Other'])
        
        customer = {
            'first_name': first_name,
            'last_name': last_name,
            'email': email,
            'phone_number': phone,
            'date_of_birth': dob.strftime('%Y-%m-%d'),
            'gender': gender
        }
        customers.append(customer)
        
        # Generate address data (UK/London style, valid London postcode)
        address = {
            'customer_id': i + 1,
            'address_type': random.choice(['Home', 'Work', 'Shipping']),
            'line1': fake.street_address().split('\n')[0],
            'line2': fake.secondary_address() if random.random() > 0.5 else None,
            'city': 'London',
            'county': 'Greater London',
            'postcode': get_valid_postcode(),
            'country': 'United Kingdom'
        }
        addresses.append(address)
    
    return customers, addresses

def insert_data(conn, customers: List[Dict], addresses: List[Dict]) -> None:
    """Insert the generated data into the database."""
    with conn.cursor() as cur:
        # Insert customers
        for customer in customers:
            cur.execute("""
                INSERT INTO customers (first_name, last_name, email, phone_number, date_of_birth, gender)
                VALUES (%(first_name)s, %(last_name)s, %(email)s, %(phone_number)s, %(date_of_birth)s, %(gender)s)
                ON CONFLICT (email) DO NOTHING
                RETURNING customer_id
            """, customer)
        
        # Insert addresses
        for address in addresses:
            cur.execute("""
                INSERT INTO addresses (customer_id, address_type, line1, line2, city, county, postcode, country)
                VALUES (%(customer_id)s, %(address_type)s, %(line1)s, %(line2)s, %(city)s, %(county)s, %(postcode)s, %(country)s)
                ON CONFLICT DO NOTHING
            """, address)
        
        conn.commit()

def update_postcode_locations(conn) -> None:
    """Update address locations using the postcodes.io API."""
    with conn.cursor() as cur:
        cur.execute("SELECT address_id, postcode FROM addresses WHERE latitude IS NULL")
        addresses = cur.fetchall()
        
        for address_id, postcode in addresses:
            try:
                # Clean the postcode by removing extra spaces and converting to uppercase
                clean_postcode = ' '.join(postcode.split()).upper()
                
                response = requests.get(f"https://api.postcodes.io/postcodes/{clean_postcode}")
                
                if response.status_code == 200:
                    data = response.json()['result']
                    latitude = data['latitude']
                    longitude = data['longitude']
                    
                    cur.execute("""
                        UPDATE addresses 
                        SET latitude = %s, longitude = %s 
                        WHERE address_id = %s
                    """, (latitude, longitude, address_id))
                    
                    conn.commit()
                    print(f"Updated location for postcode: {clean_postcode}")
                    time.sleep(0.1)  # Rate limiting to be nice to the API
                else:
                    print(f"Failed to get location for postcode: {clean_postcode}")
                    print(f"API Response: {response.status_code} - {response.text}")
            except Exception as e:
                print(f"Error updating postcode {postcode}: {str(e)}")

def main():
    """Main function to set up the database and populate it with data."""
    try:
        # Connect to PostgreSQL
        conn = psycopg2.connect(**DB_PARAMS)
        
        # Create tables
        print("Creating tables...")
        create_tables(conn)
        
        # Generate and insert dummy data
        print("Generating and inserting dummy data...")
        customers, addresses = generate_dummy_data()
        insert_data(conn, customers, addresses)
        
        # Update postcode locations
        print("Updating postcode locations...")
        update_postcode_locations(conn)
        
        print("Setup completed successfully!")
        
    except Exception as e:
        print(f"An error occurred: {str(e)}")
    finally:
        if 'conn' in locals():
            conn.close()

if __name__ == "__main__":
    main()
