use StockSence;

select top 5 * from fulfillment_operations
select top 5 * from inventory
select top 5 * from order_items
select top 5 * from orders
select top 5 * from products
select top 5 * from purchase_orders
select top 5 * from suppliers
select top 5 * from warehouses
select top 5 * from returns
select top 5 * from shipments
select top 5 * from marketing_campaigns



-- Check column names, data types and nullability
SELECT 
    TABLE_NAME,
    COLUMN_NAME,
    DATA_TYPE,
    CHARACTER_MAXIMUM_LENGTH,
    IS_NULLABLE
FROM INFORMATION_SCHEMA.COLUMNS
WHERE TABLE_SCHEMA = 'dbo'
ORDER BY TABLE_NAME, ORDINAL_POSITION;


--Check existing primary and foreign keys
SELECT
    TABLE_NAME,
    CONSTRAINT_NAME,
    CONSTRAINT_TYPE
FROM INFORMATION_SCHEMA.TABLE_CONSTRAINTS
WHERE TABLE_SCHEMA = 'dbo'
ORDER BY TABLE_NAME;


-- 1.Products

--Check duplicate primary keys:
SELECT product_id, COUNT(*) AS duplicate_count
FROM dbo.products
GROUP BY product_id
HAVING COUNT(*) > 1;

--Check NULL primary keys:
SELECT *
FROM dbo.products
WHERE product_id IS NULL;


--Check orphan foreign keys:
SELECT i.*
FROM dbo.inventory AS i
LEFT JOIN dbo.products AS p
    ON i.product_id = p.product_id
WHERE i.product_id IS NOT NULL
  AND p.product_id IS NULL;


-- 2.fulfilment_operations
SELECT fulfillment_id, COUNT(*) AS duplicate_count
FROM dbo.fulfillment_operations
GROUP BY fulfillment_id
HAVING COUNT(*) > 1;


SELECT *
FROM dbo.fulfillment_operations
WHERE fulfillment_id IS NULL;


-- 3. inventory

SELECT inventory_id, COUNT(*) AS duplicate_count
FROM dbo.inventory
GROUP BY inventory_id
HAVING COUNT(*) > 1;

SELECT *
FROM dbo.inventory
WHERE inventory_id IS NULL;


-- 4. order_items

SELECT order_item_id, COUNT(*) AS duplicate_count
FROM dbo.order_items
GROUP BY order_item_id
HAVING COUNT(*) > 1;

SELECT *
FROM dbo.order_items
WHERE order_item_id IS NULL;


-- 5. orders

SELECT order_id, COUNT(*) AS duplicate_count
FROM dbo.orders
GROUP BY order_id
HAVING COUNT(*) > 1;

SELECT *
FROM dbo.orders
WHERE order_id IS NULL;


-- 6. purchase_orders

SELECT purchase_order_id, COUNT(*) AS duplicate_count
FROM dbo.purchase_orders
GROUP BY purchase_order_id
HAVING COUNT(*) > 1;

SELECT *
FROM dbo.purchase_orders
WHERE purchase_order_id IS NULL;


-- 7. warehouses

SELECT warehouse_id, COUNT(*) AS duplicate_count
FROM dbo.warehouses
GROUP BY warehouse_id
HAVING COUNT(*) > 1;

SELECT *
FROM dbo.warehouses
WHERE warehouse_id IS NULL;


-- 8. suppliers

SELECT supplier_id, COUNT(*) AS duplicate_count
FROM dbo.suppliers
GROUP BY supplier_id
HAVING COUNT(*) > 1;

SELECT *
FROM dbo.suppliers
WHERE supplier_id IS NULL;