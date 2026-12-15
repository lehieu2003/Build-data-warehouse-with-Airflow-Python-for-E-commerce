# Thiet ke warehouse (v2): grain, surrogate key, doi chieu so lieu

Tai lieu nay giai thich thiet ke warehouse sau khi sua loi grain cua `fact_orders`
(PR #4, #5, #6, #7). Doc file nay truoc khi doc cac tai lieu khac neu ban muon biet
thiet ke **hien tai**.

## 1. Cac tang du lieu

```text
MySQL (source) -> staging.stg_* -> warehouse (fact + dim) -> mart -> Power BI
```

- `staging`: ban sao tho cua source, moi lan chay bi thay the (`replace`).
- `warehouse`: dimension + fact da lam sach, dung surrogate key.
- `mart`: 3 bang tong hop cho BI.

![DAG e_commerce_dw_etl](images/dag_graph.png)

So do tren duoc ve tu cau truc DAG trong `embedded_dags/e_commerce_dw_dag.py`
(14 task). Ban co the tu chup anh Airflow UI that (Graph va Grid) va dat vao
`docs/images/runtime-screenshots/`.

## 2. Star schema

![Star schema](images/star_schema.png)

- `fact_order_items`: **1 dong = 1 mon trong don** (`order_id` + `order_item_id`).
  Do: `price`, `freight_value`, `total_amount`, `delivery_time`.
- `fact_payments`: **1 dong = 1 lan thanh toan** (`order_id` + `payment_sequential`).
  Do: `payment_value`.
- 6 dimension: `dim_customers`, `dim_products`, `dim_sellers`, `dim_geolocation`,
  `dim_dates`, `dim_payments`. Moi dim co surrogate key (so nguyen) va fact luu dung key do.
- Hai fact **khong join truc tiep voi nhau**, chi gap nhau qua dimension dung chung
  (`dim_customers`, `dim_dates`).

## 3. Vi sao phai tach fact (loi grain)

Ban dau `fact_orders` join `order_items` voi `payments` theo `order_id`. Mot don co nhieu
dong payment (2,961 don) thi moi mon bi nhan len theo so lan thanh toan.

| Chi so | Nguon | Fact cu | Lech |
|---|---|---|---|
| `SUM(price + freight_value)` | 15,843,553 | 16,566,687 | +4.6% |
| `SUM(payment_value)` | 16,008,872 | 20,470,727 | +27.9% |

Quy tac nho: truoc khi viet fact hay viet mot cau "moi dong la mot ___". Khong join hai bang
1-nhieu khac nhau vao cung mot fact.

## 4. Surrogate key va Unknown member

- Truoc day `fact.customer_key` chua `customer_id` (chuoi) con `dim_customers.customer_key` la
  `index + 1`. Hai cot cung ten nhung khac nghia. Hien fact luu dung surrogate key cua dim.
- `dim_geolocation` co dong **Unknown** (`geolocation_key = -1`). 302 mon (274 don, 44,519.53)
  co zip khong co trong nguon geolocation se tro ve dong nay thay vi NULL, nen khong bi mat
  khoi bao cao theo thanh pho.

## 5. Doi chieu so lieu (reconciliation)

| Lop kiem tra | O dau | Kiem tra gi |
|---|---|---|
| Task `validate_fact_totals` | DAG | Tong fact = tong staging (sai so 0.05), fail DAG neu lech |
| `tests/test_warehouse_totals.py` (14 test) | pytest + CI | Grain, tong, key duy nhat, key ton tai trong dim |
| dbt tests (36 test) | `Snowflake_dbt/dbt_ecommerce` | unique/not_null, `relationships`, grain, tong |

Chay test pandas tai may:

```bash
python -m venv .venv && .venv/bin/pip install pandas pytest
.venv/bin/python -m pytest tests -q
```

## 6. Da kiem chung gi (va chua)

Da chay: DAG `e_commerce_dw_etl` tren Airflow 2.9.2 that (MySQL source -> Postgres), 14/14 task
thanh cong. `fact_order_items` 112,650 dong, tong 15,843,553.24 = nguon. `fact_payments`
103,886 dong, tong 16,008,872.12 = nguon. Ca 3 mart bang 15,843,553.24.

Phien ban dbt: `dbt build` 56/56 pass tren **DuckDB** (khong phai Snowflake), va test grain
do khi cho lai loi cu. **Chua chay tren Snowflake that.**

## 7. Han che da biet

- Chi co full refresh (staging `replace`, mart `TRUNCATE` + `INSERT`). Chua co incremental.
- `dim_customers` co cot `effective_date`/`end_date`/`is_current` nhung moi lan chay ghi de
  toan bo, nen chua phai SCD2 that.
- `delivery_time` la thuoc tinh cap don hang nhung nam o fact cap mon: **khong `SUM`** cot nay.
- Dim geolocation dung ~1 trieu dong trong pandas: worker Airflow can khoang 3GB RAM khi 6 task
  dim chay song song (1.5GB bi kill -9).
- MySQL `order_reviews` co 99,223 dong trong khi CSV co 99,224 (chua tim ra nguyen nhan; bang
  nay khong dung trong fact/mart).
- Nap CSV vao MySQL: `load_data.sql` dung `\n`. Neu CSV cua ban la CRLF (Windows), doi
  `LINES TERMINATED BY` cho khop.
