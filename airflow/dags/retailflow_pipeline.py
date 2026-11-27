
from datetime import datetime
import psycopg2

from airflow import DAG
from airflow.operators.python import PythonOperator


DB_CONFIG = {
    "host": "host.docker.internal",
    "database": "retaildb",
    "user": "retailuser",
    "password": "retailpass123",
    "port": 5433
}


def check_retail_data():
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor()

    cur.execute("SELECT COUNT(*) FROM warehouse.retail_sales")
    count = cur.fetchone()[0]

    cur.close()
    conn.close()

    if count == 0:
        raise ValueError("No retail records found")

    print(f"Data validation successful: {count} records found")


def run_sales_transformation():
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor()

    cur.execute("CREATE SCHEMA IF NOT EXISTS analytics")

    # Recreate staging view with consistent data types
    cur.execute("""
        DROP VIEW IF EXISTS analytics.stg_retail_sales CASCADE;

        CREATE VIEW analytics.stg_retail_sales AS
        SELECT
            CAST(order_id AS INTEGER) AS order_id,
            CAST(order_date AS DATE) AS order_date,
            TRIM(product) AS product,
            TRIM(region) AS region,
            CAST(quantity AS INTEGER) AS quantity,
            CAST(unit_price AS NUMERIC(10,2)) AS unit_price,
            TRIM(customer_id) AS customer_id,
            (quantity * unit_price)::NUMERIC(12,2) AS total_amount
        FROM warehouse.retail_sales;
    """)

    # Rebuild analytics summary table
    cur.execute("""
        DROP TABLE IF EXISTS analytics.fct_sales_summary;

        CREATE TABLE analytics.fct_sales_summary AS
        SELECT
            region,
            product,
            DATE_TRUNC('month', order_date)::DATE AS sales_month,
            COUNT(*) AS total_orders,
            SUM(quantity) AS total_quantity,
            SUM(total_amount)::NUMERIC(14,2) AS total_sales,
            COUNT(DISTINCT customer_id) AS unique_customers
        FROM analytics.stg_retail_sales
        GROUP BY
            region,
            product,
            DATE_TRUNC('month', order_date);
    """)

    conn.commit()
    cur.close()
    conn.close()

    print("Sales transformation completed successfully")


def validate_analytics():
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor()

    cur.execute("SELECT COUNT(*) FROM analytics.fct_sales_summary")
    count = cur.fetchone()[0]

    cur.close()
    conn.close()

    if count == 0:
        raise ValueError("Analytics table is empty")

    print(f"Analytics validation successful: {count} summary records")


with DAG(
    dag_id="retailflow_pipeline",
    start_date=datetime(2026, 1, 1),
    schedule=None,
    catchup=False,
    tags=["RetailFlow", "Retail Analytics"]
) as dag:

    check_data = PythonOperator(
        task_id="check_retail_data",
        python_callable=check_retail_data
    )

    transform_sales = PythonOperator(
        task_id="transform_sales",
        python_callable=run_sales_transformation
    )

    validate_data = PythonOperator(
        task_id="validate_analytics",
        python_callable=validate_analytics
    )

    check_data >> transform_sales >> validate_data

