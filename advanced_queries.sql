-- ============================================================
-- Advanced Database Queries for Grocery Inventory System
-- This file demonstrates advanced SQL concepts including:
-- - Complex JOINs
-- - Subqueries
-- - Aggregate Functions with GROUP BY and HAVING
-- - Window Functions
-- - Common Table Expressions (CTEs)
-- - Stored Procedures
-- - Triggers
-- ============================================================

USE inventory_db;
GO

-- ============================================================
-- STORED PROCEDURE: Get Sales Report with Rankings
-- Uses: Window Functions, JOINs, Aggregates
-- ============================================================
CREATE OR ALTER PROCEDURE sp_GetSalesReportWithRankings
AS
BEGIN
    SELECT 
        p.ProductID,
        p.ProductName,
        c.CategoryName,
        p.UnitPrice as Price,
        ISNULL(SUM(st.Quantity), 0) as TotalQuantity,
        ISNULL(SUM(st.Quantity * p.UnitPrice), 0) as TotalRevenue,
        COUNT(st.TransactionID) as SalesCount,
        MAX(st.TransactionDate) as LastSaleDate,
        -- Window Function: Rank products by revenue within category
        RANK() OVER (PARTITION BY c.CategoryID ORDER BY ISNULL(SUM(st.Quantity * p.UnitPrice), 0) DESC) as CategoryRank,
        -- Window Function: Running total of revenue
        SUM(ISNULL(SUM(st.Quantity * p.UnitPrice), 0)) OVER (ORDER BY p.ProductID) as RunningTotal
    FROM Products p
    INNER JOIN Categories c ON p.CategoryID = c.CategoryID
    LEFT JOIN StockTransactions st ON p.ProductID = st.ProductID 
        AND st.TransactionType = 'Sale'
    GROUP BY p.ProductID, p.ProductName, c.CategoryName, c.CategoryID, p.UnitPrice
    HAVING ISNULL(SUM(st.Quantity), 0) > 0
    ORDER BY TotalRevenue DESC;
END;
GO

-- ============================================================
-- STORED PROCEDURE: Get Top Selling Products by Category
-- Uses: Subquery, JOINs, Aggregates
-- ============================================================
CREATE OR ALTER PROCEDURE sp_GetTopSellingByCategory
    @TopN INT = 5
AS
BEGIN
    -- CTE (Common Table Expression) for category sales
    WITH CategorySales AS (
        SELECT 
            p.CategoryID,
            c.CategoryName,
            p.ProductID,
            p.ProductName,
            ISNULL(SUM(st.Quantity), 0) as TotalSold,
            ISNULL(SUM(st.Quantity * p.UnitPrice), 0) as Revenue,
            ROW_NUMBER() OVER (PARTITION BY p.CategoryID ORDER BY ISNULL(SUM(st.Quantity), 0) DESC) as RowNum
        FROM Products p
        INNER JOIN Categories c ON p.CategoryID = c.CategoryID
        LEFT JOIN StockTransactions st ON p.ProductID = st.ProductID 
            AND st.TransactionType = 'Sale'
        GROUP BY p.CategoryID, c.CategoryName, p.ProductID, p.ProductName
    )
    SELECT 
        CategoryName,
        ProductName,
        TotalSold,
        Revenue,
        RowNum as Rank
    FROM CategorySales
    WHERE RowNum <= @TopN
    ORDER BY CategoryName, RowNum;
END;
GO

-- ============================================================
-- STORED PROCEDURE: Get Product Performance Analysis
-- Uses: Multiple JOINs, Subqueries, Aggregates
-- ============================================================
CREATE OR ALTER PROCEDURE sp_ProductPerformanceAnalysis
AS
BEGIN
    SELECT 
        p.ProductID,
        p.ProductName,
        c.CategoryName,
        s.SupplierName,
        p.StockQuantity,
        p.ReorderLevel,
        -- Subquery: Total Sales
        (SELECT ISNULL(SUM(Quantity), 0) 
         FROM StockTransactions 
         WHERE ProductID = p.ProductID AND TransactionType = 'Sale') as TotalSales,
        -- Subquery: Revenue
        (SELECT ISNULL(SUM(Quantity * p.UnitPrice), 0) 
         FROM StockTransactions 
         WHERE ProductID = p.ProductID AND TransactionType = 'Sale') as TotalRevenue,
        -- Subquery: Stock In
        (SELECT ISNULL(SUM(Quantity), 0) 
         FROM StockTransactions 
         WHERE ProductID = p.ProductID AND TransactionType = 'Stock In') as TotalStockIn,
        -- Subquery: Stock Out
        (SELECT ISNULL(SUM(Quantity), 0) 
         FROM StockTransactions 
         WHERE ProductID = p.ProductID AND TransactionType = 'Stock Out') as TotalStockOut,
        -- Stock Status
        CASE 
            WHEN p.StockQuantity <= p.ReorderLevel THEN 'Low Stock'
            WHEN p.StockQuantity > p.ReorderLevel * 2 THEN 'Overstocked'
            ELSE 'Normal'
        END as StockStatus,
        -- Days until expiry
        CASE 
            WHEN p.ExpiryDate IS NOT NULL THEN DATEDIFF(DAY, GETDATE(), p.ExpiryDate)
            ELSE NULL
        END as DaysUntilExpiry
    FROM Products p
    INNER JOIN Categories c ON p.CategoryID = c.CategoryID
    INNER JOIN Suppliers s ON p.SupplierID = s.SupplierID
    ORDER BY TotalRevenue DESC;
END;
GO

-- ============================================================
-- STORED PROCEDURE: Get User Activity Report
-- Uses: JOINs, Aggregates, GROUP BY with HAVING
-- ============================================================
CREATE OR ALTER PROCEDURE sp_UserActivityReport
    @StartDate DATETIME = NULL,
    @EndDate DATETIME = NULL
AS
BEGIN
    SET @StartDate = ISNULL(@StartDate, DATEADD(MONTH, -1, GETDATE()));
    SET @EndDate = ISNULL(@EndDate, GETDATE());
    
    SELECT 
        u.UserID,
        u.Username,
        u.Role,
        COUNT(st.TransactionID) as TotalTransactions,
        SUM(CASE WHEN st.TransactionType = 'Sale' THEN st.Quantity ELSE 0 END) as TotalSales,
        SUM(CASE WHEN st.TransactionType = 'Stock In' THEN st.Quantity ELSE 0 END) as TotalStockIn,
        SUM(CASE WHEN st.TransactionType = 'Stock Out' THEN st.Quantity ELSE 0 END) as TotalStockOut,
        -- Subquery for revenue
        (SELECT ISNULL(SUM(st2.Quantity * p.UnitPrice), 0)
         FROM StockTransactions st2
         INNER JOIN Products p ON st2.ProductID = p.ProductID
         WHERE st2.UserID = u.UserID 
           AND st2.TransactionType = 'Sale'
           AND st2.TransactionDate BETWEEN @StartDate AND @EndDate) as TotalRevenue,
        MIN(st.TransactionDate) as FirstTransaction,
        MAX(st.TransactionDate) as LastTransaction
    FROM Users u
    LEFT JOIN StockTransactions st ON u.UserID = st.UserID
        AND st.TransactionDate BETWEEN @StartDate AND @EndDate
    GROUP BY u.UserID, u.Username, u.Role
    HAVING COUNT(st.TransactionID) > 0
    ORDER BY TotalRevenue DESC;
END;
GO

-- ============================================================
-- TRIGGER: Auto-update product UpdatedAt timestamp
-- ============================================================
CREATE OR ALTER TRIGGER trg_Products_UpdateTimestamp
ON Products
AFTER UPDATE
AS
BEGIN
    UPDATE Products
    SET UpdatedAt = GETDATE()
    FROM Products p
    INNER JOIN inserted i ON p.ProductID = i.ProductID;
END;
GO

-- ============================================================
-- TRIGGER: Prevent deletion of products with stock
-- ============================================================
CREATE OR ALTER TRIGGER trg_Products_PreventDeleteWithStock
ON Products
INSTEAD OF DELETE
AS
BEGIN
    IF EXISTS (SELECT 1 FROM deleted WHERE StockQuantity > 0)
    BEGIN
        RAISERROR('Cannot delete products with remaining stock. Please reduce stock to zero first.', 16, 1);
        ROLLBACK TRANSACTION;
    END
    ELSE
    BEGIN
        DELETE FROM Products
        WHERE ProductID IN (SELECT ProductID FROM deleted);
    END
END;
GO

-- ============================================================
-- TRIGGER: Log stock changes automatically
-- ============================================================
CREATE OR ALTER TRIGGER trg_Products_LogStockChanges
ON Products
AFTER UPDATE
AS
BEGIN
    -- Only log if StockQuantity changed
    IF UPDATE(StockQuantity)
    BEGIN
        INSERT INTO StockTransactions (ProductID, UserID, TransactionType, Quantity, PreviousStock, NewStock, Reason, TransactionDate)
        SELECT 
            i.ProductID,
            NULL, -- System-generated
            CASE 
                WHEN i.StockQuantity > d.StockQuantity THEN 'Stock In'
                ELSE 'Stock Out'
            END,
            ABS(i.StockQuantity - d.StockQuantity),
            d.StockQuantity,
            i.StockQuantity,
            'Auto-logged stock change',
            GETDATE()
        FROM inserted i
        INNER JOIN deleted d ON i.ProductID = d.ProductID
        WHERE i.StockQuantity <> d.StockQuantity
          AND NOT EXISTS (
              -- Prevent duplicate logging if already logged by application
              SELECT 1 FROM StockTransactions st
              WHERE st.ProductID = i.ProductID
                AND st.NewStock = i.StockQuantity
                AND st.TransactionDate > DATEADD(SECOND, -1, GETDATE())
          );
    END
END;
GO

-- ============================================================
-- VIEW: Product Inventory Summary with Advanced Calculations
-- Uses: Multiple JOINs, Subqueries, Aggregates
-- ============================================================
CREATE OR ALTER VIEW vw_ProductInventorySummary AS
SELECT 
    p.ProductID,
    p.ProductName,
    p.SKU,
    c.CategoryName,
    s.SupplierName,
    p.UnitPrice,
    p.StockQuantity,
    p.ReorderLevel,
    p.ExpiryDate,
    -- Total value of current stock
    p.StockQuantity * p.UnitPrice as StockValue,
    -- Days until expiry
    CASE 
        WHEN p.ExpiryDate IS NOT NULL THEN DATEDIFF(DAY, GETDATE(), p.ExpiryDate)
        ELSE NULL
    END as DaysUntilExpiry,
    -- Stock status
    CASE 
        WHEN p.StockQuantity = 0 THEN 'Out of Stock'
        WHEN p.StockQuantity <= p.ReorderLevel THEN 'Low Stock'
        WHEN p.StockQuantity > p.ReorderLevel * 3 THEN 'Overstocked'
        ELSE 'Normal'
    END as StockStatus,
    -- Sales statistics (last 30 days)
    (SELECT COUNT(*) 
     FROM StockTransactions 
     WHERE ProductID = p.ProductID 
       AND TransactionType = 'Sale'
       AND TransactionDate >= DATEADD(DAY, -30, GETDATE())) as SalesLast30Days,
    -- Average daily sales
    (SELECT ISNULL(SUM(Quantity), 0) / 30.0
     FROM StockTransactions 
     WHERE ProductID = p.ProductID 
       AND TransactionType = 'Sale'
       AND TransactionDate >= DATEADD(DAY, -30, GETDATE())) as AvgDailySales
FROM Products p
INNER JOIN Categories c ON p.CategoryID = c.CategoryID
INNER JOIN Suppliers s ON p.SupplierID = s.SupplierID;
GO

-- ============================================================
-- FUNCTION: Calculate Reorder Quantity
-- ============================================================
CREATE OR ALTER FUNCTION fn_CalculateReorderQuantity
(
    @ProductID INT,
    @DaysToRestock INT = 7
)
RETURNS INT
AS
BEGIN
    DECLARE @ReorderQty INT;
    DECLARE @AvgDailySales DECIMAL(10,2);
    DECLARE @CurrentStock INT;
    DECLARE @ReorderLevel INT;
    
    -- Get current stock and reorder level
    SELECT @CurrentStock = StockQuantity, @ReorderLevel = ReorderLevel
    FROM Products
    WHERE ProductID = @ProductID;
    
    -- Calculate average daily sales (last 30 days)
    SELECT @AvgDailySales = ISNULL(SUM(Quantity), 0) / 30.0
    FROM StockTransactions
    WHERE ProductID = @ProductID 
      AND TransactionType = 'Sale'
      AND TransactionDate >= DATEADD(DAY, -30, GETDATE());
    
    -- Calculate reorder quantity
    -- (Days to restock * Avg daily sales) + Safety stock (reorder level) - Current stock
    SET @ReorderQty = CEILING(@DaysToRestock * @AvgDailySales) + @ReorderLevel - @CurrentStock;
    
    -- Return 0 if negative
    RETURN CASE WHEN @ReorderQty > 0 THEN @ReorderQty ELSE 0 END;
END;
GO

-- ============================================================
-- Test the advanced queries and procedures
-- ============================================================

PRINT '============================================================';
PRINT 'Advanced Queries - Test Results';
PRINT '============================================================';
PRINT '';

-- Test Stored Procedures
PRINT 'Testing sp_GetSalesReportWithRankings...';
EXEC sp_GetSalesReportWithRankings;
PRINT '';

PRINT 'Testing sp_GetTopSellingByCategory...';
EXEC sp_GetTopSellingByCategory @TopN = 3;
PRINT '';

PRINT 'Testing sp_ProductPerformanceAnalysis...';
EXEC sp_ProductPerformanceAnalysis;
PRINT '';

PRINT 'Testing sp_UserActivityReport...';
EXEC sp_UserActivityReport;
PRINT '';

-- Test Views
PRINT 'Testing vw_ProductInventorySummary...';
SELECT TOP 10 * FROM vw_ProductInventorySummary ORDER BY StockValue DESC;
PRINT '';

-- Test Function
PRINT 'Testing fn_CalculateReorderQuantity...';
SELECT 
    ProductID,
    ProductName,
    StockQuantity,
    ReorderLevel,
    dbo.fn_CalculateReorderQuantity(ProductID, 7) as SuggestedReorderQty
FROM Products
WHERE StockQuantity <= ReorderLevel;
PRINT '';

PRINT '============================================================';
PRINT 'All advanced queries executed successfully!';
PRINT '============================================================';
GO
