#!/usr/bin/env python3
"""
mapper_detailed.py

Detailed mapper: fetches customer and address data from PostgreSQL and builds a rich
interactive map with Folium (marker clusters, heatmap, minimap, fullscreen, search).
Saves timestamped HTML under maps/.

Uses psycopg2 for the database connection and pandas for query results. Database
credentials are loaded from environment variables (see .env.example).

Professor Stephen Hallett, 27/2/2026
"""

import os
from datetime import datetime

import folium
import pandas as pd
import psycopg2
from folium import plugins
from folium.plugins import MarkerCluster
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

def get_customer_locations():
    """Retrieve customer and address data from the database."""
    try:
        conn = psycopg2.connect(**DB_PARAMS)
        
        # Query to get customer and address data
        query = """
            SELECT 
                c.customer_id,
                c.first_name,
                c.last_name,
                c.email,
                a.address_type,
                a.line1,
                a.line2,
                a.city,
                a.county,
                a.postcode,
                a.latitude,
                a.longitude
            FROM 
                customers c
            JOIN 
                addresses a ON c.customer_id = a.customer_id
            WHERE 
                a.latitude IS NOT NULL AND a.longitude IS NOT NULL
            ORDER BY 
                c.customer_id
        """
        
        # Load data into a pandas DataFrame
        df = pd.read_sql_query(query, conn)
        conn.close()
        
        return df
    
    except Exception as e:
        print(f"Error retrieving data from database: {str(e)}")
        return None

def create_map(customer_data):
    """Create an interactive map with customer locations (clusters, heatmap, plugins)."""
    if customer_data.empty:
        print("No customer location data available.")
        return None
    
    # Calculate the centre of the map (average of all coordinates)
    center_lat = customer_data['latitude'].mean()
    center_lon = customer_data['longitude'].mean()
    
    # Create a map centred on the average location
    m = folium.Map(
        location=[center_lat, center_lon],
        zoom_start=12,
        tiles='OpenStreetMap'
    )
    
    # Add a marker cluster to group markers when zoomed out
    marker_cluster = MarkerCluster().add_to(m)
    
    # Add markers for each customer
    for idx, row in customer_data.iterrows():
        # Create popup content with customer details
        popup_content = f"""
            <div style="font-family: Arial, sans-serif; width: 200px;">
                <h4>{row['first_name']} {row['last_name']}</h4>
                <p><strong>Email:</strong> {row['email']}</p>
                <p><strong>Address:</strong><br>
                {row['line1']}<br>
                {row['line2'] if pd.notna(row['line2']) else ''}<br>
                {row['city']}, {row['county']}<br>
                {row['postcode']}</p>
                <p><strong>Address Type:</strong> {row['address_type']}</p>
            </div>
        """
        
        # Create a marker with a popup; 'name' is used by the Search plugin
        customer_name = f"{row['first_name']} {row['last_name']}"
        folium.Marker(
            location=[row['latitude'], row['longitude']],
            popup=folium.Popup(popup_content, max_width=300),
            tooltip=customer_name,
            icon=folium.Icon(color='red', icon='info-sign'),
            name=customer_name,
        ).add_to(marker_cluster)
    
    # Add a heatmap layer to show density of customers
    heat_data = [[row['latitude'], row['longitude']] for idx, row in customer_data.iterrows()]
    plugins.HeatMap(heat_data).add_to(m)
    
    # Add a minimap for navigation
    minimap = plugins.MiniMap()
    m.add_child(minimap)
    
    # Add fullscreen option
    plugins.Fullscreen().add_to(m)
    
    # Add a search control
    plugins.Search(
        layer=marker_cluster,
        placeholder='Search for a customer...',
        collapsed=False,
        search_label='name'
    ).add_to(m)
    
    return m

def save_map(map_obj, filename='customer_locations.html'):
    """Save the map to an HTML file in maps/."""
    if map_obj:
        # Create a directory for maps if it doesn't exist
        os.makedirs('maps', exist_ok=True)
        
        # Generate filename with timestamp
        timestamp = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
        filepath = f'maps/{timestamp}_{filename}'
        
        # Save the map
        map_obj.save(filepath)
        print(f"Map saved to {filepath}")
        return filepath
    else:
        print("No map to save.")
        return None

def main():
    """Main function to create and save the customer location map."""
    print("Retrieving customer location data...")
    customer_data = get_customer_locations()
    
    if customer_data is not None and not customer_data.empty:
        print(f"Found {len(customer_data)} customer locations.")
        
        print("Creating map...")
        map_obj = create_map(customer_data)
        
        print("Saving map...")
        map_path = save_map(map_obj)
        
        if map_path:
            print(f"Map created successfully and saved to {map_path}")
            print("You can open this file in a web browser to view the interactive map.")
    else:
        print("No customer location data found in the database.")

if __name__ == "__main__":
    main()
