from __future__ import annotations

import os
from typing import Iterable

import pandas as pd
from airflow.providers.mysql.hooks.mysql import MySqlHook
from airflow.providers.snowflake.hooks.snowflake import SnowflakeHook
from snowflake.connector.pandas_tools import write_pandas


SOURCE_TABLES = [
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


def normalize_snowflake_identifier(value: str) -> str:
    return value.upper().replace(" ", "_")


def quote_snowflake_identifier(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


def load_mysql_tables_to_snowflake_raw(
    mysql_conn_id: str = "mysql",
    snowflake_conn_id: str = "snowflake",
    tables: Iterable[str] = SOURCE_TABLES,
) -> None:
    mysql_hook = MySqlHook(mysql_conn_id=mysql_conn_id)
    snowflake_hook = SnowflakeHook(snowflake_conn_id=snowflake_conn_id)
    snowflake_database = os.getenv("SNOWFLAKE_DATABASE")

    conn = snowflake_hook.get_conn()
    cursor = conn.cursor()
    try:
        if snowflake_database:
            database_identifier = quote_snowflake_identifier(snowflake_database.upper())
            cursor.execute(f"create database if not exists {database_identifier}")
            cursor.execute(f"use database {database_identifier}")
        cursor.execute("create schema if not exists RAW")
        cursor.execute("use schema RAW")

        for table in tables:
            raw_table_name = f"RAW_{normalize_snowflake_identifier(table)}"
            df = mysql_hook.get_pandas_df(f"select * from {table}")
            df.columns = [normalize_snowflake_identifier(column) for column in df.columns]

            cursor.execute(f"drop table if exists RAW.{raw_table_name}")
            if df.empty:
                cursor.execute(f"create table RAW.{raw_table_name} (EMPTY_LOAD_FLAG boolean)")
                continue

            success, chunks, rows, output = write_pandas(
                conn=conn,
                df=df,
                table_name=raw_table_name,
                database=snowflake_database,
                schema="RAW",
                auto_create_table=True,
                overwrite=True,
                quote_identifiers=False,
            )
            if not success:
                raise RuntimeError(
                    f"Failed loading MySQL table {table} into Snowflake RAW.{raw_table_name}: {output}"
                )
            print(f"Loaded {rows} rows from {table} into RAW.{raw_table_name} in {chunks} chunks")
    finally:
        cursor.close()
        conn.close()


def validate_snowflake_marts(
    snowflake_conn_id: str = "snowflake",
    mart_tables: Iterable[str] = (
        "MART.MART_SALES_DAILY",
        "MART.MART_PRODUCT_PERFORMANCE",
        "MART.MART_CITY_REVENUE",
    ),
) -> None:
    snowflake_hook = SnowflakeHook(snowflake_conn_id=snowflake_conn_id)

    for table in mart_tables:
        records = snowflake_hook.get_first(f"select count(*) from {table}")
        row_count = records[0] if records else 0
        print(f"{table}: {row_count} rows")
        if row_count <= 0:
            raise ValueError(f"{table} is empty")
