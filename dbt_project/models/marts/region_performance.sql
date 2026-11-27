SELECT
    region,
    COUNT(order_id) AS total_orders,
    SUM(quantity) AS total_quantity,
    SUM(quantity * unit_price) AS total_sales
FROM {{ ref('stg_retail_sales') }}
GROUP BY region
ORDER BY total_sales DESC