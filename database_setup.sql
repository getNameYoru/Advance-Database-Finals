-- ============================================================
-- Philippine Grocery Inventory System - Database Setup
-- SQL Server 2025 Express Edition
-- ============================================================

USE master;
GO

-- Drop database if exists
IF EXISTS (SELECT name FROM sys.databases WHERE name = 'inventory_db')
BEGIN
    ALTER DATABASE inventory_db SET SINGLE_USER WITH ROLLBACK IMMEDIATE;
    DROP DATABASE inventory_db;
END
GO

-- Create database
CREATE DATABASE inventory_db;
GO

USE inventory_db;
GO

-- ============================================================
-- TABLE: Users
-- ============================================================
CREATE TABLE Users (
    UserID INT IDENTITY(1,1) PRIMARY KEY,
    Username NVARCHAR(50) NOT NULL UNIQUE,
    Email NVARCHAR(100) NOT NULL UNIQUE,
    PasswordHash NVARCHAR(255) NOT NULL,
    Role NVARCHAR(20) NOT NULL CHECK (Role IN ('admin', 'staff')),
    IsActive BIT DEFAULT 1,
    CreatedAt DATETIME DEFAULT GETDATE()
);
GO

-- ============================================================
-- TABLE: Categories
-- ============================================================
CREATE TABLE Categories (
    CategoryID INT IDENTITY(1,1) PRIMARY KEY,
    CategoryName NVARCHAR(50) NOT NULL UNIQUE,
    Description NVARCHAR(255),
    CreatedAt DATETIME DEFAULT GETDATE()
);
GO

-- ============================================================
-- TABLE: Suppliers
-- ============================================================
CREATE TABLE Suppliers (
    SupplierID INT IDENTITY(1,1) PRIMARY KEY,
    SupplierName NVARCHAR(100) NOT NULL,
    ContactPerson NVARCHAR(100),
    PhoneNumber NVARCHAR(20),
    Email NVARCHAR(100),
    Address NVARCHAR(255),
    CreatedAt DATETIME DEFAULT GETDATE()
);
GO

-- ============================================================
-- TABLE: Products
-- ============================================================
CREATE TABLE Products (
    ProductID INT IDENTITY(1,1) PRIMARY KEY,
    ProductName NVARCHAR(100) NOT NULL,
    SKU NVARCHAR(50) NOT NULL UNIQUE,
    CategoryID INT FOREIGN KEY REFERENCES Categories(CategoryID),
    SupplierID INT FOREIGN KEY REFERENCES Suppliers(SupplierID),
    UnitPrice DECIMAL(10,2) NOT NULL,
    StockQuantity INT NOT NULL DEFAULT 0,
    ReorderLevel INT DEFAULT 10,
    ExpiryDate DATE,
    CreatedAt DATETIME DEFAULT GETDATE(),
    UpdatedAt DATETIME DEFAULT GETDATE()
);
GO

-- ============================================================
-- TABLE: StockTransactions
-- ============================================================
CREATE TABLE StockTransactions (
    TransactionID INT IDENTITY(1,1) PRIMARY KEY,
    ProductID INT FOREIGN KEY REFERENCES Products(ProductID),
    UserID INT FOREIGN KEY REFERENCES Users(UserID),
    TransactionType NVARCHAR(20) NOT NULL CHECK (TransactionType IN ('Stock In', 'Stock Out', 'Sale')),
    Quantity INT NOT NULL,
    PreviousStock INT NOT NULL,
    NewStock INT NOT NULL,
    Reason NVARCHAR(100),
    Notes NVARCHAR(500),
    TransactionDate DATETIME DEFAULT GETDATE()
);
GO

-- ============================================================
-- VIEW: Expiring Products (within 30 days)
-- ============================================================
CREATE VIEW vw_ExpiringSoon AS
SELECT 
    p.ProductID,
    p.ProductName,
    p.SKU,
    p.ExpiryDate,
    p.StockQuantity,
    c.CategoryName,
    DATEDIFF(DAY, GETDATE(), p.ExpiryDate) AS DaysUntilExpiry
FROM Products p
LEFT JOIN Categories c ON p.CategoryID = c.CategoryID
WHERE p.ExpiryDate IS NOT NULL 
    AND p.ExpiryDate > GETDATE()
    AND DATEDIFF(DAY, GETDATE(), p.ExpiryDate) <= 30
    AND p.StockQuantity > 0;
GO

-- ============================================================
-- INSERT SAMPLE DATA
-- ============================================================

-- Categories
INSERT INTO Categories (CategoryName, Description) VALUES
('Beverages', 'Soft drinks, juices, water'),
('Dairy Products', 'Milk, cheese, yogurt'),
('Canned Goods', 'Canned vegetables, fruits, meats'),
('Snacks', 'Chips, biscuits, candies'),
('Personal Care', 'Soap, shampoo, toothpaste'),
('Household', 'Cleaning supplies, detergents'),
('Fresh Produce', 'Fruits and vegetables'),
('Frozen Foods', 'Ice cream, frozen meals'),
('Bakery', 'Bread, pastries'),
('Condiments', 'Sauces, seasonings');
GO

-- Suppliers
INSERT INTO Suppliers (SupplierName, ContactPerson, PhoneNumber, Email, Address) VALUES
('Manila Foods Corp', 'Juan Dela Cruz', '02-8123-4567', 'juan@manilafoods.ph', 'Quezon City, Metro Manila'),
('Cebu Beverages Inc', 'Maria Santos', '032-234-5678', 'maria@cebubev.ph', 'Cebu City, Cebu'),
('Davao Fresh Produce', 'Pedro Reyes', '082-345-6789', 'pedro@davaofresh.ph', 'Davao City, Davao'),
('Iloilo Dairy Products', 'Ana Garcia', '033-456-7890', 'ana@iloilodairy.ph', 'Iloilo City, Iloilo'),
('Baguio Snacks Co', 'Jose Mercado', '074-567-8901', 'jose@baguiosnacks.ph', 'Baguio City, Benguet');
GO

-- Products
INSERT INTO Products (ProductName, SKU, CategoryID, SupplierID, UnitPrice, StockQuantity, ReorderLevel, ExpiryDate) VALUES
-- Beverages
('Coca-Cola 1.5L', 'BEV-COKE-001', 1, 2, 65.00, 150, 50, '2026-12-31'),
('Royal Orange 1.5L', 'BEV-ROYAL-001', 1, 2, 55.00, 120, 40, '2026-12-31'),
('C2 Green Tea 1L', 'BEV-C2-001', 1, 2, 45.00, 200, 60, '2026-11-30'),
('Distilled Water 1L', 'BEV-WATER-001', 1, 2, 20.00, 300, 100, NULL),

-- Dairy Products
('Alaska Evaporated Milk 370ml', 'DAIRY-ALASKA-001', 2, 4, 45.00, 80, 30, '2026-08-15'),
('Eden Cheese 165g', 'DAIRY-EDEN-001', 2, 4, 75.00, 60, 25, '2026-07-20'),
('Nestle Fresh Milk 1L', 'DAIRY-NESTLE-001', 2, 4, 95.00, 50, 20, '2026-02-28'),

-- Canned Goods
('555 Sardines 155g', 'CAN-555-001', 3, 1, 28.00, 200, 50, '2027-06-30'),
('CDO Corned Beef 175g', 'CAN-CDO-001', 3, 1, 65.00, 150, 40, '2027-03-31'),
('Del Monte Fruit Cocktail 432g', 'CAN-DELMONTE-001', 3, 1, 85.00, 100, 30, '2026-09-30'),

-- Snacks
('Jack n Jill Piattos 85g', 'SNACK-PIATTOS-001', 4, 5, 35.00, 180, 50, '2026-06-30'),
('Skyflakes Crackers 250g', 'SNACK-SKYFLAKES-001', 4, 5, 42.00, 150, 40, '2026-05-31'),
('Oishi Prawn Crackers 90g', 'SNACK-OISHI-001', 4, 5, 30.00, 200, 60, '2026-07-15'),

-- Personal Care
('Safeguard Bar Soap 130g', 'CARE-SAFEGUARD-001', 5, 1, 38.00, 120, 40, NULL),
('Colgate Toothpaste 150g', 'CARE-COLGATE-001', 5, 1, 85.00, 90, 30, '2027-01-31'),
('Palmolive Shampoo 340ml', 'CARE-PALMOLIVE-001', 5, 1, 125.00, 70, 25, '2027-02-28'),

-- Household
('Tide Detergent Powder 1kg', 'HOME-TIDE-001', 6, 1, 180.00, 60, 20, NULL),
('Zonrox Bleach 1L', 'HOME-ZONROX-001', 6, 1, 55.00, 80, 25, '2027-12-31'),

-- Fresh Produce
('Red Onions 1kg', 'FRESH-ONION-001', 7, 3, 120.00, 25, 10, '2026-02-15'),
('Tomatoes 1kg', 'FRESH-TOMATO-001', 7, 3, 80.00, 30, 10, '2026-02-10'),
('Carrots 1kg', 'FRESH-CARROT-001', 7, 3, 90.00, 20, 10, '2026-02-20'),

-- Frozen Foods
('Selecta Ice Cream 1.5L', 'FROZEN-SELECTA-001', 8, 4, 285.00, 40, 15, '2026-12-31'),

-- Bakery
('Gardenia White Bread 600g', 'BAKERY-GARDENIA-001', 9, 1, 58.00, 8, 20, '2026-01-28'),
('Pan de Sal 10pcs', 'BAKERY-PANDESAL-001', 9, 1, 25.00, 5, 30, '2026-01-24'),

-- Condiments
('UFC Banana Catsup 320g', 'COND-UFC-001', 10, 1, 42.00, 100, 30, '2027-04-30'),
('Silver Swan Soy Sauce 385ml', 'COND-SILVERSWAN-001', 10, 1, 35.00, 120, 35, '2027-05-31');
GO

-- ============================================================
-- CREATE INDEXES FOR PERFORMANCE
-- ============================================================
CREATE INDEX IX_Products_CategoryID ON Products(CategoryID);
CREATE INDEX IX_Products_SupplierID ON Products(SupplierID);
CREATE INDEX IX_Products_ExpiryDate ON Products(ExpiryDate);
GO

-- ============================================================
-- DISPLAY SETUP SUMMARY
-- ============================================================
PRINT '============================================================';
PRINT 'Database Setup Complete!';
PRINT '============================================================';
PRINT 'Database: inventory_db';
PRINT '';
PRINT 'Tables Created:';
PRINT '  - Users';
PRINT '  - Categories (' + CAST((SELECT COUNT(*) FROM Categories) AS VARCHAR) + ' records)';
PRINT '  - Suppliers (' + CAST((SELECT COUNT(*) FROM Suppliers) AS VARCHAR) + ' records)';
PRINT '  - Products (' + CAST((SELECT COUNT(*) FROM Products) AS VARCHAR) + ' records)';
PRINT '';
PRINT 'Views Created:';
PRINT '  - vw_ExpiringSoon';
PRINT '';
PRINT 'NOTE: No default users created. Register through the application.';
PRINT '      Accepted roles: admin, staff';
PRINT '============================================================';
GO
