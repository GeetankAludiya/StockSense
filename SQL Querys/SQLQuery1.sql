use stocksence


SELECT
    DAY(order_date) AS day_of_month,
    COUNT(*) AS total_orders
FROM dbo.orders
GROUP BY DAY(order_date)
ORDER BY day_of_month;