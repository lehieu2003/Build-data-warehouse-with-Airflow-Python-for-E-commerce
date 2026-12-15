# Build-data-warehouse-with-Airflow-Python-for-E-commerce

![Airflow CI](https://github.com/lehieu2003/Build-data-warehouse-with-Airflow-Python-for-E-commerce/actions/workflows/ci.yml/badge.svg)

Tai lieu setup va giai thich chi tiet cho nguoi moi hoc Data Engineering nam o:

- [Huong dan setup, chay va hieu data pipeline](docs/SETUP_AND_PIPELINE.md)
- [Huong dan Apache Airflow cho beginner](docs/AIRFLOW_GUIDE.md)
- [Giai thich Dockerfile va Docker Compose](docs/DOCKER.md)
- [Giai thich runtime screenshots: Airflow, pgAdmin, Docker](docs/RUNTIME_SCREENSHOTS.md)
- [Troubleshooting debug Docker/Airflow CLI](docs/DEBUG_DOCKER_CLI_TROUBLESHOOTING.md)
- [Thiet ke warehouse v2: grain, surrogate key, doi chieu so lieu](docs/WAREHOUSE_DESIGN.md)
- [Data Engineer Workflow](docs/DATA_ENGINEER_WORKFLOW.md)
- [Huong dan setup CI/CD co ban cho project nay](docs/CICD_SETUP.md)
- [Huong dan CD demo len Render free](docs/CD_RENDER_FREE.md)
- [Case study debug CD Render tu log](docs/CD_DEBUG_CASE_STUDY.md)
- [Lua chon tiep theo sau khi Render free khong du RAM](docs/CD_OPTIONS_AFTER_RENDER.md)
- [Chay ETL mien phi bang GitHub Actions](docs/GITHUB_ACTIONS_ETL_FREE.md)

## Warehouse design (v2)

![Star schema](docs/images/star_schema.png)

- Two fact tables with explicit grain: `fact_order_items` (one row per order item) and
  `fact_payments` (one row per payment line). Facts store dimension **surrogate keys**.
- The first version joined items with payments in one fact, which inflated revenue by 4.6% and
  `payment_value` by 27.9%. Details and numbers: [docs/WAREHOUSE_DESIGN.md](docs/WAREHOUSE_DESIGN.md).
- Reconciliation at three levels: the `validate_fact_totals` Airflow task, 14 pandas tests
  (`python -m pytest tests -q`, also run in CI) and 36 dbt tests for the Snowflake variant.
- Verified end to end on Airflow 2.9.2 (MySQL -> Postgres, 14/14 tasks); the dbt variant was
  verified with dbt + DuckDB, not on a real Snowflake account.

![DAG](docs/images/dag_graph.png)

🚀 Just completed an exciting ELT data pipeline project focused on eCommerce data! This end-to-end pipeline extracts sales data, stages it for further analysis, and transforms it into actionable insights in a data warehouse.

Key languages and data platforms of the project:

Python and custom scripts were used to extract and load eCommerce data efficiently from CSV files and MySQL databases.
PostgreSQL served as the staging area and the final data warehouse, handling structured sales data.
Apache Airflow orchestrated the entire workflow, ensuring smooth operations from extraction to transformation.
Containerized the project using Docker for seamless environment management and consistent deployment.
Power BI provided the final layer of visualization, offering insightful sales analytics and business intelligence.
![image](https://github.com/user-attachments/assets/6eaf6963-8272-437a-9bdf-1b57bfc538e2)


![image](https://github.com/user-attachments/assets/45bd11be-7501-4d12-b33a-47399a763518)

### Dashboard with Power BI
![image](https://github.com/user-attachments/assets/5be72d62-6aa3-44c5-ab8d-6001057d7434)

![image](https://github.com/user-attachments/assets/0527464a-c116-4582-8add-ab256ba685da)

