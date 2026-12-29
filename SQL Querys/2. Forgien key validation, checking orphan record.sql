use StockSence

--Products relationships

-- 1. products → inventory

SELECT i.*
FROM dbo.inventory AS i
LEFT JOIN dbo.products AS p
ON i.product_id = p.product_id
WHERE p.product_id IS NULL;


-- 2. products → order_items

SELECT oi.*
FROM dbo.order_items AS oi
LEFT JOIN dbo.products AS p
ON oi.product_id = p.product_id
WHERE p.product_id IS NULL;


-- 3. products → purchase_orders

SELECT po.*
FROM dbo.purchase_orders AS po
LEFT JOIN dbo.products AS p
ON po.product_id = p.product_id
WHERE p.product_id IS NULL;


--Orders relationships
-- 4. orders → order_items

SELECT oi.*
FROM dbo.order_items AS oi
LEFT JOIN dbo.orders AS o
ON oi.order_id = o.order_id
WHERE o.order_id IS NULL;


-- 5. orders → fulfillment_operations

SELECT fo.*
FROM dbo.fulfillment_operations AS fo
LEFT JOIN dbo.orders AS o
ON fo.order_id = o.order_id
WHERE o.order_id IS NULL;





-- Warehouses relationships
-- 6. warehouses → inventory

SELECT i.*
FROM dbo.inventory AS i
LEFT JOIN dbo.warehouses AS w
ON i.warehouse_id = w.warehouse_id
WHERE w.warehouse_id IS NULL;


-- 7. warehouses → purchase_orders

SELECT po.*
FROM dbo.purchase_orders AS po
LEFT JOIN dbo.warehouses AS w
ON po.warehouse_id = w.warehouse_id
WHERE w.warehouse_id IS NULL;


-- 8. warehouses → fulfillment_operations

SELECT fo.*
FROM dbo.fulfillment_operations AS fo
LEFT JOIN dbo.warehouses AS w
ON fo.warehouse_id = w.warehouse_id
WHERE w.warehouse_id IS NULL;


-- Suppliers relationships
-- 9. suppliers → purchase_orders

SELECT po.*
FROM dbo.purchase_orders AS po
LEFT JOIN dbo.suppliers AS s
ON po.supplier_id = s.supplier_id
WHERE s.supplier_id IS NULL;