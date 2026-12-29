use StockSence

--Products relationships
-- 1. products → inventory

SELECT
    COUNT(*) AS total_records,
    COUNT(DISTINCT product_id) AS unique_ids
FROM dbo.inventory;


-- 2. products → order_items

SELECT
    COUNT(*) AS total_records,
    COUNT(DISTINCT product_id) AS unique_ids
FROM dbo.order_items;


-- 3. products → purchase_orders

SELECT
    COUNT(*) AS total_records,
    COUNT(DISTINCT product_id) AS unique_ids
FROM dbo.purchase_orders;




--Orders relationships
-- 4. orders → order_items

SELECT
    COUNT(*) AS total_records,
    COUNT(DISTINCT order_id) AS unique_ids
FROM dbo.order_items;


-- 5. orders → fulfillment_operations

SELECT
    COUNT(*) AS total_records,
    COUNT(DISTINCT order_id) AS unique_ids
FROM dbo.fulfillment_operations;


--Warehouses relationships
-- 6. warehouses → inventory

SELECT
    COUNT(*) AS total_records,
    COUNT(DISTINCT warehouse_id) AS unique_ids
FROM dbo.inventory;


-- 7. warehouses → purchase_orders

SELECT
    COUNT(*) AS total_records,
    COUNT(DISTINCT warehouse_id) AS unique_ids
FROM dbo.purchase_orders;


-- 8. warehouses → fulfillment_operations

SELECT
    COUNT(*) AS total_records,
    COUNT(DISTINCT warehouse_id) AS unique_ids
FROM dbo.fulfillment_operations;




--Suppliers relationships
-- 9. suppliers → purchase_orders

SELECT
    COUNT(*) AS total_records,
    COUNT(DISTINCT supplier_id) AS unique_ids
FROM dbo.purchase_orders;