# Python PostgreSQL Mapping Project

This project provides a demonstration of access and use of Postgres with Python to undertake database and mapping operations. the code uses Docker to run PostgreSQL, then Python scripts to create tables, load UK/London customer data, and build interactive maps of customer locations.

**Simple vs detailed:** The **simple** scripts use a basic schema and a straightforward mapping workflow. The **detailed** scripts use a richer schema (extra customer and address fields) and a more complex mapping solution (marker clusters, heatmap, search, etc.). Use simple for a quick run-through; then use detailed for fuller data and a richer map.

**Licence:** This project is licensed under the [Creative Commons Attribution-ShareAlike 4.0 International (CC BY-SA 4.0)](https://creativecommons.org/licenses/by-sa/4.0/). See [LICENSE](LICENSE) for the full text.

Professor Stephen Hallett, 27/2/2026

## Step 1: Docker (PostgreSQL + pgAdmin)

The files in the `docker/` folder will create a container with PostgreSQL (PostGIS) and pgAdmin.

- **Dockerfile**: Uses `postgis/postgis:18-3.6` (PostgreSQL 18 with PostGIS).
- **compose.yaml**: Defines **postgres** (port 5432, data in `docker/data`) and **pgadmin** (http://localhost:5050).
- **.env**: Credentials for Postgres and pgAdmin (do not commit if it contains secrets).

From the project root:

```bash
cd docker
docker compose up -d
```

PostgreSQL is on `localhost:5432`. Set your app’s DB name, user and password in the project’s `.env` (see below). To stop:

```bash
cd docker
docker compose down
```

## Step 2: Python scripts

All scripts read database credentials from environment variables. Copy `.env.example` to `.env` in the project root and set `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`. Do not commit `.env`.

### Simple (basic schema and map)

- **setup_simple.py** – Drops existing tables if present, creates basic `customers` and `addresses` tables, and inserts 50 UK/London records. Simple schema: customer (first_name, last_name, email), address (line1, line2, city, county, postcode, lat/lon). Fetches coordinates via postcodes.io.

You can run this script at any time, it will remove then rebuild the database files.

- **mapper_simple.py** – Reads that data and builds a basic Folium map (red circle markers, UK-centred). Saves timestamped HTML under `maps/`.

### Detailed (richer schema and map)

- **setup_detailed.py** – Drops and recreates tables with a richer schema: customers get phone_number, date_of_birth, gender, created_at, updated_at; addresses get country. Inserts 50 UK/London records and updates lat/lon via postcodes.io.

You can run this script at any time, it will remove then rebuild the database files.

- **mapper_detailed.py** – Reads the detailed data and builds an interactive map with marker clusters, heatmap, minimap, fullscreen and search. Saves timestamped HTML under `maps/`.

### Summary

| Script             | Role        | Schema / map style                                      |
|--------------------|------------|---------------------------------------------------------|
| setup_simple.py    | Database   | Basic tables, 50 UK/London records                      |
| setup_detailed.py  | Database   | Rich tables (phone, DOB, gender, country, etc.)        |
| mapper_simple.py   | Map        | Red dots, single view, timestamped file in `maps/`     |
| mapper_detailed.py | Map        | Clusters, heatmap, minimap, fullscreen, search         |

Run a **setup** script first (simple or detailed, depending on which schema you want), then the matching **mapper** (simple for basic data, detailed for the rich schema).

## Setup instructions

1. **Database**  
   Use the Docker setup above or a local PostgreSQL instance. Ensure the database and user match the values in your `.env`.

2. **Python environment**  
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate   # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```  
   Copy `.env.example` to `.env` and set your database credentials.

3. **Running the scripts**  
   - **setup_simple.py** – Creates basic tables and inserts 50 records.  
   - **setup_detailed.py** – Drops/recreates rich tables and inserts 50 records.  
   - **mapper_simple.py** – Produces a simple map in `maps/`.  
   - **mapper_detailed.py** – Produces a detailed map in `maps/`.

## Requirements

- Python 3.x  
- PostgreSQL (e.g. via the provided Docker setup)  
- Python packages: see `requirements.txt` (psycopg2-binary, python-dotenv, Faker, requests, pandas, folium)

## Notes

- Open the generated HTML files in `maps/` in a web browser to view the maps.  
- Start the database (Docker or local) before running any script.  
- All four scripts use the same `.env` variables; one `.env` in the project root is enough.
