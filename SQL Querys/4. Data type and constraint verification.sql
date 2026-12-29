use StockSence

--Query 1 — Check data types of all ID columns
SELECT
    TABLE_NAME,
    COLUMN_NAME,
    DATA_TYPE,
    CHARACTER_MAXIMUM_LENGTH,
    NUMERIC_PRECISION,
    NUMERIC_SCALE,
    IS_NULLABLE
FROM INFORMATION_SCHEMA.COLUMNS
WHERE TABLE_SCHEMA = 'dbo'
ORDER BY TABLE_NAME;


--Query 2 — Check existing constraints
SELECT
    TABLE_NAME,
    CONSTRAINT_NAME,
    CONSTRAINT_TYPE
FROM INFORMATION_SCHEMA.TABLE_CONSTRAINTS
WHERE TABLE_SCHEMA = 'dbo'
ORDER BY TABLE_NAME;



--Query 3 — Check row counts of all eight tables
SELECT 'products' AS table_name, COUNT(*) AS total_records
FROM dbo.products

UNION ALL

SELECT 'fulfillment_operations', COUNT(*)
FROM dbo.fulfillment_operations

UNION ALL

SELECT 'inventory', COUNT(*)
FROM dbo.inventory

UNION ALL

SELECT 'order_items', COUNT(*)
FROM dbo.order_items

UNION ALL

SELECT 'orders', COUNT(*)
FROM dbo.orders

UNION ALL

SELECT 'purchase_orders', COUNT(*)
FROM dbo.purchase_orders

UNION ALL

SELECT 'warehouses', COUNT(*)
FROM dbo.warehouses

UNION ALL

SELECT 'suppliers', COUNT(*)
FROM dbo.suppliers;




--Query 1 — Understand the product and seller IDs
SELECT TOP 20
    CAST(product_id AS DECIMAL(19,4)) AS product_id,
    CAST(seller_id AS DECIMAL(19,4)) AS seller_id,
    product_name
FROM dbo.products;

--Query 2 — Check the range of IDs
SELECT
    MIN(product_id) AS min_product_id,
    MAX(product_id) AS max_product_id,
    MIN(seller_id) AS min_seller_id,
    MAX(seller_id) AS max_seller_id
FROM dbo.products;


--Query 3 — Check for fractional IDs
SELECT *
FROM dbo.products
WHERE product_id <> ROUND(product_id, 0, 1)
   OR seller_id <> ROUND(seller_id, 0, 1);



--Query 4 — Validate all six MONEY columns
-- inventory
SELECT COUNT(*) AS fractional_ids
FROM dbo.inventory
WHERE product_id <> ROUND(product_id, 0, 1);


-- order_items
SELECT COUNT(*) AS fractional_ids
FROM dbo.order_items
WHERE product_id <> ROUND(product_id, 0, 1);

SELECT COUNT(*) AS fractional_ids
FROM dbo.order_items
WHERE seller_id <> ROUND(seller_id, 0, 1);


-- products
SELECT COUNT(*) AS fractional_ids
FROM dbo.products
WHERE product_id <> ROUND(product_id, 0, 1);

SELECT COUNT(*) AS fractional_ids
FROM dbo.products
WHERE seller_id <> ROUND(seller_id, 0, 1);


-- purchase_orders
SELECT COUNT(*) AS fractional_ids
FROM dbo.purchase_orders
WHERE product_id <> ROUND(product_id, 0, 1);