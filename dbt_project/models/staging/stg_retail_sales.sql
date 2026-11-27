{{ config(materialized='view') }}

SELECT
    CAST(order_id AS INTEGER) AS order_id,
    CAST(order_date AS DATE) AS order_date,
    TRIM(product) AS product,
    TRIM(region) AS region,
    CAST(quantity AS INTEGER) AS quantity,
    CAST(unit_price AS NUMERIC(10,2)) AS unit_price,
    TRIM(customer_id) AS customer_id,
    (quantity * unit_price)::NUMERIC(12,2) AS total_amount

FROM {{ source('retail_raw', 'retail_sales') }}