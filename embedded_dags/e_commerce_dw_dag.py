from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.utils.task_group import TaskGroup
from datetime import datetime, timedelta
import pandas as pd
import os

from mysql_operator import MySQLOperators
from postgresql_operator import PostgresOperators
import warehouse_transforms as wt


def extract_and_load_to_staging(**kwargs):
    source_operator = MySQLOperators("mysql")
    staging_operator = PostgresOperators("postgres")
    tables = [
        "product_category_name_translation",
        "geolocation",
        "sellers",
        "customers",
        "products",
        "orders",
        "order_items",
        "payments",
        "order_reviews",
    ]
    for table in tables:
        df = source_operator.get_data_to_pd(f"SELECT * FROM {table}")
        staging_operator.save_data_to_postgres(df, f"stg_{table}", schema="staging", if_exists="replace")


def _read(op, table):
    return op.get_data_to_pd(f"SELECT * FROM staging.stg_{table}")


def _save(op, df, name):
    op.save_data_to_postgres(df, name, schema="warehouse", if_exists="replace")


def _read_dim(op, name):
    return op.get_data_to_pd(f"SELECT * FROM warehouse.{name}")


def transform_dim_customers():
    op = PostgresOperators("postgres")
    _save(op, wt.build_dim_customers(_read(op, "customers")), "dim_customers")


def transform_dim_products():
    op = PostgresOperators("postgres")
    df = wt.build_dim_products(_read(op, "products"), _read(op, "product_category_name_translation"))
    _save(op, df, "dim_products")


def transform_dim_sellers():
    op = PostgresOperators("postgres")
    _save(op, wt.build_dim_sellers(_read(op, "sellers")), "dim_sellers")


def transform_dim_geolocation():
    op = PostgresOperators("postgres")
    _save(op, wt.build_dim_geolocation(_read(op, "geolocation")), "dim_geolocation")


def transform_dim_dates():
    op = PostgresOperators("postgres")
    _save(op, wt.build_dim_dates(), "dim_dates")


def transform_dim_payments():
    op = PostgresOperators("postgres")
    _save(op, wt.build_dim_payments(_read(op, "payments")), "dim_payments")


def transform_fact_order_items():
    op = PostgresOperators("postgres")
    df = wt.build_fact_order_items(
        _read(op, "orders"), _read(op, "order_items"), _read(op, "customers"),
        _read_dim(op, "dim_customers"), _read_dim(op, "dim_products"),
        _read_dim(op, "dim_sellers"), _read_dim(op, "dim_geolocation"),
    )
    _save(op, df, "fact_order_items")


def transform_fact_payments():
    op = PostgresOperators("postgres")
    df = wt.build_fact_payments(
        _read(op, "orders"), _read(op, "payments"),
        _read_dim(op, "dim_customers"), _read_dim(op, "dim_payments"),
    )
    _save(op, df, "fact_payments")


def validate_fact_totals():
    """Fail the run if warehouse facts do not reconcile with staging."""
    op = PostgresOperators("postgres")
    checks = [
        ("items revenue",
         "SELECT ROUND(SUM(price + freight_value)::numeric, 2) FROM staging.stg_order_items",
         "SELECT ROUND(SUM(total_amount)::numeric, 2) FROM warehouse.fact_order_items"),
        ("payments total",
         "SELECT ROUND(SUM(payment_value)::numeric, 2) FROM staging.stg_payments",
         "SELECT ROUND(SUM(payment_value)::numeric, 2) FROM warehouse.fact_payments"),
    ]
    conn = op.get_connection()
    cur = conn.cursor()
    for name, src_sql, wh_sql in checks:
        cur.execute(src_sql); src = cur.fetchone()[0]
        cur.execute(wh_sql); wh = cur.fetchone()[0]
        if abs(float(src) - float(wh)) > 0.05:
            raise ValueError(f"Reconciliation failed for {name}: staging={src} warehouse={wh}")
    conn.close()


def _run_mart(table_ddl, insert_sql, table):
    op = PostgresOperators("postgres")
    op.execute_query("CREATE SCHEMA IF NOT EXISTS mart;")
    op.execute_query(table_ddl)
    op.execute_query(f"TRUNCATE TABLE {table};")
    op.execute_query(insert_sql)


def publish_mart_sales_daily():
    _run_mart(
        """CREATE TABLE IF NOT EXISTS mart.mart_sales_daily (
            order_date DATE PRIMARY KEY, order_count BIGINT,
            total_revenue NUMERIC(18, 2), average_order_value NUMERIC(18, 2));""",
        """INSERT INTO mart.mart_sales_daily (order_date, order_count, total_revenue, average_order_value)
        SELECT f.order_date_key::date,
               COUNT(DISTINCT f.order_id),
               ROUND(SUM(f.total_amount)::numeric, 2),
               ROUND((SUM(f.total_amount) / NULLIF(COUNT(DISTINCT f.order_id), 0))::numeric, 2)
        FROM warehouse.fact_order_items f
        GROUP BY f.order_date_key ORDER BY f.order_date_key;""",
        "mart.mart_sales_daily",
    )


def publish_mart_product_performance():
    _run_mart(
        """CREATE TABLE IF NOT EXISTS mart.mart_product_performance (
            product_id VARCHAR(64) PRIMARY KEY, product_category_name VARCHAR(64),
            product_category_name_english VARCHAR(64), order_count BIGINT,
            total_quantity BIGINT, total_revenue NUMERIC(18, 2), avg_item_price NUMERIC(18, 2));""",
        """INSERT INTO mart.mart_product_performance
        SELECT p.product_id, p.product_category_name, p.product_category_name_english,
               COUNT(DISTINCT f.order_id), COUNT(*),
               ROUND(SUM(f.total_amount)::numeric, 2), ROUND(AVG(f.price)::numeric, 2)
        FROM warehouse.fact_order_items f
        JOIN warehouse.dim_products p ON f.product_key = p.product_key
        GROUP BY p.product_id, p.product_category_name, p.product_category_name_english
        ORDER BY 6 DESC;""",
        "mart.mart_product_performance",
    )


def publish_mart_city_revenue():
    _run_mart(
        """CREATE TABLE IF NOT EXISTS mart.mart_city_revenue (
            geolocation_city VARCHAR(64), geolocation_state VARCHAR(64),
            order_count BIGINT, total_revenue NUMERIC(18, 2),
            PRIMARY KEY (geolocation_city, geolocation_state));""",
        """INSERT INTO mart.mart_city_revenue
        SELECT g.geolocation_city, g.geolocation_state,
               COUNT(DISTINCT f.order_id), ROUND(SUM(f.total_amount)::numeric, 2)
        FROM warehouse.fact_order_items f
        JOIN warehouse.dim_geolocation g ON f.geolocation_key = g.geolocation_key
        GROUP BY g.geolocation_city, g.geolocation_state
        ORDER BY 4 DESC;""",
        "mart.mart_city_revenue",
    )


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
    "e_commerce_dw_etl",
    default_args=default_args,
    description="ETL process for E-commerce Data Warehouse",
    schedule_interval=schedule_interval,
    catchup=False,
    max_active_runs=1,
) as dag:
    with TaskGroup("extract") as extract_group:
        extract_task = PythonOperator(task_id="extract_and_load_to_staging", python_callable=extract_and_load_to_staging)

    with TaskGroup("transform") as transform_group:
        task_dim_customers = PythonOperator(task_id="transform_dim_customers", python_callable=transform_dim_customers)
        task_dim_products = PythonOperator(task_id="transform_dim_products", python_callable=transform_dim_products)
        task_dim_sellers = PythonOperator(task_id="transform_dim_sellers", python_callable=transform_dim_sellers)
        task_dim_geolocation = PythonOperator(task_id="transform_dim_geolocation", python_callable=transform_dim_geolocation)
        task_dim_dates = PythonOperator(task_id="transform_dim_dates", python_callable=transform_dim_dates)
        task_dim_payments = PythonOperator(task_id="transform_dim_payments", python_callable=transform_dim_payments)

    with TaskGroup("load") as load_group:
        task_fact_order_items = PythonOperator(task_id="transform_fact_order_items", python_callable=transform_fact_order_items)
        task_fact_payments = PythonOperator(task_id="transform_fact_payments", python_callable=transform_fact_payments)
        task_validate = PythonOperator(task_id="validate_fact_totals", python_callable=validate_fact_totals)
        [task_fact_order_items, task_fact_payments] >> task_validate

    with TaskGroup("publish_marts") as publish_marts_group:
        task_create_mart_schema = PythonOperator(
            task_id="create_mart_schema",
            python_callable=lambda: PostgresOperators("postgres").execute_query(
                "CREATE SCHEMA IF NOT EXISTS mart;"
            ),
        )
        task_mart_sales_daily = PythonOperator(
            task_id="publish_mart_sales_daily",
            python_callable=publish_mart_sales_daily,
        )
        task_mart_product_performance = PythonOperator(
            task_id="publish_mart_product_performance",
            python_callable=publish_mart_product_performance,
        )
        task_mart_city_revenue = PythonOperator(
            task_id="publish_mart_city_revenue",
            python_callable=publish_mart_city_revenue,
        )
        task_create_mart_schema >> [
            task_mart_sales_daily,
            task_mart_product_performance,
            task_mart_city_revenue,
        ]

    load_group >> publish_marts_group
    extract_group >> transform_group >> load_group
