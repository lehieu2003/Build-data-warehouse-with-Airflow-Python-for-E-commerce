# Docker trong project nay

Tai lieu nay giai thich vai tro cua Docker trong project data warehouse e-commerce, cach doc hai Dockerfile, va cach chung lien ket voi Docker Compose.

Sau khi doc xong, ban se biet:

- Dockerfile nao dung cho local development.
- Dockerfile nao dung cho deploy demo tren Render.
- Docker Compose chay nhung service nao.
- Khi nao can build lai image.
- Cach debug cac loi Docker/Airflow co ban.

## 1. Docker dung de lam gi?

Docker giup dong goi toan bo moi truong chay data pipeline vao cac container rieng biet. Thay vi cai truc tiep Airflow, MySQL, PostgreSQL, pgAdmin va Python packages tren may, project chay chung qua Docker Compose.

Kien truc local cua project gom:

```text
Docker Compose
├── airflow-webserver
├── airflow-scheduler
├── airflow-init
├── airflow-cli
├── postgres          # Airflow metadata database
├── mysql             # source database gia lap
├── de_psql           # PostgreSQL data warehouse
└── pgadmin           # UI de xem PostgreSQL
```

Docker giup project de setup lai tren may khac, de test trong CI, va tranh loi do khac version Python, Airflow, database driver hoac package he thong.

## 2. Co may Dockerfile?

Project co hai Dockerfile:

```text
Dockerfile
Dockerfile.render
```

Hai file nay khong phai trung lap. Chung phuc vu hai moi truong khac nhau.

## 3. Dockerfile local

`Dockerfile` la image Airflow dung cho local Docker Compose.

No bat dau tu image chinh thuc:

```dockerfile
FROM apache/airflow:2.9.2-python3.10
```

Image nay da co san Airflow va Python 3.10. Project chi can bo sung:

- Python dependencies trong `requirements.txt`.
- DAG trong `embedded_dags`.

Logic chinh:

```dockerfile
COPY requirements.txt /requirements.txt
COPY embedded_dags /opt/airflow/dags

RUN pip install --upgrade pip
RUN pip install -r /requirements.txt
```

Trong local environment, Docker Compose dung `build: .`, nen Airflow services se build image tu Dockerfile nay.

Image nay duoc dung boi cac service Airflow:

```text
airflow-webserver
airflow-scheduler
airflow-init
airflow-cli
```

## 4. Dockerfile.render

`Dockerfile.render` dung cho deploy demo Airflow len Render.

Render khac local Docker Compose vi no khong chay ca multi-container stack nhu local. Vi vay Dockerfile nay cau hinh Airflow theo cach nhe hon:

```text
SequentialExecutor
SQLite metadata database
custom render start script
```

Nhung cau hinh quan trong:

```dockerfile
ENV AIRFLOW_HOME=/opt/airflow/render-home
ENV AIRFLOW__CORE__DAGS_FOLDER=/opt/airflow/dags
ENV AIRFLOW__CORE__PLUGINS_FOLDER=/opt/airflow/plugins
ENV AIRFLOW__CORE__LOAD_EXAMPLES=False
ENV AIRFLOW__CORE__EXECUTOR=SequentialExecutor
ENV AIRFLOW__DATABASE__SQL_ALCHEMY_CONN=sqlite:////opt/airflow/render-home/airflow.db
```

Y nghia:

- `AIRFLOW_HOME`: thu muc Airflow rieng cho Render.
- `DAGS_FOLDER`: noi Airflow doc DAG.
- `PLUGINS_FOLDER`: noi Airflow doc custom operators/plugins.
- `LOAD_EXAMPLES=False`: tat DAG example de UI gon hon.
- `SequentialExecutor`: executor don gian, phu hop demo nhe.
- `sqlite`: metadata database noi bo cho Airflow demo.

File nay cung copy them:

```text
embedded_dags
plugins
scripts/render-start.sh
```

Sau do chay:

```dockerfile
RUN airflow db init
CMD ["bash", "-c", "/opt/airflow/scripts/render-start.sh"]
```

No khoi tao Airflow metadata database va dung script rieng de start Airflow tren Render.

## 5. Docker Compose dung Dockerfile nhu the nao?

Trong local, `docker-compose.yaml` co cau hinh chung cho cac service Airflow:

```yaml
x-airflow-common:
  build: .
```

`build: .` nghia la Docker Compose build image tu Dockerfile mac dinh trong thu muc goc.

Vi vay khi chay:

```powershell
docker compose build
```

Docker se build image Airflow local tu `Dockerfile`, khong phai `Dockerfile.render`.

## 6. Vai tro cac service trong Docker Compose

### airflow-webserver

Chay giao dien Airflow UI.

Truy cap:

```text
http://localhost:8080
```

Tai khoan mac dinh:

```text
username: airflow
password: airflow
```

### airflow-scheduler

Doc DAG, lap lich task, va dieu phoi task run.

Neu DAG khong hien trong UI hoac task khong chay, thuong can xem log cua service nay.

### airflow-init

Khoi tao Airflow metadata database, tao user Airflow mac dinh, va migrate database.

Service nay thuong chay xong roi thoat.

### airflow-cli

Dung de chay lenh Airflow CLI trong container, vi du:

```powershell
docker compose run --rm airflow-cli dags list
docker compose run --rm airflow-cli dags list-import-errors
```

### postgres

Day la PostgreSQL metadata database cua Airflow.

No chi luu thong tin noi bo cua Airflow, vi du:

- DAG runs
- task instances
- users
- Airflow metadata

Day khong phai data warehouse cua project.

### mysql

Day la source database gia lap cho he thong e-commerce.

CSV Olist duoc load vao MySQL truoc, sau do Airflow extract du lieu tu MySQL.

MySQL duoc expose ra may host qua:

```text
localhost:3307
```

Ben trong Docker network, Airflow ket noi toi:

```text
mysql:3306
```

### de_psql

Day la PostgreSQL data warehouse cua project.

No chua cac schema:

```text
staging
warehouse
mart
```

PostgreSQL warehouse duoc expose ra may host qua:

```text
localhost:5433
```

Ben trong Docker network, Airflow va pgAdmin ket noi toi:

```text
de_psql:5432
```

### pgadmin

pgAdmin la UI de xem PostgreSQL warehouse.

Truy cap:

```text
http://localhost:5050
```

Dang nhap:

```text
email: admin@local.com
password: admin
```

Sau khi login, tao server toi warehouse voi:

```text
Host: de_psql
Port: 5432
Database: postgres
Username: admin
Password: admin
```

## 7. Lenh Docker hay dung

Build image:

```powershell
docker compose build
```

Start tat ca service:

```powershell
docker compose up -d
```

Xem trang thai container:

```powershell
docker compose ps
```

Xem log Airflow scheduler:

```powershell
docker compose logs airflow-scheduler
```

Xem log Airflow webserver:

```powershell
docker compose logs airflow-webserver
```

Dung container:

```powershell
docker compose down
```

Dung container va xoa volume database:

```powershell
docker compose down -v
```

Can than voi `down -v` vi lenh nay xoa du lieu trong MySQL, PostgreSQL warehouse va Airflow metadata database.

## 8. Khi nao can build lai image?

Can chay lai:

```powershell
docker compose build
```

khi thay doi:

- `Dockerfile`
- `requirements.txt`
- `embedded_dags` neu DAG duoc copy vao image
- package Python can cai them

Neu chi sua file duoc mount volume vao container, doi khi chi can restart service. Tuy nhien voi project nay, cach an toan cho nguoi moi la build lai sau khi sua dependency hoac DAG.

## 9. Loi thuong gap

### Dang nhap Airflow khong duoc

Kiem tra ban co dang mo dung URL khong:

```text
Airflow UI: http://localhost:8080
```

Tai khoan Airflow:

```text
airflow / airflow
```

Neu ban dang o `localhost:5050`, do la pgAdmin, khong phai Airflow.

### Dang nhap pgAdmin khong duoc

pgAdmin yeu cau username dang email.

Dung:

```text
admin@local.com / admin
```

Khong dung:

```text
airflow / airflow
```

### DAG khong hien trong Airflow UI

Kiem tra DAG parse error:

```powershell
docker compose run --rm airflow-cli dags list-import-errors
```

Kiem tra scheduler log:

```powershell
docker compose logs airflow-scheduler
```

### Airflow khong ket noi duoc MySQL

Ben trong Docker network, host phai la:

```text
mysql
```

Khong dung `localhost` trong Airflow connection, vi `localhost` trong container la chinh container Airflow.

### Airflow khong ket noi duoc PostgreSQL warehouse

Ben trong Docker network, host phai la:

```text
de_psql
```

Port ben trong network la:

```text
5432
```

Port `5433` chi dung tu may host ben ngoai Docker.

## 10. Cau tra loi phong van ve Docker trong project

Ban co the tra loi ngan gon:

> Docker is used to containerize the whole local data stack. Instead of installing Airflow, MySQL, PostgreSQL, pgAdmin, and Python dependencies directly on my machine, I run them as isolated containers through Docker Compose. The local Dockerfile builds the custom Airflow image with the project dependencies and DAGs, while Docker Compose runs Airflow, the source MySQL database, the PostgreSQL warehouse, the Airflow metadata database, and pgAdmin. This makes the project reproducible and easier to run on another machine.

Neu muon noi them ve Render:

> I also have a separate Dockerfile for Render deployment. The Render image uses a lighter Airflow setup with SequentialExecutor and SQLite metadata database, because Render is only used as a demo environment rather than the full local multi-container data stack.
