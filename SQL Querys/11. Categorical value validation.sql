use stocksence

SELECT
    order_status,
    COUNT(*) AS total_orders,
    CAST(
        COUNT(*) * 100.0 / SUM(COUNT(*)) OVER ()
        AS DECIMAL(5,2)
    ) AS percentage
FROM dbo.orders
GROUP BY order_status
ORDER BY total_orders DESC;



--check the impact of each order status on our forecasting target.
SELECT
    o.order_status,
    COUNT(DISTINCT o.order_id) AS total_orders,
    SUM(CAST(oi.quantity AS BIGINT)) AS total_quantity,
    SUM(oi.net_sales) AS total_net_sales
FROM dbo.orders o
JOIN dbo.order_items oi
    ON o.order_id = oi.order_id
GROUP BY o.order_status
ORDER BY total_orders DESC;






DECLARE @sql NVARCHAR(MAX);

SELECT @sql = STRING_AGG(
    CAST(
        'SELECT ' +
        QUOTENAME(t.name, '''') + ' AS table_name, ' +
        QUOTENAME(c.name, '''') + ' AS column_name, ' +
        'CAST(' + QUOTENAME(c.name) +
        ' AS NVARCHAR(4000)) AS category_value, ' +
        'COUNT_BIG(*) AS total_count, ' +
        'CAST(COUNT_BIG(*) * 100.0 /
        SUM(COUNT_BIG(*)) OVER () AS DECIMAL(6,2))
        AS percentage ' +
        'FROM dbo.' + QUOTENAME(t.name) +
        ' GROUP BY CAST(' + QUOTENAME(c.name) +
        ' AS NVARCHAR(4000))'
    AS NVARCHAR(MAX)),
    ' UNION ALL '
)
FROM sys.tables t
JOIN sys.columns c
    ON t.object_id = c.object_id
WHERE t.schema_id = SCHEMA_ID('dbo')
AND t.name IN (
    'orders',
    'order_items',
    'products',
    'inventory',
    'returns',
    'shipments',
    'marketing_campaigns',
    'fulfillment_operations',
    'purchase_orders',
    'suppliers',
    'warehouses'
)
AND (
    TYPE_NAME(c.system_type_id) IN
        ('varchar', 'nvarchar', 'char', 'nchar', 'bit')
    OR c.name LIKE '%[_]flag'
    OR c.name IN ('stockout_next_7_days')
)
AND c.name NOT LIKE '%[_]id'
AND c.name NOT IN (
    'product_name',
    'warehouse_name',
    'supplier_name',
    'campaign_name'
);

SET @sql = @sql +
    ' ORDER BY table_name, column_name, total_count DESC;';

EXEC sp_executesql @sql;







SELECT
    p.category_name AS product_category,
    oi.category_name AS order_item_category,
    COUNT(*) AS mismatch_count
FROM dbo.order_items oi
JOIN dbo.products p
    ON oi.product_id = p.product_id
WHERE oi.category_name <> p.category_name
   OR (oi.category_name IS NULL 
       AND p.category_name IS NOT NULL)
   OR (oi.category_name IS NOT NULL 
       AND p.category_name IS NULL)
GROUP BY p.category_name, oi.category_name;



SELECT
    category_name,
    COUNT(*) AS total_products
FROM dbo.products
GROUP BY category_name
ORDER BY total_products DESC;







SELECT
    MIN(oi.quantity) AS min_quantity,
    MAX(oi.quantity) AS max_quantity,
    COUNT(CASE WHEN oi.quantity <= 0 THEN 1 END)
        AS invalid_quantity,

    MIN(oi.gross_sales) AS min_gross_sales,
    MAX(oi.gross_sales) AS max_gross_sales,
    COUNT(CASE WHEN oi.gross_sales < 0 THEN 1 END)
        AS negative_gross_sales,

    MIN(oi.net_sales) AS min_net_sales,
    MAX(oi.net_sales) AS max_net_sales,
    COUNT(CASE WHEN oi.net_sales < 0 THEN 1 END)
        AS negative_net_sales,

    MIN(oi.discount_amount) AS min_discount,
    MAX(oi.discount_amount) AS max_discount,
    COUNT(CASE WHEN oi.discount_amount < 0 THEN 1 END)
        AS negative_discount

FROM dbo.order_items oi
JOIN dbo.orders o
    ON oi.order_id = o.order_id
WHERE o.order_status IN ('Delivered', 'Shipped', 'Returned');