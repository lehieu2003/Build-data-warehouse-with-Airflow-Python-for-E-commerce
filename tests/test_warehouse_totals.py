"""Reconcile the warehouse facts against the raw Olist CSVs.
Run: .venv/bin/python -m pytest tests -q
"""
import os, sys
import pandas as pd
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "plugins"))
import warehouse_transforms as wt

D = os.path.join(ROOT, "dataset")
rd = lambda n: pd.read_csv(os.path.join(D, n))


@pytest.fixture(scope="module")
def w():
    s = dict(
        orders=rd("olist_orders_dataset.csv"), items=rd("olist_order_items_dataset.csv"),
        pay=rd("olist_order_payments_dataset.csv"), cust=rd("olist_customers_dataset.csv"),
        prod=rd("olist_products_dataset.csv"), cat=rd("product_category_name_translation.csv"),
        sell=rd("olist_sellers_dataset.csv"), geo=rd("olist_geolocation_dataset.csv"),
    )
    dims = dict(
        cust=wt.build_dim_customers(s["cust"]), prod=wt.build_dim_products(s["prod"], s["cat"]),
        sell=wt.build_dim_sellers(s["sell"]), geo=wt.build_dim_geolocation(s["geo"]),
        pay=wt.build_dim_payments(s["pay"]),
    )
    foi = wt.build_fact_order_items(s["orders"], s["items"], s["cust"],
                                    dims["cust"], dims["prod"], dims["sell"], dims["geo"])
    fp = wt.build_fact_payments(s["orders"], s["pay"], dims["cust"], dims["pay"])
    return s, dims, foi, fp


def test_order_items_grain_and_revenue(w):
    s, _, foi, _ = w
    assert len(foi) == len(s["items"])
    assert not foi.duplicated(["order_id", "order_item_id"]).any()
    assert foi["price"].sum() == pytest.approx(s["items"]["price"].sum())
    assert foi["total_amount"].sum() == pytest.approx((s["items"]["price"] + s["items"]["freight_value"]).sum())


def test_payments_grain_and_total(w):
    s, _, _, fp = w
    assert len(fp) == len(s["pay"])
    assert not fp.duplicated(["order_id", "payment_sequential"]).any()
    assert fp["payment_value"].sum() == pytest.approx(s["pay"]["payment_value"].sum())


@pytest.mark.parametrize("dim,key", [("cust", "customer_key"), ("prod", "product_key"),
                                     ("sell", "seller_key"), ("geo", "geolocation_key"),
                                     ("pay", "payment_key")])
def test_dim_keys_unique(w, dim, key):
    d = w[1][dim]
    assert d[key].is_unique and d[key].notna().all()


@pytest.mark.parametrize("col", ["customer_key", "product_key", "seller_key", "geolocation_key"])
def test_fact_items_keys_all_resolve(w, col):
    assert w[2][col].notna().all()


def test_fact_payments_keys_all_resolve(w):
    assert w[3]["payment_key"].notna().all() and w[3]["customer_key"].notna().all()


def test_fact_keys_exist_in_dims(w):
    _, dims, foi, fp = w
    assert foi["customer_key"].isin(dims["cust"]["customer_key"]).all()
    assert fp["payment_key"].isin(dims["pay"]["payment_key"]).all()


def test_unknown_geolocation_member_catches_missing_zips(w):
    _, dims, foi, _ = w
    assert (dims["geo"]["geolocation_key"] == wt.UNKNOWN_KEY).sum() == 1
    assert foi["geolocation_key"].isin(dims["geo"]["geolocation_key"]).all()
    assert (foi["geolocation_key"] == wt.UNKNOWN_KEY).sum() > 0  # the known ~302 items
