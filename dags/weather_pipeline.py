from datetime import datetime

from airflow.sdk import DAG
from airflow.providers.standard.operators.bash import BashOperator

with DAG(
    dag_id="weather_pipeline",
    start_date=datetime(2026, 12, 1),
    schedule="@daily",
    catchup=False,
    tags=["portfolio", "etl"],
) as dag:
    extract_load = BashOperator(
        task_id="extract_load",
        bash_command="python /opt/airflow/src/extract_load.py",
    )
    transform = BashOperator(
        task_id="transform",
        bash_command="python /opt/airflow/src/run_transform.py",
    )

    extract_load >> transform
