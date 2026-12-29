USE StockSence;
GO


-- =============================================
-- 1. DAILY DEMAND FORECASTING VIEW
-- =============================================

CREATE OR ALTER VIEW dbo.vw_daily_demand AS
SELECT
    o.order_date,
    COUNT(DISTINCT o.order_id) AS total_orders,
    SUM(CAST(oi.quantity AS BIGINT)) AS total_quantity,
    SUM(oi.gross_sales) AS gross_sales,
    SUM(oi.net_sales) AS net_sales,
    SUM(oi.discount_amount) AS total_discount
FROM dbo.orders o
JOIN dbo.order_items oi
    ON o.order_id = oi.order_id
WHERE o.order_status IN ('Delivered', 'Shipped', 'Returned')
GROUP BY o.order_date;
GO


-- =============================================
-- 2. PRODUCT-LEVEL DEMAND FORECASTING VIEW
-- =============================================

CREATE OR ALTER VIEW dbo.vw_product_demand AS
SELECT
    o.order_date,
    p.product_id,
    p.product_name,
    p.category_name,
    COUNT(DISTINCT o.order_id) AS total_orders,
    SUM(CAST(oi.quantity AS BIGINT)) AS total_quantity,
    SUM(oi.net_sales) AS net_sales,
    SUM(oi.discount_amount) AS total_discount
FROM dbo.orders o
JOIN dbo.order_items oi
    ON o.order_id = oi.order_id
JOIN dbo.products p
    ON oi.product_id = p.product_id
WHERE o.order_status IN ('Delivered', 'Shipped', 'Returned')
GROUP BY
    o.order_date,
    p.product_id,
    p.product_name,
    p.category_name;
GO


-- =============================================
-- 3. CATEGORY-LEVEL DEMAND FORECASTING VIEW
-- =============================================

CREATE OR ALTER VIEW dbo.vw_category_demand AS
SELECT
    o.order_date,
    p.category_name,
    COUNT(DISTINCT o.order_id) AS total_orders,
    SUM(CAST(oi.quantity AS BIGINT)) AS total_quantity,
    SUM(oi.net_sales) AS net_sales,
    SUM(oi.discount_amount) AS total_discount
FROM dbo.orders o
JOIN dbo.order_items oi
    ON o.order_id = oi.order_id
JOIN dbo.products p
    ON oi.product_id = p.product_id
WHERE o.order_status IN ('Delivered', 'Shipped', 'Returned')
GROUP BY
    o.order_date,
    p.category_name;
GO


-- =============================================
-- 4. FINAL VIEW VALIDATION
-- =============================================

SELECT
    'Source Data' AS dataset_name,
    SUM(CAST(oi.quantity AS BIGINT)) AS total_quantity,
    SUM(oi.net_sales) AS total_net_sales
FROM dbo.orders o
JOIN dbo.order_items oi
    ON o.order_id = oi.order_id
WHERE o.order_status IN ('Delivered', 'Shipped', 'Returned')

UNION ALL

SELECT
    'Daily Demand',
    SUM(total_quantity),
    SUM(net_sales)
FROM dbo.vw_daily_demand

UNION ALL

SELECT
    'Product Demand',
    SUM(total_quantity),
    SUM(net_sales)
FROM dbo.vw_product_demand

UNION ALL

SELECT
    'Category Demand',
    SUM(total_quantity),
    SUM(net_sales)
FROM dbo.vw_category_demand;
GO