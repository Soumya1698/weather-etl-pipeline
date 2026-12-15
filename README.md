# Weather ETL Pipeline

A daily batch pipeline that pulls weather data for six Indian cities, loads it into Postgres, and models it as a star schema. Airflow schedules it and Docker runs everything locally.

## Architecture

```
Open-Meteo API ──► raw.weather_daily ──► staging.weather_clean ──► marts (star schema)
   (Python)          (Postgres, upsert)        (SQL cleaning)       dim_city, dim_date,
                                                                    fact_weather_daily
                      Orchestrated daily by Apache Airflow (extract_load >> transform)
```

## Stack

Python, PostgreSQL 16, Apache Airflow 3, Docker Compose, SQL, Git/GitHub

## Design decisions

- **Idempotent loads:** the extract step upserts on (city, date), so re-running never creates duplicates.
- **Layered schemas:** `raw` keeps data as received, `staging` cleans it, `marts` serves analytics.
- **Star schema:** one fact table with city and date dimensions for easy analytical queries.
- **Secrets stay out of Git:** credentials live in `.env`, and only `.env.example` is committed.

## Run it locally

```bash
cp .env.example .env        # then set real passwords
docker compose up -d
```

Open http://localhost:8080 (login is disabled for local use only), switch on `weather_pipeline`, and trigger it.

## Example query

```sql
SELECT c.city_name, ROUND(AVG(f.temp_avg_c), 1) AS avg_temp_c,
       SUM(f.is_rainy::int) AS rainy_days
FROM marts.fact_weather_daily f
JOIN marts.dim_city c ON c.city_id = f.city_id
GROUP BY c.city_name ORDER BY avg_temp_c DESC;
```

## Possible improvements

- Add data quality tests (row counts, null checks) as an Airflow task
- Move transformations to dbt
- Add alerting on task failure
- Add unit tests and CI with GitHub Actions
