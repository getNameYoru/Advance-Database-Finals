# Grocery Inventory System - Advanced Database Features

## Project Overview
A comprehensive inventory management system for Philippine grocery stores using Flask and SQL Server 2025 Express Edition.

## Advanced Database Features Implemented

### 1. Complex JOINs
- **Multiple Table Joins**: Product inventory queries join Products, Categories, Suppliers, and StockTransactions tables
- **LEFT JOINs**: Used for optional relationships (e.g., products without sales history)
- **INNER JOINs**: Used for required relationships (e.g., products must have categories)

**Example Locations:**
- `models.py`: `get_sales_report()` - Lines 293-335
- `models.py`: `get_dashboard_stats()` - Lines 185-189
- `advanced_queries.sql`: `sp_GetSalesReportWithRankings` - Lines 17-35

### 2. Aggregate Functions
- **SUM()**: Calculate total revenue, stock quantities
- **COUNT()**: Count transactions, sales, products
- **AVG()**: Calculate average daily sales
- **MAX/MIN()**: Find latest transactions, highest/lowest values

**Example Locations:**
- `models.py`: `get_sales_transaction_stats()` - Lines 1214-1278
- `advanced_queries.sql`: All stored procedures use aggregates

### 3. GROUP BY and HAVING Clauses
- **GROUP BY**: Group sales by product, category, user
- **HAVING**: Filter grouped results (e.g., products with sales > 0)

**Example Locations:**
- `models.py`: `get_sales_report()` - Uses GROUP BY ProductID
- `advanced_queries.sql`: `sp_UserActivityReport` - Groups by user with HAVING clause

### 4. Subqueries
- **Scalar Subqueries**: Calculate totals for individual products
- **Correlated Subqueries**: Filter based on related data
- **EXISTS**: Check for related records

**Example Locations:**
- `advanced_queries.sql`: `sp_ProductPerformanceAnalysis` - Lines 67-104
- `advanced_queries.sql`: `vw_ProductInventorySummary` - Lines 219-253

### 5. Window Functions
- **RANK()**: Rank products by revenue within categories
- **ROW_NUMBER()**: Number top-selling products per category
- **SUM() OVER()**: Calculate running totals
- **PARTITION BY**: Separate calculations by category

**Example Locations:**
- `advanced_queries.sql`: `sp_GetSalesReportWithRankings` - Lines 25-27
- `advanced_queries.sql`: `sp_GetTopSellingByCategory` - Line 50

### 6. Common Table Expressions (CTEs)
- **WITH Clause**: Create temporary result sets
- **Recursive CTEs**: Could be used for hierarchical data

**Example Locations:**
- `advanced_queries.sql`: `sp_GetTopSellingByCategory` - Lines 45-55

### 7. Stored Procedures
- **sp_GetSalesReportWithRankings**: Sales report with window functions
- **sp_GetTopSellingByCategory**: Top N products per category using CTEs
- **sp_ProductPerformanceAnalysis**: Comprehensive product analysis with subqueries
- **sp_UserActivityReport**: User transaction summary with date filtering

**Example Locations:**
- `advanced_queries.sql`: Lines 17-127

### 8. Triggers
- **trg_Products_UpdateTimestamp**: Auto-update timestamp on product changes
- **trg_Products_PreventDeleteWithStock**: Business rule enforcement
- **trg_Products_LogStockChanges**: Automatic audit logging

**Example Locations:**
- `advanced_queries.sql`: Lines 129-177

### 9. Views
- **vw_ExpiringSoon**: Products expiring within 30 days
- **vw_ProductInventorySummary**: Comprehensive product inventory with calculations

**Example Locations:**
- `database_setup.sql`: Lines 100-112
- `advanced_queries.sql`: Lines 179-217

### 10. User-Defined Functions
- **fn_CalculateReorderQuantity**: Calculate optimal reorder quantities based on sales history

**Example Locations:**
- `advanced_queries.sql`: Lines 255-283

## Database Schema

### Tables
1. **Users** - User authentication and role management
2. **Categories** - Product categories
3. **Suppliers** - Supplier information
4. **Products** - Product master data
5. **StockTransactions** - All inventory movements (Stock In, Stock Out, Sale)

### Relationships
- Products → Categories (Many-to-One)
- Products → Suppliers (Many-to-One)
- StockTransactions → Products (Many-to-One)
- StockTransactions → Users (Many-to-One)

## Setup Instructions

### 1. Database Setup
```bash
# Run the database setup script in SQL Server Management Studio or sqlcmd
sqlcmd -S localhost\SQLEXPRESS -i database_setup.sql
```

### 2. Advanced Queries Setup
```bash
# Run the advanced queries script to create stored procedures, triggers, etc.
sqlcmd -S localhost\SQLEXPRESS -i advanced_queries.sql
```

### 3. Python Environment
```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
.\venv\Scripts\activate  # Windows
source venv/bin/activate  # Linux/Mac

# Install dependencies
pip install -r requirements.txt
```

### 4. Configure Database Connection
Edit `config.py` with your SQL Server connection details.

### 5. Run the Application
```bash
python app.py
```

## Key Features

### Sales Transaction Module
- **Real-time Stats**: Today's sales, revenue, weekly and monthly summaries
- **Advanced Queries**: Uses window functions to calculate running totals and rankings
- **Location**: `templates/sales_transaction.html`, `routes.py`, `models.py`

### Sales Reports
- **Product Rankings**: Products ranked by revenue within categories using RANK()
- **Performance Analysis**: Multiple subqueries for comprehensive analysis
- **Top Sellers**: CTE-based query for top N products per category
- **Location**: `templates/sale_reports.html`

### Dashboard
- **Aggregate Statistics**: COUNT, SUM for inventory totals
- **Category Analysis**: GROUP BY with category-wise stock summaries
- **Location**: `templates/index.html`

## Advanced Query Examples

### 1. Sales Report with Rankings (Window Function)
```sql
SELECT 
    p.ProductName,
    SUM(st.Quantity * p.UnitPrice) as TotalRevenue,
    RANK() OVER (PARTITION BY c.CategoryID ORDER BY SUM(st.Quantity * p.UnitPrice) DESC) as CategoryRank
FROM Products p
INNER JOIN StockTransactions st ON p.ProductID = st.ProductID
GROUP BY p.ProductID, p.ProductName, c.CategoryID;
```

### 2. Top Selling Products (CTE)
```sql
WITH CategorySales AS (
    SELECT 
        CategoryID,
        ProductName,
        ROW_NUMBER() OVER (PARTITION BY CategoryID ORDER BY SUM(Quantity) DESC) as RowNum
    FROM Products
    GROUP BY CategoryID, ProductName
)
SELECT * FROM CategorySales WHERE RowNum <= 5;
```

### 3. Product Performance (Subqueries)
```sql
SELECT 
    ProductName,
    (SELECT SUM(Quantity) FROM StockTransactions WHERE ProductID = p.ProductID) as TotalSales
FROM Products p;
```

## Testing Advanced Queries

Run the test script in SQL Server:
```sql
-- Test all advanced queries
EXEC sp_GetSalesReportWithRankings;
EXEC sp_GetTopSellingByCategory @TopN = 3;
EXEC sp_ProductPerformanceAnalysis;
EXEC sp_UserActivityReport;

-- Test views
SELECT * FROM vw_ProductInventorySummary;
SELECT * FROM vw_ExpiringSoon;

-- Test function
SELECT ProductID, dbo.fn_CalculateReorderQuantity(ProductID, 7) FROM Products;
```

## Key Files

- `app.py` - Flask application entry point
- `routes.py` - Route handlers and business logic
- `models.py` - Database models and query functions
- `database_setup.sql` - Database schema and sample data
- `advanced_queries.sql` - Stored procedures, triggers, functions, and views
- `templates/` - HTML templates with Jinja2
- `static/` - CSS and JavaScript files

## Technologies Used

- **Backend**: Python 3.x, Flask
- **Database**: SQL Server 2025 Express Edition
- **Database Driver**: pyodbc
- **Frontend**: HTML5, CSS3, JavaScript, Bootstrap 5
- **Security**: Werkzeug password hashing, Flask sessions

## Advanced SQL Concepts Demonstrated

✅ Multiple table JOINs (INNER, LEFT, RIGHT)
✅ Aggregate functions (SUM, COUNT, AVG, MAX, MIN)
✅ GROUP BY with HAVING clause
✅ Subqueries (scalar, correlated, EXISTS)
✅ Window functions (RANK, ROW_NUMBER, SUM OVER, PARTITION BY)
✅ Common Table Expressions (CTEs)
✅ Stored Procedures with parameters
✅ Triggers (AFTER, INSTEAD OF)
✅ Views with complex queries
✅ User-Defined Functions
✅ Date functions (DATEDIFF, DATEADD, GETDATE)
✅ CASE expressions for conditional logic
✅ Indexing for performance optimization

## Author
ADS Final Project - Individual Submission

## Date
January 21, 2026
