-- Rebuild from scratch each run, so the script is safe to re-run
DROP TABLE IF EXISTS marts.fact_weather_daily;
DROP TABLE IF EXISTS marts.dim_city;
DROP TABLE IF EXISTS marts.dim_date;
DROP TABLE IF EXISTS staging.weather_clean;

-- STAGING: cleaned copy of the raw data
CREATE TABLE staging.weather_clean AS
SELECT
    city,
    obs_date,
    temp_max_c,
    temp_min_c,
    ROUND((temp_max_c + temp_min_c) / 2, 1) AS temp_avg_c,
    COALESCE(precipitation_mm, 0) AS precipitation_mm,
    wind_max_kmh
FROM raw.weather_daily
WHERE temp_max_c IS NOT NULL
  AND temp_min_c IS NOT NULL;

-- DIMENSION: one row per city
CREATE TABLE marts.dim_city (
    city_id   SERIAL PRIMARY KEY,
    city_name TEXT UNIQUE NOT NULL,
    latitude  NUMERIC,
    longitude NUMERIC
);
INSERT INTO marts.dim_city (city_name, latitude, longitude) VALUES
    ('Bangalore', 12.9716, 77.5946),
    ('Delhi',     28.6139, 77.2090),
    ('Mumbai',    19.0760, 72.8777),
    ('Chennai',   13.0827, 80.2707),
    ('Kolkata',   22.5726, 88.3639),
    ('Hyderabad', 17.3850, 78.4867);

-- DIMENSION: one row per calendar day
CREATE TABLE marts.dim_date AS
SELECT
    TO_CHAR(d, 'YYYYMMDD')::INT        AS date_id,
    d::date                            AS full_date,
    EXTRACT(YEAR FROM d)::INT          AS year,
    EXTRACT(MONTH FROM d)::INT         AS month,
    TO_CHAR(d, 'FMDay')                AS day_name,
    EXTRACT(ISODOW FROM d) IN (6, 7)   AS is_weekend
FROM generate_series(
    (SELECT MIN(obs_date) FROM staging.weather_clean),
    (SELECT MAX(obs_date) FROM staging.weather_clean),
    INTERVAL '1 day'
) AS d;
ALTER TABLE marts.dim_date ADD PRIMARY KEY (date_id);

-- FACT: one row per city per day
CREATE TABLE marts.fact_weather_daily AS
SELECT
    c.city_id,
    TO_CHAR(w.obs_date, 'YYYYMMDD')::INT AS date_id,
    w.temp_max_c,
    w.temp_min_c,
    w.temp_avg_c,
    w.precipitation_mm,
    w.wind_max_kmh,
    (w.precipitation_mm >= 1)            AS is_rainy
FROM staging.weather_clean w
JOIN marts.dim_city c ON c.city_name = w.city;
ALTER TABLE marts.fact_weather_daily ADD PRIMARY KEY (city_id, date_id);
ALTER TABLE marts.fact_weather_daily
    ADD FOREIGN KEY (city_id) REFERENCES marts.dim_city (city_id),
    ADD FOREIGN KEY (date_id) REFERENCES marts.dim_date (date_id);
