# Snowflake + dbt Workflow

Thu muc nay la workflow moi, tach rieng khoi pipeline PostgreSQL cu.

```text
CSV / MySQL
   -> Apache Airflow
   -> Snowflake RAW
   -> dbt
   -> Snowflake STAGING / MART
   -> Power BI Dashboard
```

## 1. Chuan bi Snowflake

Chay trong Snowflake worksheet, thay role/warehouse/database neu ban muon dung ten khac:

```sql
create warehouse if not exists COMPUTE_WH;
create database if not exists ECOMMERCE_DW;
create schema if not exists ECOMMERCE_DW.RAW;
create schema if not exists ECOMMERCE_DW.STAGING;
create schema if not exists ECOMMERCE_DW.MART;
```

Neu role trong `.env` khong co quyen `create database`, hay chay file `setup_snowflake.sql` trong Snowsight bang role co quyen truoc, sau do cap quyen `usage` cho role ma Airflow dung.

## 2. Tao file env

Trong thu muc `Snowflake_dbt`, copy file mau:

```powershell
Copy-Item .env.example .env
```

Sua cac bien Snowflake trong `.env`:

```text
SNOWFLAKE_ACCOUNT=...
SNOWFLAKE_USER=...
SNOWFLAKE_PASSWORD=...
SNOWFLAKE_ROLE=...
SNOWFLAKE_WAREHOUSE=...
SNOWFLAKE_DATABASE=ECOMMERCE_DW
```

`SNOWFLAKE_ACCOUNT` phai la account identifier dung cho Snowflake connector, khong phai ten user. Neu URL Snowsight cua ban la dang `https://app.snowflake.com/<org>/<account>/...`, thuong gia tri can dung la `<org>-<account>`. Neu URL cu la dang account locator, gia tri thuong co them region/cloud, vi du `abc12345.ap-southeast-1.aws`.

## 3. Build va start Airflow/MySQL

```powershell
cd Snowflake_dbt
docker compose build
docker compose up airflow-init
docker compose up -d postgres mysql airflow-webserver airflow-scheduler
```

Airflow UI:

```text
http://localhost:8080
username: airflow
password: airflow
```

## 4. Load CSV vao MySQL source

Chay tu thu muc `Snowflake_dbt`:

```powershell
docker compose exec mysql mysql --local-infile=1 -uadmin -padmin olist -e "source /tmp/load_dataset/olist.sql"
docker compose exec mysql mysql --local-infile=1 -uadmin -padmin olist -e "source /tmp/load_dataset/load_data.sql"
```

Kiem tra source:

```powershell
docker compose exec mysql mysql -uadmin -padmin olist -e "select count(*) as orders_count from orders;"
```

## 5. Tao Airflow connections

MySQL connection:

```powershell
docker compose run --rm airflow-cli connections add mysql --conn-type mysql --conn-host mysql --conn-login admin --conn-password admin --conn-schema olist --conn-port 3306
```

Snowflake connection:

```powershell
docker compose run --rm airflow-cli bash -lc 'airflow connections delete snowflake || true'
docker compose run --rm airflow-cli bash -lc 'airflow connections add snowflake --conn-type snowflake --conn-login "$SNOWFLAKE_USER" --conn-password "$SNOWFLAKE_PASSWORD" --conn-schema RAW --conn-extra "{\"account\":\"$SNOWFLAKE_ACCOUNT\",\"warehouse\":\"$SNOWFLAKE_WAREHOUSE\",\"database\":\"$SNOWFLAKE_DATABASE\",\"role\":\"$SNOWFLAKE_ROLE\"}"'
```

Test rieng Snowflake connection truoc khi trigger DAG:

```powershell
docker compose run --rm airflow-cli bash -lc 'python - <<PY
from airflow.providers.snowflake.hooks.snowflake import SnowflakeHook
h = SnowflakeHook(snowflake_conn_id="snowflake")
print(h.get_first("select current_account(), current_database(), current_schema(), current_warehouse()"))
PY'
```

Neu gap loi `002043 Object does not exist, or operation cannot be performed` tai lenh `use database`, nghia la `SNOWFLAKE_DATABASE` chua ton tai hoac role trong connection khong co quyen `usage` tren database do.

## 6. Kiem tra dbt

```powershell
docker compose run --rm airflow-cli bash -lc "dbt parse --project-dir /opt/airflow/Snowflake_dbt/dbt_ecommerce --profiles-dir /opt/airflow/Snowflake_dbt/dbt_ecommerce/profiles"
```

## 7. Chay DAG

Kiem tra DAG load duoc:

```powershell
docker compose run --rm airflow-cli dags list
docker compose run --rm airflow-cli dags list-import-errors
```

Trigger DAG:

```powershell
docker compose run --rm airflow-cli dags unpause e_commerce_snowflake_dbt
docker compose run --rm airflow-cli dags trigger e_commerce_snowflake_dbt
```

DAG se lam 3 viec:

1. Doc MySQL source tables.
2. Full refresh vao Snowflake `RAW.RAW_*`.
3. Chay `dbt build` de tao `STAGING` va `MART`, sau do validate mart co du lieu.

## 8. Ket noi Power BI

Trong Power BI, chon Snowflake connector va ket noi:

```text
Warehouse: SNOWFLAKE_WAREHOUSE
Database: ECOMMERCE_DW
Schema: MART
```

Uu tien dung cac bang:

```text
MART_SALES_DAILY
MART_PRODUCT_PERFORMANCE
MART_CITY_REVENUE
```

## Harness System

The Harness System is a read-only CLI assistant for understanding this Snowflake/dbt pipeline. It can inspect approved project files, explain the Airflow DAG, summarize dbt models, route questions to lightweight sub-agents, and persist chat sessions.

Setup:

```powershell
cd Snowflake_dbt
pip install -r requirements.txt
```

Required environment variables:

```text
OPENAI_API_KEY=...
GPT_MODEL_NANO=gpt-4.1-nano
GPT_MODEL_MINI=gpt-4.1-mini
```

Commands:

```powershell
python harness.py inspect
python harness.py ask "What does this pipeline do?"
python harness.py chat
python harness.py sessions
```

Safety limits:

- The harness is read-only.
- It does not run Docker, Airflow, dbt, Snowflake, MySQL, or shell commands.
- It does not read `.env`, logs, dbt `target`, generated packages, or credentials.
- Runtime session files and logs are stored under `.harness/`.

Example questions:

```text
What does this pipeline do?
Explain the dbt marts.
How does data move from MySQL to Snowflake?
What does the Airflow DAG run?
Which models should Power BI use?
```
