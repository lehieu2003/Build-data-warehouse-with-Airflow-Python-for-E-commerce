from __future__ import annotations

import os
import subprocess
from datetime import datetime, timedelta

from airflow import DAG
from airflow.hooks.base import BaseHook
from airflow.operators.python import PythonOperator
from airflow.utils.task_group import TaskGroup

from snowflake_raw_loader import (
    load_mysql_tables_to_snowflake_raw,
    validate_snowflake_marts,
)


DBT_PROJECT_DIR = os.getenv("DBT_PROJECT_DIR", "/opt/airflow/Snowflake_dbt/dbt_ecommerce")
DBT_PROFILES_DIR = os.getenv("DBT_PROFILES_DIR", "/opt/airflow/Snowflake_dbt/dbt_ecommerce/profiles")


def run_dbt_build() -> None:
    snowflake_conn = BaseHook.get_connection("snowflake")
    snowflake_extra = snowflake_conn.extra_dejson
    dbt_env = os.environ.copy()
    dbt_env.update(
        {
            "SNOWFLAKE_ACCOUNT": snowflake_extra.get("account", ""),
            "SNOWFLAKE_USER": snowflake_conn.login or "",
            "SNOWFLAKE_PASSWORD": snowflake_conn.password or "",
            "SNOWFLAKE_ROLE": snowflake_extra.get("role", ""),
            "SNOWFLAKE_WAREHOUSE": snowflake_extra.get("warehouse", ""),
            "SNOWFLAKE_DATABASE": snowflake_extra.get("database") or snowflake_conn.schema or "",
        }
    )
    command = [
        "dbt",
        "build",
        "--project-dir",
        DBT_PROJECT_DIR,
        "--profiles-dir",
        DBT_PROFILES_DIR,
    ]
    result = subprocess.run(command, check=False, capture_output=True, text=True, env=dbt_env)
    if result.stdout:
        print(result.stdout)
    if result.stderr:
        print(result.stderr)
    result.check_returncode()


default_args = {
    "owner": "airflow",
    "depends_on_past": False,
    "start_date": datetime(2024, 10, 26),
    "email_on_failure": False,
    "email_on_retry": False,
    "retries": 0,
    "retry_delay": timedelta(minutes=5),
}

schedule_interval = None if os.getenv("AIRFLOW__CORE__UNIT_TEST_MODE") == "True" else timedelta(days=1)

with DAG(
    dag_id="e_commerce_snowflake_dbt",
    default_args=default_args,
    description="Load e-commerce MySQL source into Snowflake RAW, then build STAGING and MART with dbt.",
    schedule_interval=schedule_interval,
    catchup=False,
) as dag:
    with TaskGroup("load_raw") as load_raw_group:
        load_raw = PythonOperator(
            task_id="load_mysql_to_snowflake_raw",
            python_callable=load_mysql_tables_to_snowflake_raw,
        )

    with TaskGroup("transform_with_dbt") as dbt_group:
        dbt_build = PythonOperator(
            task_id="dbt_build",
            python_callable=run_dbt_build,
        )

    with TaskGroup("validate") as validate_group:
        validate_marts = PythonOperator(
            task_id="validate_snowflake_marts",
            python_callable=validate_snowflake_marts,
        )

    load_raw_group >> dbt_group >> validate_group
