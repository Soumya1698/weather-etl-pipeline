import os
from datetime import date, timedelta

import psycopg2
import requests
from dotenv import load_dotenv

load_dotenv()

CITIES = {
    "Bangalore": (12.9716, 77.5946),
    "Delhi": (28.6139, 77.2090),
    "Mumbai": (19.0760, 72.8777),
    "Chennai": (13.0827, 80.2707),
    "Kolkata": (22.5726, 88.3639),
    "Hyderabad": (17.3850, 78.4867),
}

API_URL = "https://archive-api.open-meteo.com/v1/archive"


def fetch_city(city, lat, lon, start, end):
    params = {
        "latitude": lat,
        "longitude": lon,
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,wind_speed_10m_max",
        "timezone": "Asia/Kolkata",
    }
    resp = requests.get(API_URL, params=params, timeout=30)
    resp.raise_for_status()
    d = resp.json()["daily"]
    return [
        (city, day, tmax, tmin, rain, wind)
        for day, tmax, tmin, rain, wind in zip(
            d["time"], d["temperature_2m_max"], d["temperature_2m_min"],
            d["precipitation_sum"], d["wind_speed_10m_max"],
        )
    ]


def get_connection():
    return psycopg2.connect(
        host=os.getenv("PG_HOST", "localhost"),
        port=os.getenv("PG_PORT", "5433"),
        dbname=os.environ["PG_DB"],
        user=os.environ["PG_USER"],
        password=os.environ["PG_PASSWORD"],
    )


CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS raw.weather_daily (
    city             TEXT NOT NULL,
    obs_date         DATE NOT NULL,
    temp_max_c       NUMERIC,
    temp_min_c       NUMERIC,
    precipitation_mm NUMERIC,
    wind_max_kmh     NUMERIC,
    loaded_at        TIMESTAMP DEFAULT now(),
    PRIMARY KEY (city, obs_date)
);
"""

UPSERT = """
INSERT INTO raw.weather_daily
    (city, obs_date, temp_max_c, temp_min_c, precipitation_mm, wind_max_kmh)
VALUES (%s, %s, %s, %s, %s, %s)
ON CONFLICT (city, obs_date) DO UPDATE SET
    temp_max_c = EXCLUDED.temp_max_c,
    temp_min_c = EXCLUDED.temp_min_c,
    precipitation_mm = EXCLUDED.precipitation_mm,
    wind_max_kmh = EXCLUDED.wind_max_kmh,
    loaded_at = now();
"""


def main():
    end = date.today() - timedelta(days=3)
    start = end - timedelta(days=29)

    rows = []
    for city, (lat, lon) in CITIES.items():
        city_rows = fetch_city(city, lat, lon, start, end)
        print(f"Fetched {len(city_rows)} rows for {city}")
        rows.extend(city_rows)

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(CREATE_TABLE)
            cur.executemany(UPSERT, rows)
    print(f"Loaded {len(rows)} rows into raw.weather_daily")


if __name__ == "__main__":
    main()
