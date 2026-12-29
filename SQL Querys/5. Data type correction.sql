use StockSence

-- 1. fulfillment_operations

ALTER TABLE dbo.fulfillment_operations
ALTER COLUMN pick_time_minutes DECIMAL(10,2) NOT NULL;

ALTER TABLE dbo.fulfillment_operations
ALTER COLUMN pack_time_minutes DECIMAL(10,2) NOT NULL;

ALTER TABLE dbo.fulfillment_operations
ALTER COLUMN processing_hours DECIMAL(10,2) NOT NULL;

ALTER TABLE dbo.fulfillment_operations
ALTER COLUMN warehouse_load_pct DECIMAL(5,2) NOT NULL;

ALTER TABLE dbo.fulfillment_operations
ALTER COLUMN fulfillment_cost DECIMAL(18,2) NOT NULL;




-- 2. inventory

-- Convert product_id from MONEY to NVARCHAR
-- Remove unnecessary decimal places first

ALTER TABLE dbo.inventory
ALTER COLUMN product_id BIGINT NOT NULL;

ALTER TABLE dbo.inventory
ALTER COLUMN product_id NVARCHAR(50) NOT NULL;


-- Stock and quantity columns

ALTER TABLE dbo.inventory
ALTER COLUMN available_stock INT NOT NULL;

ALTER TABLE dbo.inventory
ALTER COLUMN reserved_stock INT NOT NULL;

ALTER TABLE dbo.inventory
ALTER COLUMN safety_stock INT NOT NULL;

ALTER TABLE dbo.inventory
ALTER COLUMN reorder_point INT NOT NULL;

ALTER TABLE dbo.inventory
ALTER COLUMN forecast_7d INT NOT NULL;


-- Decimal columns

ALTER TABLE dbo.inventory
ALTER COLUMN days_of_supply DECIMAL(10,2) NOT NULL;

ALTER TABLE dbo.inventory
ALTER COLUMN inventory_value DECIMAL(18,2) NOT NULL;




-- 3. order_items

-- ID columns

ALTER TABLE dbo.order_items
ALTER COLUMN product_id BIGINT NOT NULL;

ALTER TABLE dbo.order_items
ALTER COLUMN product_id NVARCHAR(50) NOT NULL;

ALTER TABLE dbo.order_items
ALTER COLUMN seller_id BIGINT NOT NULL;

ALTER TABLE dbo.order_items
ALTER COLUMN seller_id NVARCHAR(50) NOT NULL;


-- Quantity column

ALTER TABLE dbo.order_items
ALTER COLUMN quantity INT NOT NULL;


-- Financial columns

ALTER TABLE dbo.order_items
ALTER COLUMN list_price DECIMAL(18,2) NOT NULL;

ALTER TABLE dbo.order_items
ALTER COLUMN unit_price DECIMAL(18,2) NOT NULL;

ALTER TABLE dbo.order_items
ALTER COLUMN discount_amount DECIMAL(18,2) NOT NULL;

ALTER TABLE dbo.order_items
ALTER COLUMN gross_sales DECIMAL(18,2) NOT NULL;

ALTER TABLE dbo.order_items
ALTER COLUMN net_sales DECIMAL(18,2) NOT NULL;

ALTER TABLE dbo.order_items
ALTER COLUMN product_cost DECIMAL(18,2) NOT NULL;

ALTER TABLE dbo.order_items
ALTER COLUMN seller_commission DECIMAL(18,2) NOT NULL;

ALTER TABLE dbo.order_items
ALTER COLUMN shipping_cost DECIMAL(18,2) NOT NULL;

ALTER TABLE dbo.order_items
ALTER COLUMN payment_fee DECIMAL(18,2) NOT NULL;

ALTER TABLE dbo.order_items
ALTER COLUMN fulfillment_fee DECIMAL(18,2) NOT NULL;

ALTER TABLE dbo.order_items
ALTER COLUMN contribution_margin DECIMAL(18,2) NOT NULL;




-- 4. orders

-- Quantity column

ALTER TABLE dbo.orders
ALTER COLUMN total_items INT NOT NULL;


-- Financial columns

ALTER TABLE dbo.orders
ALTER COLUMN gross_order_value DECIMAL(18,2) NOT NULL;

ALTER TABLE dbo.orders
ALTER COLUMN discount_amount DECIMAL(18,2) NOT NULL;

ALTER TABLE dbo.orders
ALTER COLUMN net_order_value DECIMAL(18,2) NOT NULL;

ALTER TABLE dbo.orders
ALTER COLUMN cogs DECIMAL(18,2) NOT NULL;

ALTER TABLE dbo.orders
ALTER COLUMN shipping_cost DECIMAL(18,2) NOT NULL;

ALTER TABLE dbo.orders
ALTER COLUMN contribution_margin DECIMAL(18,2) NOT NULL;




-- 5. products

-- ID columns

ALTER TABLE dbo.products
ALTER COLUMN product_id BIGINT NOT NULL;

ALTER TABLE dbo.products
ALTER COLUMN product_id NVARCHAR(50) NOT NULL;

ALTER TABLE dbo.products
ALTER COLUMN seller_id BIGINT NOT NULL;

ALTER TABLE dbo.products
ALTER COLUMN seller_id NVARCHAR(50) NOT NULL;


-- Financial columns

ALTER TABLE dbo.products
ALTER COLUMN list_price DECIMAL(18,2) NOT NULL;

ALTER TABLE dbo.products
ALTER COLUMN standard_cost DECIMAL(18,2) NOT NULL;

ALTER TABLE dbo.products
ALTER COLUMN current_price DECIMAL(18,2) NOT NULL;


-- Rating column

ALTER TABLE dbo.products
ALTER COLUMN rating DECIMAL(2,1) NOT NULL;


-- Review count

ALTER TABLE dbo.products
ALTER COLUMN review_count INT NOT NULL;




-- 6. purchase_orders

-- ID column

ALTER TABLE dbo.purchase_orders
ALTER COLUMN product_id BIGINT NOT NULL;

ALTER TABLE dbo.purchase_orders
ALTER COLUMN product_id NVARCHAR(50) NOT NULL;


-- Quantity column

ALTER TABLE dbo.purchase_orders
ALTER COLUMN ordered_quantity INT NOT NULL;


-- Financial column

ALTER TABLE dbo.purchase_orders
ALTER COLUMN unit_purchase_cost DECIMAL(18,2) NOT NULL;


-- Lead time column

ALTER TABLE dbo.purchase_orders
ALTER COLUMN lead_time_days INT NOT NULL;





-- 7. warehouses

ALTER TABLE dbo.warehouses
ALTER COLUMN utilization_pct DECIMAL(5,2) NOT NULL;



-- 8. suppliers

-- Lead time column

ALTER TABLE dbo.suppliers
ALTER COLUMN average_lead_time_days INT NOT NULL;


-- Rating column

ALTER TABLE dbo.suppliers
ALTER COLUMN rating DECIMAL(2,1) NOT NULL;


-- Percentage columns

ALTER TABLE dbo.suppliers
ALTER COLUMN defect_rate_pct DECIMAL(5,2) NOT NULL;

ALTER TABLE dbo.suppliers
ALTER COLUMN on_time_supply_rate_pct DECIMAL(5,2) NOT NULL;









--A. Returns
ALTER TABLE dbo.returns ALTER COLUMN return_id INT NOT NULL;
ALTER TABLE dbo.returns ALTER COLUMN order_id VARCHAR(20) NOT NULL;
ALTER TABLE dbo.returns ALTER COLUMN order_item_id VARCHAR(20) NOT NULL;
ALTER TABLE dbo.returns ALTER COLUMN customer_id VARCHAR(20);
ALTER TABLE dbo.returns ALTER COLUMN product_id INT NOT NULL;
ALTER TABLE dbo.returns ALTER COLUMN product_name VARCHAR(255);
ALTER TABLE dbo.returns ALTER COLUMN category_name VARCHAR(100);
ALTER TABLE dbo.returns ALTER COLUMN seller_id INT;
ALTER TABLE dbo.returns ALTER COLUMN return_reason VARCHAR(100);
ALTER TABLE dbo.returns ALTER COLUMN return_status VARCHAR(50);
ALTER TABLE dbo.returns ALTER COLUMN refund_amount DECIMAL(18,2);
ALTER TABLE dbo.returns ALTER COLUMN reverse_logistics_cost DECIMAL(18,2);
ALTER TABLE dbo.returns ALTER COLUMN resellable_flag BIT;
ALTER TABLE dbo.returns ALTER COLUMN fraud_suspected_flag BIT;




--B. Shipments
ALTER TABLE dbo.shipments ALTER COLUMN shipment_id VARCHAR(20) NOT NULL;
ALTER TABLE dbo.shipments ALTER COLUMN order_id VARCHAR(20) NOT NULL;
ALTER TABLE dbo.shipments ALTER COLUMN customer_id VARCHAR(20);
ALTER TABLE dbo.shipments ALTER COLUMN warehouse_id VARCHAR(20) NOT NULL;
ALTER TABLE dbo.shipments ALTER COLUMN carrier_id VARCHAR(20);
ALTER TABLE dbo.shipments ALTER COLUMN dispatch_date DATE;
ALTER TABLE dbo.shipments ALTER COLUMN promised_delivery_date DATE;
ALTER TABLE dbo.shipments ALTER COLUMN actual_delivery_date DATE;
ALTER TABLE dbo.shipments ALTER COLUMN distance_km DECIMAL(12,2);
ALTER TABLE dbo.shipments ALTER COLUMN shipping_cost DECIMAL(18,2);
ALTER TABLE dbo.shipments ALTER COLUMN delivery_attempts INT;
ALTER TABLE dbo.shipments ALTER COLUMN late_delivery_flag BIT;
ALTER TABLE dbo.shipments ALTER COLUMN delay_days INT;
ALTER TABLE dbo.shipments ALTER COLUMN delivery_status VARCHAR(50);



--C. Marketing campaigns
ALTER TABLE dbo.marketing_campaigns ALTER COLUMN campaign_id VARCHAR(20) NOT NULL;
ALTER TABLE dbo.marketing_campaigns ALTER COLUMN campaign_name VARCHAR(255);
ALTER TABLE dbo.marketing_campaigns ALTER COLUMN channel VARCHAR(50);
ALTER TABLE dbo.marketing_campaigns ALTER COLUMN start_date DATE;
ALTER TABLE dbo.marketing_campaigns ALTER COLUMN end_date DATE;
ALTER TABLE dbo.marketing_campaigns ALTER COLUMN budget DECIMAL(18,2);
ALTER TABLE dbo.marketing_campaigns ALTER COLUMN target_segment VARCHAR(100);





-- Returns
ALTER TABLE dbo.returns
ALTER COLUMN order_id NVARCHAR(50) NOT NULL;

ALTER TABLE dbo.returns
ALTER COLUMN order_item_id NVARCHAR(50) NOT NULL;

ALTER TABLE dbo.returns
ALTER COLUMN product_id NVARCHAR(50) NOT NULL;


-- Shipments
ALTER TABLE dbo.shipments
ALTER COLUMN order_id NVARCHAR(50) NOT NULL;

ALTER TABLE dbo.shipments
ALTER COLUMN warehouse_id NVARCHAR(50) NOT NULL;


-- Marketing campaigns
-- Drop PK before changing the data type
ALTER TABLE dbo.marketing_campaigns
DROP CONSTRAINT PK_marketing_campaigns;

ALTER TABLE dbo.marketing_campaigns
ALTER COLUMN campaign_id NVARCHAR(50) NOT NULL;

-- Recreate PK
ALTER TABLE dbo.marketing_campaigns
ADD CONSTRAINT PK_marketing_campaigns
PRIMARY KEY (campaign_id);