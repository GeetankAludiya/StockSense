USE StockSence;
GO

SET XACT_ABORT ON;

BEGIN TRY

    BEGIN TRANSACTION;

    -- ==========================================
    -- 1. PRIMARY KEY CONSTRAINTS
    -- ==========================================

    ALTER TABLE dbo.products
    ADD CONSTRAINT PK_products
    PRIMARY KEY (product_id);


    ALTER TABLE dbo.warehouses
    ADD CONSTRAINT PK_warehouses
    PRIMARY KEY (warehouse_id);


    ALTER TABLE dbo.suppliers
    ADD CONSTRAINT PK_suppliers
    PRIMARY KEY (supplier_id);


    ALTER TABLE dbo.orders
    ADD CONSTRAINT PK_orders
    PRIMARY KEY (order_id);


    ALTER TABLE dbo.order_items
    ADD CONSTRAINT PK_order_items
    PRIMARY KEY (order_item_id);


    ALTER TABLE dbo.inventory
    ADD CONSTRAINT PK_inventory
    PRIMARY KEY (inventory_id);


    ALTER TABLE dbo.purchase_orders
    ADD CONSTRAINT PK_purchase_orders
    PRIMARY KEY (purchase_order_id);


    ALTER TABLE dbo.fulfillment_operations
    ADD CONSTRAINT PK_fulfillment_operations
    PRIMARY KEY (fulfillment_id);


    -- ==========================================
    -- 2. FOREIGN KEY CONSTRAINTS
    -- ==========================================


    -- Products relationships

    ALTER TABLE dbo.inventory WITH CHECK
    ADD CONSTRAINT FK_inventory_products
    FOREIGN KEY (product_id)
    REFERENCES dbo.products(product_id);


    ALTER TABLE dbo.order_items WITH CHECK
    ADD CONSTRAINT FK_order_items_products
    FOREIGN KEY (product_id)
    REFERENCES dbo.products(product_id);


    ALTER TABLE dbo.purchase_orders WITH CHECK
    ADD CONSTRAINT FK_purchase_orders_products
    FOREIGN KEY (product_id)
    REFERENCES dbo.products(product_id);


    -- Orders relationships

    ALTER TABLE dbo.order_items WITH CHECK
    ADD CONSTRAINT FK_order_items_orders
    FOREIGN KEY (order_id)
    REFERENCES dbo.orders(order_id);


    ALTER TABLE dbo.fulfillment_operations WITH CHECK
    ADD CONSTRAINT FK_fulfillment_operations_orders
    FOREIGN KEY (order_id)
    REFERENCES dbo.orders(order_id);


    -- Warehouses relationships

    ALTER TABLE dbo.inventory WITH CHECK
    ADD CONSTRAINT FK_inventory_warehouses
    FOREIGN KEY (warehouse_id)
    REFERENCES dbo.warehouses(warehouse_id);


    ALTER TABLE dbo.purchase_orders WITH CHECK
    ADD CONSTRAINT FK_purchase_orders_warehouses
    FOREIGN KEY (warehouse_id)
    REFERENCES dbo.warehouses(warehouse_id);


    ALTER TABLE dbo.fulfillment_operations WITH CHECK
    ADD CONSTRAINT FK_fulfillment_operations_warehouses
    FOREIGN KEY (warehouse_id)
    REFERENCES dbo.warehouses(warehouse_id);


    -- Suppliers relationship

    ALTER TABLE dbo.purchase_orders WITH CHECK
    ADD CONSTRAINT FK_purchase_orders_suppliers
    FOREIGN KEY (supplier_id)
    REFERENCES dbo.suppliers(supplier_id);


    COMMIT TRANSACTION;

    PRINT 'All Primary and Foreign Keys created successfully.';

END TRY

BEGIN CATCH

    IF @@TRANCOUNT > 0
        ROLLBACK TRANSACTION;

    THROW;

END CATCH;





SELECT
    TABLE_NAME,
    CONSTRAINT_NAME,
    CONSTRAINT_TYPE
FROM INFORMATION_SCHEMA.TABLE_CONSTRAINTS
WHERE TABLE_SCHEMA = 'dbo'
ORDER BY TABLE_NAME,CONSTRAINT_TYPE;





SELECT
    CONSTRAINT_TYPE,
    COUNT(*) AS total_constraints
FROM INFORMATION_SCHEMA.TABLE_CONSTRAINTS
WHERE TABLE_SCHEMA = 'dbo'
GROUP BY CONSTRAINT_TYPE;


SELECT
    fk.name AS foreign_key_name,
    OBJECT_NAME(fk.referenced_object_id) AS parent_table,
    pc.name AS primary_key_column,
    OBJECT_NAME(fk.parent_object_id) AS child_table,
    cc.name AS foreign_key_column,
    fk.is_disabled,
    fk.is_not_trusted
FROM sys.foreign_keys AS fk
JOIN sys.foreign_key_columns AS fkc
    ON fk.object_id = fkc.constraint_object_id
JOIN sys.columns AS pc
    ON fkc.referenced_object_id = pc.object_id
    AND fkc.referenced_column_id = pc.column_id
JOIN sys.columns AS cc
    ON fkc.parent_object_id = cc.object_id
    AND fkc.parent_column_id = cc.column_id
ORDER BY parent_table, child_table;





--2. Primary Key constraints
ALTER TABLE dbo.returns
ADD CONSTRAINT PK_returns
PRIMARY KEY (return_id);


ALTER TABLE dbo.shipments
ADD CONSTRAINT PK_shipments
PRIMARY KEY (shipment_id);


ALTER TABLE dbo.marketing_campaigns
ADD CONSTRAINT PK_marketing_campaigns
PRIMARY KEY (campaign_id);




-- Returns → Orders
ALTER TABLE dbo.returns WITH CHECK
ADD CONSTRAINT FK_returns_orders
FOREIGN KEY (order_id)
REFERENCES dbo.orders(order_id);


-- Returns → Order Items
ALTER TABLE dbo.returns WITH CHECK
ADD CONSTRAINT FK_returns_order_items
FOREIGN KEY (order_item_id)
REFERENCES dbo.order_items(order_item_id);


-- Returns → Products
ALTER TABLE dbo.returns WITH CHECK
ADD CONSTRAINT FK_returns_products
FOREIGN KEY (product_id)
REFERENCES dbo.products(product_id);


-- Shipments → Orders
ALTER TABLE dbo.shipments WITH CHECK
ADD CONSTRAINT FK_shipments_orders
FOREIGN KEY (order_id)
REFERENCES dbo.orders(order_id);


-- Shipments → Warehouses
ALTER TABLE dbo.shipments WITH CHECK
ADD CONSTRAINT FK_shipments_warehouses
FOREIGN KEY (warehouse_id)
REFERENCES dbo.warehouses(warehouse_id);


-- Orders → Marketing Campaigns
ALTER TABLE dbo.orders WITH CHECK
ADD CONSTRAINT FK_orders_marketing_campaigns
FOREIGN KEY (campaign_id)
REFERENCES dbo.marketing_campaigns(campaign_id);
