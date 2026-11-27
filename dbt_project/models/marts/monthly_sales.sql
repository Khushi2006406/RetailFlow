SELECT
    DATE_TRUNC('month', order_date) AS sales_month,
    COUNT(order_id) AS total_orders,
    SUM(quantity * unit_price) AS total_sales
FROM {{ ref('stg_retail_sales') }}
GROUP BY DATE_TRUNC('month', order_date)
ORDER BY sales_month