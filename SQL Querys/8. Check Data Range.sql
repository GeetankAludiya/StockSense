use StockSence

SELECT
    TABLE_NAME,
    COLUMN_NAME,
    DATA_TYPE
FROM INFORMATION_SCHEMA.COLUMNS
WHERE TABLE_SCHEMA = 'dbo'
AND DATA_TYPE IN (
    'date', 'datetime', 'datetime2', 'smalldatetime'
)
ORDER BY TABLE_NAME, COLUMN_NAME;




SELECT
    'inventory' AS table_name,
    'snapshot_date' AS column_name,
    MIN(snapshot_date) AS start_date,
    MAX(snapshot_date) AS end_date,
    DATEDIFF(DAY, MIN(snapshot_date), MAX(snapshot_date)) + 1 AS total_days,
    COUNT(DISTINCT snapshot_date) AS unique_days
FROM dbo.inventory

UNION ALL

SELECT
    'orders',
    'order_date',
    MIN(order_date),
    MAX(order_date),
    DATEDIFF(DAY, MIN(order_date), MAX(order_date)) + 1,
    COUNT(DISTINCT order_date)
FROM dbo.orders

UNION ALL

SELECT
    'orders',
    'order_timestamp',
    MIN(CAST(order_timestamp AS DATE)),
    MAX(CAST(order_timestamp AS DATE)),
    DATEDIFF(DAY, MIN(order_timestamp), MAX(order_timestamp)) + 1,
    COUNT(DISTINCT CAST(order_timestamp AS DATE))
FROM dbo.orders

UNION ALL

SELECT
    'purchase_orders',
    'order_date',
    MIN(order_date),
    MAX(order_date),
    DATEDIFF(DAY, MIN(order_date), MAX(order_date)) + 1,
    COUNT(DISTINCT order_date)
FROM dbo.purchase_orders

UNION ALL

SELECT
    'purchase_orders',
    'expected_delivery_date',
    MIN(expected_delivery_date),
    MAX(expected_delivery_date),
    DATEDIFF(DAY, MIN(expected_delivery_date), MAX(expected_delivery_date)) + 1,
    COUNT(DISTINCT expected_delivery_date)
FROM dbo.purchase_orders

UNION ALL

SELECT
    'purchase_orders',
    'actual_delivery_date',
    MIN(actual_delivery_date),
    MAX(actual_delivery_date),
    DATEDIFF(DAY, MIN(actual_delivery_date), MAX(actual_delivery_date)) + 1,
    COUNT(DISTINCT actual_delivery_date)
FROM dbo.purchase_orders;