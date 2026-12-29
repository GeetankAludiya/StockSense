use StockSence


-- Order items per order
SELECT
    COUNT(*) AS total_order_items,
    COUNT(DISTINCT order_id) AS unique_orders,
    COUNT(DISTINCT product_id) AS unique_products
FROM dbo.order_items;

-- Inventory distribution
SELECT
    COUNT(*) AS total_inventory_records,
    COUNT(DISTINCT product_id) AS unique_products,
    COUNT(DISTINCT warehouse_id) AS unique_warehouses,
    COUNT(DISTINCT snapshot_date) AS unique_dates
FROM dbo.inventory;

-- Fulfillment distribution
SELECT
    COUNT(*) AS total_fulfillment_records,
    COUNT(DISTINCT order_id) AS unique_orders,
    COUNT(DISTINCT warehouse_id) AS unique_warehouses
FROM dbo.fulfillment_operations;

-- Purchase order distribution
SELECT
    COUNT(*) AS total_purchase_orders,
    COUNT(DISTINCT product_id) AS unique_products,
    COUNT(DISTINCT supplier_id) AS unique_suppliers,
    COUNT(DISTINCT warehouse_id) AS unique_warehouses
FROM dbo.purchase_orders;