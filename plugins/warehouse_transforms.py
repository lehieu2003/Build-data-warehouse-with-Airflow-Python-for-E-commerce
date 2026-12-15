"""Pure-pandas transforms for the e-commerce warehouse.

No Airflow imports here so the logic can be unit-tested on the CSVs.

Fact grains (one row represents ...):
  fact_order_items : one item inside an order   -> price, freight_value
  fact_payments    : one payment line of order  -> payment_value
The two facts are never joined to each other (that join fans out rows).
They share conformed dimensions (customer, date) instead.
"""
import pandas as pd


UNKNOWN_KEY = -1


def _zip5(s):
    return s.astype(str).str.zfill(5)


def build_dim_customers(stg_customers):
    df = stg_customers.copy()
    df["customer_unique_id"] = df["customer_unique_id"].astype(str)
    df["customer_zip_code_prefix"] = _zip5(df["customer_zip_code_prefix"])
    df["customer_city"] = df["customer_city"].str.title()
    df["customer_state"] = df["customer_state"].str.upper()
    df = df.drop_duplicates(subset=["customer_id"]).reset_index(drop=True)
    df["customer_key"] = df.index + 1
    return df


def build_dim_products(stg_products, stg_categories):
    df = pd.merge(stg_products, stg_categories, on="product_category_name", how="left")
    df["product_category_name_english"] = df["product_category_name_english"].fillna("Unknown")
    for col in ["product_weight_g", "product_length_cm", "product_height_cm", "product_width_cm"]:
        df[col] = df[col].fillna(0)
    df = df.drop_duplicates(subset=["product_id"]).reset_index(drop=True)
    df["product_key"] = df.index + 1
    return df


def build_dim_sellers(stg_sellers):
    df = stg_sellers.copy()
    df["seller_zip_code_prefix"] = _zip5(df["seller_zip_code_prefix"])
    df["seller_city"] = df["seller_city"].str.title()
    df["seller_state"] = df["seller_state"].str.upper()
    df = df.drop_duplicates(subset=["seller_id"]).reset_index(drop=True)
    df["seller_key"] = df.index + 1
    return df


def build_dim_geolocation(stg_geolocation):
    df = stg_geolocation.copy()
    df["geolocation_zip_code_prefix"] = _zip5(df["geolocation_zip_code_prefix"])
    df["geolocation_city"] = df["geolocation_city"].str.title()
    df["geolocation_state"] = df["geolocation_state"].str.upper()
    # dedupe BEFORE assigning the key so keys are contiguous and unique
    df = df.drop_duplicates(subset=["geolocation_zip_code_prefix"]).reset_index(drop=True)
    df["geolocation_key"] = df.index + 1
    # "Unknown member": facts whose zip is missing from the geolocation source
    # point here instead of NULL, so no revenue disappears from city reports.
    unknown = {c: None for c in df.columns}
    unknown.update(geolocation_zip_code_prefix="00000", geolocation_city="Unknown",
                   geolocation_state="NA", geolocation_key=UNKNOWN_KEY)
    return pd.concat([pd.DataFrame([unknown]), df], ignore_index=True)


def build_dim_dates(start="2016-01-01", end="2025-12-31"):
    r = pd.date_range(start=pd.Timestamp(start), end=pd.Timestamp(end))
    return pd.DataFrame({
        "date_key": r.date,
        "day": r.day,
        "month": r.month,
        "year": r.year,
        "quarter": r.quarter,
        "day_of_week": r.dayofweek,
        "day_name": r.strftime("%A"),
        "month_name": r.strftime("%B"),
        "is_weekend": r.dayofweek.isin([5, 6]),
    })


def build_dim_payments(stg_payments):
    """One row per (payment_type, installments). Only descriptive columns."""
    df = stg_payments[["payment_type", "payment_installments"]].copy()
    df["payment_type"] = df["payment_type"].str.lower()
    df["payment_installments"] = df["payment_installments"].fillna(1).astype(int)
    # dedupe BEFORE assigning the key
    df = df.drop_duplicates().sort_values(["payment_type", "payment_installments"]).reset_index(drop=True)
    df["payment_key"] = df.index + 1
    return df


def build_fact_order_items(stg_orders, stg_items, stg_customers,
                           dim_customers, dim_products, dim_sellers, dim_geolocation):
    """Grain: one order item. Keys are SURROGATE keys looked up from the dims."""
    df = pd.merge(stg_orders, stg_items, on="order_id", how="inner")
    cust = stg_customers[["customer_id", "customer_zip_code_prefix"]].copy()
    cust["customer_zip_code_prefix"] = _zip5(cust["customer_zip_code_prefix"])
    df = df.merge(cust, on="customer_id", how="left")

    for col in ["order_purchase_timestamp", "order_approved_at", "order_delivered_carrier_date",
                "order_delivered_customer_date", "order_estimated_delivery_date"]:
        df[col] = pd.to_datetime(df[col])
    df["order_status"] = df["order_status"].str.lower()
    df["total_amount"] = df["price"] + df["freight_value"]
    df["delivery_time"] = (df["order_delivered_customer_date"] - df["order_purchase_timestamp"]).dt.total_seconds() / 86400
    df["estimated_delivery_time"] = (df["order_estimated_delivery_date"] - df["order_purchase_timestamp"]).dt.total_seconds() / 86400
    df["order_date_key"] = df["order_purchase_timestamp"].dt.date

    # surrogate key lookups (left joins: never drop fact rows)
    df = df.merge(dim_customers[["customer_id", "customer_key"]], on="customer_id", how="left")
    df = df.merge(dim_products[["product_id", "product_key"]], on="product_id", how="left")
    df = df.merge(dim_sellers[["seller_id", "seller_key"]], on="seller_id", how="left")
    df = df.merge(
        dim_geolocation[["geolocation_zip_code_prefix", "geolocation_key"]],
        left_on="customer_zip_code_prefix", right_on="geolocation_zip_code_prefix", how="left",
    )
    df["geolocation_key"] = df["geolocation_key"].fillna(UNKNOWN_KEY).astype(int)
    cols = ["order_id", "order_item_id", "customer_key", "product_key", "seller_key",
            "geolocation_key", "order_date_key", "order_status",
            "price", "freight_value", "total_amount",
            "delivery_time", "estimated_delivery_time"]
    return df[cols]


def build_fact_payments(stg_orders, stg_payments, dim_customers, dim_payments):
    """Grain: one payment line of an order."""
    pay = stg_payments.copy()
    pay["payment_type"] = pay["payment_type"].str.lower()
    pay["payment_installments"] = pay["payment_installments"].fillna(1).astype(int)
    pay = pay.merge(dim_payments, on=["payment_type", "payment_installments"], how="left")

    orders = stg_orders[["order_id", "customer_id", "order_purchase_timestamp"]].copy()
    orders["order_date_key"] = pd.to_datetime(orders["order_purchase_timestamp"]).dt.date
    df = pay.merge(orders, on="order_id", how="left")
    df = df.merge(dim_customers[["customer_id", "customer_key"]], on="customer_id", how="left")
    cols = ["order_id", "payment_sequential", "customer_key", "payment_key",
            "order_date_key", "payment_value"]
    return df[cols]
