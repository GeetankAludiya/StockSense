DECLARE @sql NVARCHAR(MAX);

SELECT @sql = STRING_AGG(
    CAST(
        'SELECT ' +
        QUOTENAME(t.name, '''') + ' AS table_name, ' +
        QUOTENAME(c.name, '''') + ' AS column_name, ' +
        'COUNT_BIG(*) AS total_rows, ' +
        'COUNT_BIG(CASE WHEN ' + QUOTENAME(c.name) +
        ' IS NULL THEN 1 END) AS null_count ' +
        'FROM ' + QUOTENAME(s.name) + '.' + QUOTENAME(t.name)
    AS NVARCHAR(MAX)),
    ' UNION ALL '
)
FROM sys.tables t
JOIN sys.columns c
    ON t.object_id = c.object_id
JOIN sys.schemas s
    ON t.schema_id = s.schema_id
WHERE s.name = 'dbo'
AND t.name IN (
    'fulfillment_operations',
    'inventory',
    'order_items',
    'orders',
    'products',
    'purchase_orders',
    'suppliers',
    'warehouses'
);

SET @sql = @sql + ' ORDER BY table_name, column_name;';

EXEC sp_executesql @sql;




-- Duplicate Analysis

-- 1. Inventory duplicates
SELECT
    product_id,
    warehouse_id,
    snapshot_date,
    COUNT(*) AS duplicate_count
FROM dbo.inventory
GROUP BY product_id, warehouse_id, snapshot_date
HAVING COUNT(*) > 1;


-- 2. Order items duplicates
SELECT
    order_id,
    product_id,
    COUNT(*) AS duplicate_count
FROM dbo.order_items
GROUP BY order_id, product_id
HAVING COUNT(*) > 1;


-- 3. Fulfillment operations duplicates
SELECT
    order_id,
    warehouse_id,
    COUNT(*) AS duplicate_count
FROM dbo.fulfillment_operations
GROUP BY order_id, warehouse_id
HAVING COUNT(*) > 1;





-- 1. Inventory
WITH duplicates AS (
    SELECT *,
        COUNT(*) OVER (
            PARTITION BY product_id, warehouse_id, snapshot_date
        ) AS duplicate_count
    FROM dbo.inventory
)
SELECT TOP 20 *
FROM duplicates
WHERE duplicate_count > 1
ORDER BY product_id, warehouse_id, snapshot_date;


-- 2. Order items
WITH duplicates AS (
    SELECT *,
        COUNT(*) OVER (
            PARTITION BY order_id, product_id
        ) AS duplicate_count
    FROM dbo.order_items
)
SELECT TOP 20 *
FROM duplicates
WHERE duplicate_count > 1
ORDER BY order_id, product_id;


-- 3. Fulfillment operations
WITH duplicates AS (
    SELECT *,
        COUNT(*) OVER (
            PARTITION BY order_id, warehouse_id
        ) AS duplicate_count
    FROM dbo.fulfillment_operations
)
SELECT TOP 20 *
FROM duplicates
WHERE duplicate_count > 1
ORDER BY order_id, warehouse_id;






DECLARE @sql NVARCHAR(MAX);

SELECT @sql = STRING_AGG(
    CAST(
        'SELECT ' +
        QUOTENAME(t.name, '''') + ' AS table_name, ' +
        QUOTENAME(c.name, '''') + ' AS column_name, ' +
        'COUNT_BIG(*) AS total_rows, ' +
        'COUNT_BIG(*) - COUNT_BIG(' + QUOTENAME(c.name) +
        ') AS null_count ' +
        'FROM dbo.' + QUOTENAME(t.name)
    AS NVARCHAR(MAX)),
    ' UNION ALL '
)
FROM sys.tables t
JOIN sys.columns c
    ON t.object_id = c.object_id
WHERE t.schema_id = SCHEMA_ID('dbo')
AND t.name IN (
    'returns',
    'shipments',
    'marketing_campaigns'
);

SET @sql = 'SELECT * FROM (' + @sql +
') AS result WHERE null_count > 0
ORDER BY table_name, column_name;';

EXEC sp_executesql @sql;