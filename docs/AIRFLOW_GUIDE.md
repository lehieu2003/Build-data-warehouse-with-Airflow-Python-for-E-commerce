# Apache Airflow guide cho beginner

Tai lieu nay giai thich Apache Airflow theo dung project data warehouse e-commerce nay. Muc tieu la giup nguoi moi hieu Airflow dung de lam gi, project dang cau hinh Airflow nhu the nao, cach doc DAG, cach trigger pipeline, cach xem log, va cach debug loi thuong gap.

Sau khi doc xong, ban nen lam duoc cac viec sau:

- Mo Airflow UI va dang nhap dung tai khoan.
- Hieu cac service Airflow trong Docker Compose.
- Hieu DAG `e_commerce_dw_etl` dang chay luong nao.
- Biet task nao doc MySQL, task nao ghi PostgreSQL.
- Biet cach tao Airflow Connections.
- Biet xem log khi task fail.
- Biet giai thich Airflow trong phong van Data Engineer/Data Product Engineer.

## 1. Airflow la gi?

Apache Airflow la cong cu orchestration.

No khong phai database. No cung khong phai engine xu ly du lieu nhu Spark. Airflow dung de dieu phoi cac buoc trong mot workflow.

Trong data engineering, mot pipeline thuong co nhieu buoc:

```text
extract data
-> validate data
-> transform data
-> load warehouse
-> publish mart
-> refresh dashboard
```

Airflow giup ban:

- Dinh nghia cac buoc nay thanh DAG.
- Dat thu tu task nao chay truoc, task nao chay sau.
- Schedule pipeline chay hang ngay, hang gio, hoac trigger thu cong.
- Xem task nao success, task nao failed.
- Xem log cua tung task.
- Retry task khi loi.
- Quan ly connection toi database/API.

Trong project nay, Airflow dieu phoi pipeline:

```text
MySQL source
-> PostgreSQL staging
-> PostgreSQL warehouse
-> PostgreSQL mart
-> Power BI
```

## 2. Tu khoa quan trong trong Airflow

### DAG

DAG la viet tat cua Directed Acyclic Graph.

Voi beginner, co the hieu don gian:

> DAG la mot workflow gom nhieu task va thu tu chay giua cac task.

Trong project nay, DAG chinh la:

```text
e_commerce_dw_etl
```

DAG nay mo ta pipeline data warehouse e-commerce.

### Task

Task la mot buoc nho trong DAG.

Vi du:

```text
extract_and_load_to_staging
transform_dim_customers
transform_fact_order_items
publish_mart_sales_daily
```

Moi task nen lam mot viec ro rang. Khi task fail, Airflow cho phep xem log cua rieng task do.

### Operator

Operator la loai task.

Trong project nay, phan lon task dung:

```text
PythonOperator
```

`PythonOperator` nghia la task se chay mot Python function.

Vi du:

```text
task_id: transform_dim_products
python_callable: transform_dim_products
```

Nghia la task Airflow ten `transform_dim_products` se chay Python function cung ten.

### TaskGroup

TaskGroup dung de gom nhieu task lai thanh mot nhom tren UI.

Trong project nay co cac TaskGroup:

```text
extract
transform
load
publish_marts
```

TaskGroup giup DAG de nhin hon tren Airflow Graph view.

### DAG Run

DAG Run la mot lan chay cua DAG.

Vi du neu ban trigger DAG 5 lan, Airflow se co 5 DAG Runs.

Moi DAG Run co trang thai rieng:

```text
success
failed
running
queued
```

### Task Instance

Task Instance la mot lan chay cu the cua mot task trong mot DAG Run.

Vi du:

```text
DAG: e_commerce_dw_etl
DAG Run: manual__2026-05-26...
Task: transform_fact_order_items
```

Do la mot task instance.

### Schedule

Schedule la lich chay cua DAG.

Trong project nay:

```python
schedule_interval = timedelta(days=1)
```

Nghia la DAG co the chay hang ngay.

Khi chay test mode:

```python
schedule_interval = None
```

Nghia la khong schedule tu dong, chi trigger thu cong.

### Catchup

`catchup=False` nghia la Airflow khong backfill tat ca cac ngay trong qua khu.

Vi du DAG co `start_date` tu nam 2024, neu `catchup=True`, Airflow co the co gang tao run cho rat nhieu ngay da qua. Voi project hoc tap, dieu do khong can thiet.

Project nay dung:

```python
catchup=False
```

Day la lua chon phu hop cho local demo.

## 3. Airflow trong project nay chay o dau?

Project chay Airflow bang Docker Compose.

Nhung service Airflow chinh:

```text
airflow-webserver
airflow-scheduler
airflow-init
airflow-cli
postgres
```

Luu y: `postgres` o day la Airflow metadata database, khong phai data warehouse.

### airflow-webserver

Day la UI cua Airflow.

Mo tren browser:

```text
http://localhost:8080
```

Dang nhap:

```text
username: airflow
password: airflow
```

Dung UI de:

- Xem danh sach DAG.
- Trigger DAG.
- Xem Graph/Grid.
- Xem log task.
- Quan ly connections.

### airflow-scheduler

Scheduler la thanh phan doc DAG va quyet dinh task nao can chay.

Neu scheduler khong chay, DAG co the hien UI nhung task khong duoc dieu phoi dung.

Kiem tra log scheduler:

```powershell
docker compose logs airflow-scheduler
```

### airflow-init

Service nay khoi tao Airflow metadata database va tao user admin mac dinh.

Trong Docker Compose, service nay co cac bien:

```text
_AIRFLOW_DB_MIGRATE=true
_AIRFLOW_WWW_USER_CREATE=true
_AIRFLOW_WWW_USER_USERNAME=airflow
_AIRFLOW_WWW_USER_PASSWORD=airflow
```

Nghia la khi khoi tao, Airflow se migrate metadata database va tao user `airflow`.

### airflow-cli

Service nay dung de chay command line cua Airflow.

Vi du:

```powershell
docker compose run --rm airflow-cli dags list
docker compose run --rm airflow-cli dags list-import-errors
docker compose run --rm airflow-cli connections list
```

Dung CLI khi can debug nhanh hoac setup connection.

### postgres

Day la PostgreSQL metadata database cua Airflow.

No luu:

- DAG runs
- task instances
- users
- connections metadata
- Airflow variables
- scheduler metadata

No khong luu du lieu e-commerce warehouse.

Trong project nay, data warehouse that su la service:

```text
de_psql
```

## 4. Phan biet Airflow metadata database va data warehouse

Day la diem beginner hay nham.

Project co 2 PostgreSQL container:

```text
postgres
de_psql
```

### postgres

`postgres` la database noi bo cua Airflow.

Airflow dung no de nho:

- DAG nao da chay.
- Task nao success/failed.
- User nao dang nhap.
- Connection nao da tao.

Ban khong query business data trong database nay.

### de_psql

`de_psql` la data warehouse cua project.

Pipeline ghi du lieu vao day:

```text
staging
warehouse
mart
```

Power BI va pgAdmin nen ket noi vao `de_psql`, khong phai `postgres`.

Tom tat:

```text
postgres = Airflow metadata database
de_psql  = e-commerce data warehouse
```

## 5. DAG chinh cua project

DAG chinh ten:

```text
e_commerce_dw_etl
```

Mo ta:

```text
ETL process for E-commerce Data Warehouse
```

Workflow:

```text
extract -> transform -> load -> publish_marts
```

Ve logic data:

```text
MySQL
-> PostgreSQL staging
-> PostgreSQL warehouse
-> PostgreSQL mart
```

## 6. Extract group

Task:

```text
extract_and_load_to_staging
```

Task nay lam viec sau:

1. Ket noi toi MySQL source bang connection id `mysql`.
2. Doc cac bang source thanh Pandas DataFrame.
3. Ghi tung DataFrame vao PostgreSQL schema `staging`.

Danh sach bang source:

```text
product_category_name_translation
geolocation
sellers
customers
products
orders
order_items
payments
order_reviews
```

Bang staging tuong ung:

```text
stg_product_category_name_translation
stg_geolocation
stg_sellers
stg_customers
stg_products
stg_orders
stg_order_items
stg_payments
stg_order_reviews
```

Task nay dung:

```text
MySQLOperators("mysql")
PostgresOperators("postgres")
```

Y nghia:

- `mysql`: Airflow connection toi MySQL source.
- `postgres`: Airflow connection toi PostgreSQL warehouse.

Staging load dung:

```text
if_exists="replace"
```

Nghia la moi lan chay, bang staging cu bi replace bang du lieu moi.

Day la cach de hoc va demo de lap lai. Production nen can incremental load hoac CDC.

## 7. Transform group

Transform group tao cac dimension tables.

Danh sach task:

```text
transform_dim_customers
transform_dim_products
transform_dim_sellers
transform_dim_geolocation
transform_dim_dates
transform_dim_payments
```

### transform_dim_customers

Doc:

```text
staging.stg_customers
```

Xu ly:

- Chuyen `customer_unique_id` ve string.
- Chuan hoa zip code thanh 5 chu so.
- Chuan hoa city dang title case.
- Chuan hoa state dang uppercase.
- Tao `customer_key`.
- Them `effective_date`, `end_date`, `is_current`.

Ghi:

```text
warehouse.dim_customers
```

### transform_dim_products

Doc:

```text
staging.stg_products
staging.stg_product_category_name_translation
```

Xu ly:

- Join product voi bang category translation.
- Them category English name.
- Fill missing category thanh `Unknown`.
- Fill missing product weight/size thanh 0.
- Tao `product_key`.
- Them `last_updated`.

Ghi:

```text
warehouse.dim_products
```

### transform_dim_sellers

Doc:

```text
staging.stg_sellers
```

Xu ly:

- Chuan hoa zip code.
- Chuan hoa city.
- Chuan hoa state.
- Tao `seller_key`.
- Them `last_updated`.

Ghi:

```text
warehouse.dim_sellers
```

### transform_dim_geolocation

Doc:

```text
staging.stg_geolocation
```

Xu ly:

- Chuan hoa zip code.
- Chuan hoa city.
- Chuan hoa state.
- Drop duplicate theo zip code.
- Tao `geolocation_key`.

Ghi:

```text
warehouse.dim_geolocation
```

### transform_dim_dates

Task nay khong doc source table.

No tu tao date range:

```text
2016-01-01 -> 2025-12-31
```

Tao cac cot:

```text
date_key
day
month
year
quarter
day_of_week
day_name
month_name
is_weekend
```

Ghi:

```text
warehouse.dim_dates
```

### transform_dim_payments

Doc:

```text
staging.stg_payments
```

Xu ly:

- Chuan hoa `payment_type` ve lowercase.
- Fill missing `payment_installments`.
- Tao `payment_key`.
- Drop duplicate theo `payment_type` va `payment_installments`.

Ghi:

```text
warehouse.dim_payments
```

## 8. Load group

Group nay co 3 task:

```text
transform_fact_order_items   (chay song song)
transform_fact_payments      (chay song song)
validate_fact_totals         (chay sau hai task tren)
```

Hai task dau tao 2 fact table:

```text
warehouse.fact_order_items   grain: 1 mon trong don (order_id + order_item_id)
warehouse.fact_payments      grain: 1 lan thanh toan (order_id + payment_sequential)
```

Logic nam trong `plugins/warehouse_transforms.py` (pandas thuan, test duoc ngoai Airflow).
`fact_order_items` doc `staging.stg_orders`, `stg_order_items`, `stg_customers`; `fact_payments`
doc `stg_payments` va `stg_orders`. Ca hai tra cuu surrogate key tu dimension bang left join.

Metric trong `fact_order_items`:

```text
total_amount = price + freight_value
delivery_time = delivered_customer_date - order_purchase_timestamp
estimated_delivery_time = estimated_delivery_date - order_purchase_timestamp
```

Task `validate_fact_totals` so tong `price + freight_value` va `payment_value` trong fact voi
staging, lech qua 0.05 thi fail DAG.

Luu y quan trong cho phong van:

- **Grain la gi?** "Moi dong cua bang nay dai dien cho cai gi?" Bang cu join items voi payments
  nen moi mon bi nhan theo so lan thanh toan, doanh thu cao hon that 4.6%. Tach thanh 2 fact,
  moi fact mot grain.
- Fact luu **surrogate key** cua dimension (so nguyen), khong phai business id. Khong de hai cot
  cung ten key nhung khac nghia o fact va dim.
- Xem them `docs/WAREHOUSE_DESIGN.md`.

## 9. Publish marts group

Group nay tao cac bang tong hop trong schema:

```text
mart
```

Task dau tien:

```text
create_mart_schema
```

No chay SQL:

```sql
CREATE SCHEMA IF NOT EXISTS mart;
```

Sau do chay song song 3 task:

```text
publish_mart_sales_daily
publish_mart_product_performance
publish_mart_city_revenue
```

### publish_mart_sales_daily

Tao:

```text
mart.mart_sales_daily
```

Metric:

- `order_count`
- `total_revenue`
- `average_order_value`

Grain:

```text
1 row per order_date
```

### publish_mart_product_performance

Tao:

```text
mart.mart_product_performance
```

Metric:

- `order_count`
- `total_quantity`
- `total_revenue`
- `avg_item_price`

Grain:

```text
1 row per product
```

### publish_mart_city_revenue

Tao:

```text
mart.mart_city_revenue
```

Metric:

- `order_count`
- `total_revenue`

Grain:

```text
1 row per city/state
```

## 10. Dependency cua DAG

Cuoi file DAG co dependency:

```python
extract_group >> transform_group >> load_group
load_group >> publish_marts_group
```

Nghia la:

```text
extract chay xong
-> transform moi chay
-> load moi chay
-> publish_marts moi chay
```

Trong `publish_marts_group`, task `create_mart_schema` phai chay truoc 3 task mart:

```python
task_create_mart_schema >> [
    task_mart_sales_daily,
    task_mart_product_performance,
    task_mart_city_revenue,
]
```

Nghia la Airflow dam bao schema `mart` ton tai truoc khi insert data vao mart tables.

## 11. Airflow Connections trong project

DAG dung 2 connection id:

```text
mysql
postgres
```

### Connection `mysql`

Dung de ket noi toi MySQL source database.

Ben trong Docker network:

```text
host: mysql
port: 3306
schema/database: olist
login: admin
password: admin
```

Lenh tao:

```powershell
docker compose run --rm airflow-cli connections add mysql --conn-type mysql --conn-host mysql --conn-login admin --conn-password admin --conn-schema olist --conn-port 3306
```

### Connection `postgres`

Dung de ket noi toi PostgreSQL warehouse `de_psql`.

Ben trong Docker network:

```text
host: de_psql
port: 5432
schema/database: postgres
login: admin
password: admin
```

Lenh tao:

```powershell
docker compose run --rm airflow-cli connections add postgres --conn-type postgres --conn-host de_psql --conn-login admin --conn-password admin --conn-schema postgres --conn-port 5432
```

Kiem tra connections:

```powershell
docker compose run --rm airflow-cli connections get mysql
docker compose run --rm airflow-cli connections get postgres
```

Luu y:

Trong Airflow container, khong dung `localhost` de ket noi MySQL/PostgreSQL. `localhost` trong container nghia la chinh container Airflow. Phai dung service name trong Docker network:

```text
mysql
de_psql
```

## 12. Cach chay Airflow local

Build image:

```powershell
docker compose build
```

Start services:

```powershell
docker compose up -d
```

Kiem tra container:

```powershell
docker compose ps
```

Mo Airflow:

```text
http://localhost:8080
```

Dang nhap:

```text
airflow / airflow
```

Neu chua thay DAG, doi 30-60 giay de scheduler parse DAG.

## 13. Cach trigger DAG

Co 2 cach.

### Trigger bang UI

1. Mo Airflow UI.
2. Tim DAG `e_commerce_dw_etl`.
3. Bat toggle DAG neu dang off.
4. Bam nut Trigger DAG.
5. Vao Grid hoac Graph de theo doi.

### Trigger bang CLI

```powershell
docker compose run --rm airflow-cli dags trigger e_commerce_dw_etl
```

Xem danh sach DAG:

```powershell
docker compose run --rm airflow-cli dags list
```

Xem import errors:

```powershell
docker compose run --rm airflow-cli dags list-import-errors
```

## 14. Cach doc Airflow UI

### DAGs page

Trang DAGs hien danh sach workflow.

Ban can xem:

- DAG name.
- Owner.
- Schedule.
- Last run.
- Recent tasks status.
- Toggle on/off.

### Grid view

Grid view tot de xem lich su run.

Moi cot thuong la mot DAG Run. Moi o la mot task instance.

Mau thuong gap:

```text
green  = success
red    = failed
yellow = scheduled/queued/upstream state
blue   = running
```

Neu co task fail, click vao o do de xem details va logs.

### Graph view

Graph view tot de xem dependency.

Trong project nay, Graph view cho thay:

```text
extract -> transform -> load -> publish_marts
```

No giup giai thich pipeline voi interviewer rat tot vi thay duoc thu tu task.

### Code tab

Code tab cho xem source code DAG trong Airflow UI.

Dung khi muon nhanh chong doi chieu task trong UI voi code.

### Logs

Logs la noi quan trong nhat khi debug.

Neu task fail:

1. Click task.
2. Chon Logs.
3. Doc error tu cuoi log len.
4. Xac dinh loi do connection, SQL, missing table, Python exception hay data issue.

## 15. Nhung loi Airflow thuong gap trong project

### Loi khong dang nhap duoc

Neu ban dang o:

```text
http://localhost:5050
```

Do la pgAdmin, khong phai Airflow.

Airflow la:

```text
http://localhost:8080
```

Tai khoan:

```text
airflow / airflow
```

pgAdmin la:

```text
admin@local.com / admin
```

### DAG khong hien tren UI

Kiem tra scheduler:

```powershell
docker compose logs airflow-scheduler
```

Kiem tra import errors:

```powershell
docker compose run --rm airflow-cli dags list-import-errors
```

Nguyen nhan thuong gap:

- Python syntax error trong DAG.
- Import custom operator bi loi.
- Dependency Python thieu trong image.
- Scheduler chua parse xong.

### Task fail vi khong connect duoc MySQL

Kiem tra connection `mysql`.

Trong Airflow phai la:

```text
host: mysql
port: 3306
```

Khong dung:

```text
localhost:3307
```

`localhost:3307` chi dung tu may host ben ngoai Docker.

### Task fail vi khong connect duoc PostgreSQL warehouse

Kiem tra connection `postgres`.

Trong Airflow phai la:

```text
host: de_psql
port: 5432
```

Khong dung:

```text
localhost:5433
```

`localhost:5433` chi dung tu may host ben ngoai Docker.

### Task fail vi schema staging/warehouse khong ton tai

Tao schema:

```powershell
docker exec -it de_psql psql -U admin -d postgres -c "CREATE SCHEMA IF NOT EXISTS staging; CREATE SCHEMA IF NOT EXISTS warehouse; CREATE SCHEMA IF NOT EXISTS mart;"
```

### Task extract fail vi source table khong ton tai

Co the ban chua load CSV vao MySQL.

Can chay:

```powershell
docker exec -it mysql mysql --local-infile=1 -uadmin -padmin olist -e "source /tmp/load_dataset/olist.sql"
docker exec -it mysql mysql --local-infile=1 -uadmin -padmin olist -e "source /tmp/load_dataset/load_data.sql"
```

Kiem tra count:

```powershell
docker exec -it mysql mysql -uadmin -padmin olist -e "SELECT COUNT(*) FROM orders;"
```

### Task transform_fact_order_items / transform_fact_payments fail

Task nay merge nhieu bang nen loi co the den tu:

- Staging table thieu.
- Column name khong dung.
- Date parse fail.
- Du lieu null khong duoc xu ly.
- Memory khong du khi DataFrame qua lon.

Doc log cua task:

```text
transform_fact_order_items
transform_fact_payments
validate_fact_totals
```

Neu `validate_fact_totals` fail, loi nam o logic fact: tong fact khong bang tong staging (thuong la join nhan dong hoac mat dong).

## 16. Airflow khong xu ly data thay ban

Day la diem rat quan trong.

Airflow chi dieu phoi workflow.

Logic xu ly du lieu nam o:

- Python functions trong DAG.
- Custom database operators.
- SQL query publish mart.
- Pandas transformations.

Vi du:

```text
Airflow task = transform_dim_products
Actual processing = Python function transform_dim_products()
```

Noi cach khac:

```text
Airflow says when and in what order to run.
Python/Pandas/SQL decide what data transformation happens.
```

## 17. Tai sao dung PythonOperator?

Project dung `PythonOperator` vi logic transform dang duoc viet bang Python/Pandas.

Uu diem:

- De hoc.
- De debug.
- De viet logic merge/cleaning bang Pandas.
- Phu hop dataset nho hoac project demo.

Han che:

- Du lieu phai load vao memory cua Airflow worker.
- Khong tot neu dataset rat lon.
- Production nen can SQL/dbt/Spark neu volume lon.

Neu tra loi phong van:

> I used PythonOperator because this project is a learning pipeline and the transformation logic is implemented in Python/Pandas. For larger production workloads, I would push transformations into the warehouse using SQL or dbt, or use a distributed engine if the data volume requires it.

## 18. Full refresh trong project nay

Nhieu task ghi bang voi:

```text
if_exists="replace"
```

Mart tasks dung:

```sql
TRUNCATE TABLE ...
INSERT INTO ...
```

Nghia la pipeline dang full refresh.

Uu diem:

- Don gian.
- De hoc.
- De chay lai tu dau.
- It phai quan ly state.

Nhuoc diem:

- Khong scale tot neu data lon.
- Chay lai toan bo du lieu moi lan.
- Kho dap ung SLA neu volume tang.

Production improvement:

- Incremental load.
- Watermark table.
- CDC.
- Partitioned fact tables.
- Data quality checks truoc khi publish mart.

## 19. Retry, failure va reliability

Trong `default_args` hien tai:

```python
retries = 0
retry_delay = timedelta(minutes=5)
```

Nghia la task khong retry.

Voi project hoc tap, dieu nay giup loi hien ra ngay.

Voi production, nen can:

```text
retries: 2 or 3
retry_delay: 5-10 minutes
alerting: email/Slack/Teams
data quality gates
```

Nhung khong nen retry moi loi mot cach mu quang. Neu loi do du lieu sai hoac schema mismatch, retry nhieu lan cung khong giai quyet duoc.

## 20. Monitoring trong Airflow

Airflow UI cho ban xem:

- DAG Run status.
- Task status.
- Duration.
- Logs.
- Gantt chart.
- Calendar view.
- Audit log.

Voi production, nen them:

- Alert khi DAG fail.
- Alert khi mart stale.
- Row count audit.
- Data freshness check.
- Data quality result table.

## 21. Cach debug theo thu tu dung

Khi DAG fail, dung thu tu nay:

1. Xem task nao fail trong Grid view.
2. Mo log cua task fail.
3. Doc error message cuoi log.
4. Xac dinh loi thuoc nhom nao:
   - Connection.
   - Missing source table.
   - Missing schema.
   - SQL error.
   - Python/Pandas error.
   - Data quality issue.
5. Kiem tra database tu CLI hoac pgAdmin.
6. Sua loi.
7. Clear task hoac trigger DAG lai.

Khong nen doan loi khi chua doc log.

## 22. Cac lenh Airflow huu ich

Danh sach DAG:

```powershell
docker compose run --rm airflow-cli dags list
```

Xem import errors:

```powershell
docker compose run --rm airflow-cli dags list-import-errors
```

Trigger DAG:

```powershell
docker compose run --rm airflow-cli dags trigger e_commerce_dw_etl
```

Xem connections:

```powershell
docker compose run --rm airflow-cli connections list
```

Xem mot connection:

```powershell
docker compose run --rm airflow-cli connections get mysql
docker compose run --rm airflow-cli connections get postgres
```

Xem log scheduler:

```powershell
docker compose logs airflow-scheduler
```

Xem log webserver:

```powershell
docker compose logs airflow-webserver
```

## 23. Airflow trong CI cua project

GitHub Actions khong chay full ETL data pipeline. No validate Airflow project o muc co ban.

CI lam cac viec:

- Validate Docker Compose file.
- Compile Python syntax.
- Build Airflow image.
- Start Airflow metadata database.
- Initialize Airflow metadata.
- Verify DAG can be parsed.
- Check DAG import errors.

Dieu nay bat duoc cac loi:

- Docker Compose sai.
- Python syntax sai.
- Image build fail.
- DAG import fail.
- Airflow khong parse duoc DAG.

Nhung CI chua bat duoc:

- Data quality sai.
- Transform logic sai.
- Revenue double count.
- Missing rows.
- Power BI metric sai.

Neu nang cap, co the them test cho transform logic va data quality checks.

## 24. Gioi han Airflow setup hien tai

Setup hien tai phu hop local learning.

Gioi han:

- Khong production deployment.
- Khong secret manager.
- Credentials local trong config.
- Khong alerting.
- Retry dang tat.
- Transform bang Pandas trong Airflow worker.
- Full refresh thay vi incremental.
- Chua co data quality framework.

Neu dua len production, can thiet ke lai:

- Secrets.
- RBAC.
- Alerting.
- Monitoring.
- Data quality gates.
- Incremental strategy.
- Proper executor and worker scaling.
- Separate dev/staging/prod environments.

## 25. Cau tra loi phong van ve Airflow

### Short answer

> I used Apache Airflow to orchestrate the e-commerce data warehouse pipeline. Airflow manages the workflow dependencies from extracting MySQL source tables, loading them into PostgreSQL staging, transforming them into warehouse fact and dimension tables, and publishing mart tables for BI consumption.

### Detailed answer

> In this project, Airflow is the orchestration layer. It does not store the business data and it does not act as the main processing engine. The actual processing is done with Python, Pandas, and SQL. Airflow defines the DAG structure, schedules the workflow, manages dependencies, tracks task status, and provides logs for debugging. The DAG is organized into extract, transform, load, and publish mart task groups.

### Production-aware answer

> The current Airflow setup is suitable for local learning and demonstration. For production, I would add retries, alerting, data quality checks, incremental loading, secrets management, and stronger observability. I would also consider moving heavy transformations out of Airflow workers into SQL/dbt or a distributed processing engine depending on data volume.

## 26. Cau hoi interviewer co the hoi

### Why did you use Airflow?

> I used Airflow because the pipeline has multiple dependent steps: extract, transform, load, and publish marts. Airflow makes the workflow explicit, observable, and repeatable. It also gives me task-level logs and run history, which are important for debugging data pipelines.

### What is the difference between Airflow and PostgreSQL?

> Airflow orchestrates the workflow. PostgreSQL stores the data. In this project, Airflow decides when to extract and transform data, while PostgreSQL stores staging tables, warehouse tables, and marts.

### What happens if one task fails?

> Airflow marks that task as failed and downstream tasks will not run unless their trigger rules allow it. I can inspect the task log, fix the issue, and then clear or rerun the task/DAG.

### Why use TaskGroup?

> TaskGroup makes the DAG easier to read in the UI. Instead of showing every task as a flat graph, I group related tasks into extract, transform, load, and publish marts.

### What would you improve?

> I would add data quality checks, retry policy, alerting, incremental loading, secrets management, and row count auditing. I would also clarify fact table grain and improve key mapping between fact and dimension tables.

## 27. Mental model de nho

Neu ban la beginner, hay nho:

```text
Airflow = nguoi dieu phoi cong viec
Python/Pandas/SQL = noi xu ly du lieu
MySQL = source system
PostgreSQL warehouse = noi luu du lieu analytics
Power BI = noi hien thi ket qua
```

Airflow khong lam data warehouse thay PostgreSQL. Airflow cung khong thay the Python/Pandas/SQL. Airflow giup tat ca cac buoc do chay dung thu tu, co log, co status va co kha nang debug.

