# Runtime screenshots and pipeline evidence

> **Luu y:** cac anh chup man hinh trong file nay duoc chup truoc khi tach `fact_orders` thanh `fact_order_items` va `fact_payments`. Phan van ban da cap nhat theo thiet ke moi; anh cu co the van hien `transform_fact_orders` / `fact_orders`.


Tai lieu nay dung de giai thich cac hinh anh minh chung khi project dang chay. Nguoi doc nen hieu duoc Airflow dang orchestrate pipeline, PostgreSQL warehouse da co cac schema dung, va Docker Desktop dang chay day du cac container can thiet.

## 1. Cach luu hinh

Luu cac screenshot vao thu muc:

```text
docs/images/runtime-screenshots
```

Dat ten file theo danh sach nay de cac link ben duoi hien dung trong Markdown:

```text
01-airflow-dag-graph.png
02-pgadmin-schemas.png
03-pgadmin-mart-tables.png
04-pgadmin-staging-tables.png
05-pgadmin-warehouse-tables.png
06-docker-desktop-containers.png
```

Neu anh chua hien trong doc, kiem tra lai ten file va duoi file `.png`.

Luu y quan trong: cac link anh trong Markdown chi la duong dan. Anh se khong hien neu file PNG chua duoc luu that trong thu muc tren. Neu VS Code preview hien icon anh bi vo, nghia la file dang bi thieu hoac sai ten.

Kiem tra nhanh bang PowerShell:

```powershell
Get-ChildItem docs/images/runtime-screenshots
```

Ket qua dung phai co 6 file PNG, khong chi co `.gitkeep`.

## 2. Airflow DAG graph

![Airflow DAG graph](images/runtime-screenshots/01-airflow-dag-graph.png)

Hinh nay cho thay DAG `e_commerce_dw_etl` trong Airflow UI.

DAG duoc chia thanh cac TaskGroup chinh:

```text
extract -> transform -> load -> publish_marts
```

Y nghia tung nhom:

- `extract`: doc du lieu tu MySQL source database va load vao PostgreSQL staging.
- `transform`: tao cac dimension tables nhu customers, products, sellers, dates, payments va geolocation.
- `load`: tao `fact_order_items`, `fact_payments` va chay `validate_fact_totals`.
- `publish_marts`: publish cac bang mart phuc vu BI.

Trong Grid view ben trai, cac o mau xanh la cac task da chay thanh cong. Cac o mau do la run bi fail o mot thoi diem nao do. Khi phong van, co the noi rang Airflow giup theo doi tung task, xem lich su run, duration va log khi pipeline loi.

Cau tra loi ngan gon bang tieng Anh:

> This screenshot shows the Airflow DAG graph for the e-commerce warehouse pipeline. The DAG is organized into extract, transform, load, and publish mart stages. Airflow gives visibility into task dependencies, run history, task status, duration, and failure debugging.

## 3. PostgreSQL schemas in pgAdmin

![pgAdmin schemas](images/runtime-screenshots/02-pgadmin-schemas.png)

Hinh nay cho thay PostgreSQL warehouse da co cac schema:

```text
mart
public
staging
warehouse
```

Trong project nay:

- `staging`: luu du lieu raw copy tu MySQL.
- `warehouse`: luu fact va dimension tables.
- `mart`: luu cac bang tong hop cho BI.
- `public`: schema mac dinh cua PostgreSQL, khong phai layer chinh cua pipeline.

Day la bang chung cho thay pipeline khong ghi tat ca vao mot noi, ma tach thanh cac data layers ro rang.

Cau tra loi ngan gon bang tieng Anh:

> I separated the PostgreSQL warehouse into staging, warehouse, and mart schemas. Staging stores raw source copies, warehouse stores modeled fact and dimension tables, and mart stores curated BI-ready datasets.

## 4. Mart tables

![pgAdmin mart tables](images/runtime-screenshots/03-pgadmin-mart-tables.png)

Hinh nay cho thay schema `mart` co 3 bang:

```text
mart_city_revenue
mart_product_performance
mart_sales_daily
```

Day la cac bang consumer-facing cho dashboard hoac BI tool.

Y nghia:

- `mart_sales_daily`: doanh thu, so don, average order value theo ngay.
- `mart_product_performance`: doanh thu va so luong theo san pham/category.
- `mart_city_revenue`: doanh thu va so don theo city/state.

Trong data product mindset, mart la interface cho downstream consumers. Power BI nen doc mart truoc, thay vi bat user tu join fact va dimension.

Cau tra loi ngan gon bang tieng Anh:

> The mart schema contains curated BI-ready tables. These tables expose business metrics such as daily sales, product performance, and city revenue, so Power BI users do not need to join raw warehouse tables themselves.

## 5. Staging tables

![pgAdmin staging tables](images/runtime-screenshots/04-pgadmin-staging-tables.png)

Hinh nay cho thay schema `staging` co 9 bang:

```text
stg_customers
stg_geolocation
stg_order_items
stg_order_reviews
stg_orders
stg_payments
stg_product_category_name_translation
stg_products
stg_sellers
```

Nhung bang nay la ban copy gan raw tu MySQL source database.

Vai tro cua staging:

- Giu du lieu gan source de debug.
- Cho phep so sanh row count giua MySQL va PostgreSQL.
- Tach extract logic khoi transform logic.
- Lam diem bat dau cho cac transform warehouse.

Cau tra loi ngan gon bang tieng Anh:

> The staging schema stores raw copies of source tables from MySQL. It makes debugging easier and creates a clean boundary between extraction and transformation.

## 6. Warehouse fact and dimension tables

![pgAdmin warehouse tables](images/runtime-screenshots/05-pgadmin-warehouse-tables.png)

Hinh nay cho thay schema `warehouse` co cac bang:

```text
dim_customers
dim_dates
dim_geolocation
dim_payments
dim_products
dim_sellers
fact_order_items
fact_payments
```

Day la dimensional model cua project.

Co 2 fact table (xem `docs/WAREHOUSE_DESIGN.md`):

- `fact_order_items` (1 dong = 1 mon): price, freight value, total amount, delivery time, estimated delivery time
- `fact_payments` (1 dong = 1 lan thanh toan): payment value

Dimension tables dung de cat lat du lieu theo customer, date, geography, payment, product va seller.

Cau tra loi ngan gon bang tieng Anh:

> The warehouse schema uses a simple star schema. There are two fact tables, fact_order_items (one row per order item) and fact_payments (one row per payment line), and the surrounding dimensions provide descriptive context such as customer, product, seller, date, payment, and geography.

## 7. Docker Desktop containers

![Docker Desktop containers](images/runtime-screenshots/06-docker-desktop-containers.png)

Hinh nay cho thay Docker Desktop dang chay cac container cua project.

Nhung service quan trong:

```text
airflow-webserver
airflow-scheduler
pgadmin
de_psql
postgres
mysql
```

Y nghia:

- `airflow-webserver`: Airflow UI tai `localhost:8080`.
- `airflow-scheduler`: doc DAG va dieu phoi task.
- `pgadmin`: UI xem PostgreSQL tai `localhost:5050`.
- `de_psql`: PostgreSQL data warehouse tai host port `5433`.
- `postgres`: Airflow metadata database.
- `mysql`: source database gia lap tai host port `3307`.

Hinh nay la evidence rang local stack dang chay day du, khong chi co code tren repo.

Cau tra loi ngan gon bang tieng Anh:

> Docker Desktop shows the full local data stack running as containers: Airflow for orchestration, MySQL as the source database, PostgreSQL as the warehouse, a separate PostgreSQL instance for Airflow metadata, and pgAdmin for database inspection.

## 8. Cach trinh bay trong phong van

Neu interviewer hoi ve cac hinh nay, co the noi:

> These screenshots demonstrate that the project is running end to end. Airflow shows the DAG structure and task execution history. pgAdmin shows that PostgreSQL has separate staging, warehouse, and mart schemas, with raw staging tables, fact and dimension tables, and curated BI marts. Docker Desktop shows that the full local data stack is containerized and running consistently.

Ban nen nhan manh 3 diem:

- Airflow chung minh orchestration va monitoring.
- pgAdmin chung minh data warehouse layers da duoc tao.
- Docker Desktop chung minh environment co the reproduce bang container.
