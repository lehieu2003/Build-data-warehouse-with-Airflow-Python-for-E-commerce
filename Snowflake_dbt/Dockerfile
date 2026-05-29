FROM apache/airflow:2.9.2-python3.10

COPY Snowflake_dbt/requirements.txt /requirements.txt

RUN pip install --upgrade pip \
    && pip install -r /requirements.txt
