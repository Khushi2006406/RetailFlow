SELECT
    region,
    product,
    DATE_TRUNC('month', order_date)::DATE AS sales_month,
    COUNT(*) AS total_orders,
    SUM(quantity) AS total_quantity,
    SUM(total_amount)::NUMERIC(14,2) AS total_sales,
    COUNT(DISTINCT customer_id) AS unique_customers

FROM {{ ref('stg_retail_sales') }}

GROUP BY
    region,
    product,
    DATE_TRUNC('month', order_date)