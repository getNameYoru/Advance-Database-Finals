import pyodbc
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta
from config import Config


# ==================== Database Connection Helper ====================

def get_db_connection():
    """
    Create and return a database connection using the SQL Server connection string.
    
    Returns:
        pyodbc.Connection: Database connection object
        
    Raises:
        pyodbc.Error: If connection fails
    """
    try:
        conn = pyodbc.connect(Config.SQL_SERVER_CONNECTION)
        return conn
    except pyodbc.Error as e:
        print(f"Database connection error: {e}")
        raise


# ==================== User Authentication ====================

class User:
    """
    User class for authentication and user management.
    Handles user creation, authentication, and password hashing.
    """
    
    @staticmethod
    def create_user(username, email, password, role='staff', full_name=None):
        """
        Create a new user with hashed password.
        
        Args:
            username (str): Unique username
            email (str): User email address
            password (str): Plain text password (will be hashed)
            role (str): User role (admin, staff)
            full_name (str, optional): User's full name (not used in current schema)
            
        Returns:
            dict: Success status and message
        """
        try:
            # Hash the password
            password_hash = generate_password_hash(password, method='pbkdf2:sha256')
            
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Check if username already exists
            cursor.execute("SELECT UserID FROM Users WHERE Username = ?", (username,))
            if cursor.fetchone():
                return {'success': False, 'message': 'Username already exists'}
            
            # Check if email already exists
            cursor.execute("SELECT UserID FROM Users WHERE Email = ?", (email,))
            if cursor.fetchone():
                return {'success': False, 'message': 'Email already exists'}
            
            # Insert new user
            query = """
                INSERT INTO Users (Username, Email, PasswordHash, Role, IsActive, CreatedAt)
                VALUES (?, ?, ?, ?, 1, GETDATE())
            """
            cursor.execute(query, (username, email, password_hash, role))
            conn.commit()
            
            cursor.close()
            conn.close()
            
            return {'success': True, 'message': 'User created successfully'}
            
        except pyodbc.Error as e:
            print(f"Error creating user: {e}")
            return {'success': False, 'message': f'Database error: {str(e)}'}
    
    @staticmethod
    def get_user_by_username(username):
        """
        Retrieve user information by username.
        
        Args:
            username (str): Username to search for
            
        Returns:
            dict: User information or None if not found
        """
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            query = """
                SELECT UserID, Username, Email, PasswordHash, Role, IsActive, CreatedAt
                FROM Users
                WHERE Username = ?
            """
            cursor.execute(query, (username,))
            row = cursor.fetchone()
            
            cursor.close()
            conn.close()
            
            if row:
                return {
                    'user_id': row[0],
                    'username': row[1],
                    'email': row[2],
                    'password_hash': row[3],
                    'role': row[4],
                    'is_active': row[5],
                    'created_at': row[6],
                    'full_name': row[1]  # Use username as display name
                }
            return None
            
        except pyodbc.Error as e:
            print(f"Error retrieving user: {e}")
            return None
    
    @staticmethod
    def verify_password(username, password):
        """
        Verify user credentials.
        
        Args:
            username (str): Username
            password (str): Plain text password
            
        Returns:
            dict: User information if authentication successful, None otherwise
        """
        user = User.get_user_by_username(username)
        if user and check_password_hash(user['password_hash'], password):
            return user
        return None


# ==================== Dashboard Statistics ====================

def get_dashboard_stats():
    """
    Get dashboard statistics including product counts, suppliers, and low stock items.
    
    Returns:
        dict: Dashboard statistics
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        stats = {}
        
        # Total Products
        cursor.execute("SELECT COUNT(*) FROM Products")
        stats['total_products'] = cursor.fetchone()[0]
        
        # Total Suppliers
        cursor.execute("SELECT COUNT(*) FROM Suppliers")
        stats['total_suppliers'] = cursor.fetchone()[0]
        
        # Low Stock Items (where StockQuantity < ReorderLevel)
        cursor.execute("""
            SELECT COUNT(*) 
            FROM Products 
            WHERE StockQuantity < ReorderLevel
        """)
        stats['low_stock_items'] = cursor.fetchone()[0]
        
        # Total Revenue - Calculate from inventory value (Stock * Price)
        cursor.execute("""
            SELECT ISNULL(SUM(StockQuantity * UnitPrice), 0)
            FROM Products
        """)
        stats['total_revenue'] = float(cursor.fetchone()[0])
        
        # Stock by Category
        cursor.execute("""
            SELECT c.CategoryName, SUM(p.StockQuantity) as TotalStock
            FROM Products p
            INNER JOIN Categories c ON p.CategoryID = c.CategoryID
            GROUP BY c.CategoryName
            ORDER BY TotalStock DESC
        """)
        stats['stock_by_category'] = [
            {'category': row[0], 'stock': row[1]} 
            for row in cursor.fetchall()
        ]
        
        cursor.close()
        conn.close()
        
        return stats
        
    except pyodbc.Error as e:
        print(f"Error getting dashboard stats: {e}")
        return {
            'total_products': 0,
            'total_suppliers': 0,
            'low_stock_items': 0,
            'total_revenue': 0.0,
            'stock_by_category': []
        }


def get_low_stock_items(limit=10):
    """
    Get products with low stock (below reorder level).
    
    Args:
        limit (int): Maximum number of items to return
        
    Returns:
        list: Low stock products
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        query = """
            SELECT TOP (?) 
                p.ProductID, p.ProductName, p.StockQuantity, 
                p.ReorderLevel, c.CategoryName
            FROM Products p
            INNER JOIN Categories c ON p.CategoryID = c.CategoryID
            WHERE p.StockQuantity < p.ReorderLevel
            ORDER BY p.StockQuantity ASC
        """
        cursor.execute(query, (limit,))
        
        items = []
        for row in cursor.fetchall():
            items.append({
                'ProductID': row[0],
                'ProductName': row[1],
                'StockQuantity': row[2],
                'ReorderLevel': row[3],
                'CategoryName': row[4]
            })
        
        cursor.close()
        conn.close()
        
        return items
        
    except pyodbc.Error as e:
        print(f"Error getting low stock items: {e}")
        return []


# ==================== Expiring Products ====================

def get_expiring_products():
    """
    Get products expiring soon from the vw_ExpiringSoon view.
    This view shows Filipino grocery items like Gardenia Bread that are nearing expiration.
    
    Returns:
        list: Products expiring soon
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        query = "SELECT * FROM vw_ExpiringSoon ORDER BY DaysUntilExpiry ASC"
        cursor.execute(query)
        
        columns = [column[0] for column in cursor.description]
        products = []
        
        for row in cursor.fetchall():
            product = dict(zip(columns, row))
            products.append(product)
        
        cursor.close()
        conn.close()
        
        return products
        
    except pyodbc.Error as e:
        print(f"Error getting expiring products: {e}")
        return []


# ==================== Sales Report ====================

def get_sales_report():
    """
    Generate sales report from actual StockTransactions data using stored procedure.
    Uses advanced query with JOINs, aggregates, and window functions.
    
    Returns:
        list: Sales report data with actual product sales metrics and rankings
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Try to call stored procedure with advanced queries (window functions, rankings)
        try:
            cursor.execute("EXEC sp_GetSalesReportWithRankings")
        except pyodbc.Error as proc_error:
            # Fallback to direct query if stored procedure doesn't exist
            print(f"Stored procedure not found, using fallback query: {proc_error}")
            cursor.execute("""
                SELECT 
                    p.ProductName,
                    c.CategoryName,
                    ISNULL(SUM(st.Quantity), 0) as TotalQuantity,
                    p.UnitPrice as Price,
                    ISNULL(SUM(st.Quantity * p.UnitPrice), 0) as TotalRevenue,
                    MAX(st.TransactionDate) as LastSaleDate
                FROM Products p
                INNER JOIN Categories c ON p.CategoryID = c.CategoryID
                LEFT JOIN StockTransactions st ON p.ProductID = st.ProductID 
                    AND st.TransactionType = 'Sale'
                GROUP BY p.ProductName, c.CategoryName, p.UnitPrice
                HAVING ISNULL(SUM(st.Quantity), 0) > 0
                ORDER BY TotalRevenue DESC
            """)
        
        columns = [column[0] for column in cursor.description]
        report = []
        
        for row in cursor.fetchall():
            item = dict(zip(columns, row))
            # Format the LastSaleDate
            if item.get('LastSaleDate') and item['LastSaleDate'] is not None:
                try:
                    item['LastSaleDate'] = item['LastSaleDate'].strftime('%Y-%m-%d')
                except:
                    item['LastSaleDate'] = str(item['LastSaleDate'])
            else:
                item['LastSaleDate'] = None
            # Convert Decimal to float for JSON serialization
            if item.get('TotalRevenue'):
                item['TotalRevenue'] = float(item['TotalRevenue'])
            if item.get('Price'):
                item['Price'] = float(item['Price'])
            if item.get('RunningTotal'):
                item['RunningTotal'] = float(item['RunningTotal'])
            report.append(item)
        
        cursor.close()
        conn.close()
        
        return report
        
    except Exception as e:
        print(f"Error generating sales report: {e}")
        import traceback
        traceback.print_exc()
        return []


def get_top_selling_by_category(top_n=5):
    """
    Get top selling products by category using CTE and window functions.
    Uses advanced query with Common Table Expressions.
    
    Args:
        top_n (int): Number of top products per category
        
    Returns:
        list: Top selling products grouped by category
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Call stored procedure with CTE and ROW_NUMBER
        cursor.execute("EXEC sp_GetTopSellingByCategory @TopN = ?", (top_n,))
        
        columns = [column[0] for column in cursor.description]
        results = []
        
        for row in cursor.fetchall():
            item = dict(zip(columns, row))
            if item.get('Revenue'):
                item['Revenue'] = float(item['Revenue'])
            results.append(item)
        
        cursor.close()
        conn.close()
        
        return results
        
    except pyodbc.Error as e:
        print(f"Error getting top selling products: {e}")
        return []


def get_product_performance_analysis():
    """
    Get comprehensive product performance analysis.
    Uses multiple JOINs, subqueries, and aggregate functions.
    
    Returns:
        list: Detailed product performance metrics
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Call stored procedure with complex subqueries
        cursor.execute("EXEC sp_ProductPerformanceAnalysis")
        
        columns = [column[0] for column in cursor.description]
        results = []
        
        for row in cursor.fetchall():
            item = dict(zip(columns, row))
            if item.get('TotalRevenue'):
                item['TotalRevenue'] = float(item['TotalRevenue'])
            results.append(item)
        
        cursor.close()
        conn.close()
        
        return results
        
    except pyodbc.Error as e:
        print(f"Error getting product performance: {e}")
        return []


def get_user_activity_report(start_date=None, end_date=None):
    """
    Get user activity report with transaction summaries.
    Uses JOINs, GROUP BY with HAVING, and subqueries.
    
    Args:
        start_date (datetime): Start date for report
        end_date (datetime): End date for report
        
    Returns:
        list: User activity statistics
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Call stored procedure with date parameters
        if start_date and end_date:
            cursor.execute("EXEC sp_UserActivityReport @StartDate = ?, @EndDate = ?", (start_date, end_date))
        else:
            cursor.execute("EXEC sp_UserActivityReport")
        
        columns = [column[0] for column in cursor.description]
        results = []
        
        for row in cursor.fetchall():
            item = dict(zip(columns, row))
            if item.get('TotalRevenue'):
                item['TotalRevenue'] = float(item['TotalRevenue'])
            if item.get('FirstTransaction'):
                item['FirstTransaction'] = item['FirstTransaction'].strftime('%Y-%m-%d %H:%M:%S')
            if item.get('LastTransaction'):
                item['LastTransaction'] = item['LastTransaction'].strftime('%Y-%m-%d %H:%M:%S')
            results.append(item)
        
        cursor.close()
        conn.close()
        
        return results
        
    except pyodbc.Error as e:
        print(f"Error getting user activity report: {e}")
        return []
        print(f"Error generating sales report: {e}")
        return []


def get_sales_trend(days=30):
    """
    Get daily sales trend for the specified number of days.
    Simulates sales data based on product prices and stock movements.
    
    Args:
        days (int): Number of days to retrieve
        
    Returns:
        dict: Sales trend data with dates and revenues
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Get total revenue per day (simulated)
        query = """
            WITH DateRange AS (
                SELECT DATEADD(DAY, -?, CAST(GETDATE() AS DATE)) as StartDate
            ),
            DailySales AS (
                SELECT 
                    DATEADD(DAY, number, (SELECT StartDate FROM DateRange)) as SaleDate
                FROM master..spt_values
                WHERE type = 'P' AND number < ?
            )
            SELECT 
                CAST(ds.SaleDate AS DATE) as SaleDate,
                -- Simulate daily revenue using a formula based on product data
                SUM(p.UnitPrice * 
                    CASE 
                        WHEN p.StockQuantity < p.ReorderLevel THEN 5
                        ELSE 2
                    END
                ) * (0.5 + (ABS(CHECKSUM(NEWID())) % 100) / 200.0) as DailyRevenue
            FROM DailySales ds
            CROSS JOIN Products p
            WHERE p.UnitPrice > 0
            GROUP BY CAST(ds.SaleDate AS DATE)
            ORDER BY SaleDate ASC
        """
        cursor.execute(query, (days - 1, days))
        
        dates = []
        revenues = []
        
        for row in cursor.fetchall():
            dates.append(row[0].strftime('%Y-%m-%d'))
            revenues.append(round(float(row[1]), 2))
        
        cursor.close()
        conn.close()
        
        return {'dates': dates, 'revenues': revenues}
        
    except pyodbc.Error as e:
        print(f"Error getting sales trend: {e}")
        return {'dates': [], 'revenues': []}


def get_sales_by_category():
    """
    Get total sales grouped by product category.
    Simulates sales based on product stock and pricing.
    
    Returns:
        dict: Sales data by category
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        query = """
            SELECT 
                c.CategoryName,
                SUM(
                    CASE 
                        WHEN p.StockQuantity < p.ReorderLevel 
                        THEN ((p.ReorderLevel - p.StockQuantity) * 2) * p.UnitPrice
                        ELSE (p.ReorderLevel * 0.3) * p.UnitPrice
                    END
                ) as TotalRevenue
            FROM Products p
            INNER JOIN Categories c ON p.CategoryID = c.CategoryID
            WHERE p.UnitPrice > 0
            GROUP BY c.CategoryName
            ORDER BY TotalRevenue DESC
        """
        cursor.execute(query)
        
        categories = []
        revenues = []
        
        for row in cursor.fetchall():
            categories.append(row[0])
            revenues.append(float(row[1]))
        
        cursor.close()
        conn.close()
        
        return {'categories': categories, 'revenues': revenues}
        
    except pyodbc.Error as e:
        print(f"Error getting sales by category: {e}")
        return {'categories': [], 'revenues': []}


# ==================== Product CRUD Operations ====================

def get_all_products():
    """
    Get all products with category information.
    
    Returns:
        list: All products
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        query = """
            SELECT 
                p.ProductID, p.SKU, p.ProductName, p.UnitPrice, p.StockQuantity,
                p.ReorderLevel, p.ExpiryDate, p.SupplierID, p.CategoryID,
                c.CategoryName, s.SupplierName
            FROM Products p
            INNER JOIN Categories c ON p.CategoryID = c.CategoryID
            LEFT JOIN Suppliers s ON p.SupplierID = s.SupplierID
            ORDER BY p.ProductName ASC
        """
        cursor.execute(query)
        
        products = []
        for row in cursor.fetchall():
            products.append({
                'ProductID': row[0],
                'SKU': row[1],
                'Name': row[2],
                'Price': float(row[3]),
                'StockQuantity': row[4],
                'ReorderLevel': row[5],
                'ExpiryDate': row[6].strftime('%Y-%m-%d') if row[6] else None,
                'SupplierID': row[7],
                'CategoryID': row[8],
                'CategoryName': row[9],
                'SupplierName': row[10]
            })
        
        cursor.close()
        conn.close()
        
        return products
        
    except pyodbc.Error as e:
        print(f"Error getting products: {e}")
        return []


def add_product(sku, name, category_id, price, stock_quantity, reorder_level, supplier_id, expiry_date=None):
    """
    Add a new product to the database.
    Uses parameterized queries to prevent SQL injection.
    
    Args:
        sku (str): Product SKU
        name (str): Product name
        category_id (int): Category ID
        price (float): Product price
        stock_quantity (int): Initial stock quantity
        reorder_level (int): Reorder level threshold
        supplier_id (int): Supplier ID
        expiry_date (str, optional): Expiry date in YYYY-MM-DD format
        
    Returns:
        dict: Success status and message
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Check if SKU already exists
        cursor.execute("SELECT ProductID FROM Products WHERE SKU = ?", (sku,))
        if cursor.fetchone():
            cursor.close()
            conn.close()
            return {'success': False, 'message': 'SKU already exists'}
        
        # Insert new product
        query = """
            INSERT INTO Products (SKU, ProductName, CategoryID, UnitPrice, StockQuantity, ReorderLevel, SupplierID, ExpiryDate)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """
        cursor.execute(query, (sku, name, category_id, price, stock_quantity, reorder_level, supplier_id, expiry_date))
        conn.commit()
        
        cursor.close()
        conn.close()
        
        return {'success': True, 'message': 'Product added successfully'}
        
    except pyodbc.Error as e:
        print(f"Error adding product: {e}")
        return {'success': False, 'message': f'Database error: {str(e)}'}


def delete_product(product_id):
    """
    Delete a product from the database.
    Uses parameterized query to prevent SQL injection.
    
    Args:
        product_id (int): Product ID to delete
        
    Returns:
        dict: Success status and message
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Check if product exists
        cursor.execute("SELECT ProductName FROM Products WHERE ProductID = ?", (product_id,))
        product = cursor.fetchone()
        
        if not product:
            cursor.close()
            conn.close()
            return {'success': False, 'message': 'Product not found'}
        
        # Delete product
        cursor.execute("DELETE FROM Products WHERE ProductID = ?", (product_id,))
        conn.commit()
        
        cursor.close()
        conn.close()
        
        return {'success': True, 'message': f'Product "{product[0]}" deleted successfully'}
        
    except pyodbc.Error as e:
        print(f"Error deleting product: {e}")
        return {'success': False, 'message': f'Database error: {str(e)}'}


def update_product(product_id, **kwargs):
    """
    Update product information.
    Uses parameterized queries to prevent SQL injection.
    
    Args:
        product_id (int): Product ID to update
        **kwargs: Fields to update (name, price, stock_quantity, etc.)
        
    Returns:
        dict: Success status and message
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Build update query dynamically
        allowed_fields = ['SKU', 'ProductName', 'CategoryID', 'UnitPrice', 'StockQuantity', 'ReorderLevel', 'SupplierID', 'ExpiryDate']
        update_fields = []
        values = []
        
        for key, value in kwargs.items():
            if key in allowed_fields:
                update_fields.append(f"{key} = ?")
                values.append(value)
        
        if not update_fields:
            return {'success': False, 'message': 'No valid fields to update'}
        
        values.append(product_id)
        query = f"UPDATE Products SET {', '.join(update_fields)} WHERE ProductID = ?"
        
        cursor.execute(query, values)
        conn.commit()
        
        cursor.close()
        conn.close()
        
        return {'success': True, 'message': 'Product updated successfully'}
        
    except pyodbc.Error as e:
        print(f"Error updating product: {e}")
        return {'success': False, 'message': f'Database error: {str(e)}'}


# ==================== Helper Functions ====================

def get_all_categories():
    """Get all product categories."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT CategoryID, CategoryName FROM Categories ORDER BY CategoryName")
        categories = [{'CategoryID': row[0], 'CategoryName': row[1]} for row in cursor.fetchall()]
        cursor.close()
        conn.close()
        return categories
    except pyodbc.Error as e:
        print(f"Error getting categories: {e}")
        return []


def get_all_suppliers():
    """Get all suppliers with full details."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT SupplierID, SupplierName, ContactPerson, Email, PhoneNumber 
            FROM Suppliers 
            ORDER BY SupplierName
        """)
        suppliers = [
            {
                'SupplierID': row[0], 
                'SupplierName': row[1], 
                'ContactPerson': row[2],
                'Email': row[3],
                'PhoneNumber': row[4]
            } 
            for row in cursor.fetchall()
        ]
        cursor.close()
        conn.close()
        return suppliers
    except pyodbc.Error as e:
        print(f"Error getting suppliers: {e}")
        return []


def add_supplier(supplier_name, contact_person, email, phone):
    """Add a new supplier to the database."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Check if supplier already exists
        cursor.execute("SELECT SupplierID FROM Suppliers WHERE SupplierName = ?", (supplier_name,))
        if cursor.fetchone():
            cursor.close()
            conn.close()
            return {'success': False, 'message': 'Supplier with this name already exists'}
        
        # Insert new supplier
        query = """
            INSERT INTO Suppliers (SupplierName, ContactPerson, Email, PhoneNumber)
            VALUES (?, ?, ?, ?)
        """
        cursor.execute(query, (supplier_name, contact_person, email, phone))
        conn.commit()
        cursor.close()
        conn.close()
        
        return {'success': True, 'message': 'Supplier added successfully'}
    except pyodbc.Error as e:
        print(f"Error adding supplier: {e}")
        return {'success': False, 'message': f'Database error: {str(e)}'}


def update_supplier(supplier_id, supplier_name, contact_person, email, phone):
    """Update an existing supplier."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Check if another supplier with the same name exists
        cursor.execute(
            "SELECT SupplierID FROM Suppliers WHERE SupplierName = ? AND SupplierID != ?", 
            (supplier_name, supplier_id)
        )
        if cursor.fetchone():
            cursor.close()
            conn.close()
            return {'success': False, 'message': 'Another supplier with this name already exists'}
        
        # Update supplier
        query = """
            UPDATE Suppliers 
            SET SupplierName = ?, ContactPerson = ?, Email = ?, PhoneNumber = ?
            WHERE SupplierID = ?
        """
        cursor.execute(query, (supplier_name, contact_person, email, phone, supplier_id))
        conn.commit()
        cursor.close()
        conn.close()
        
        return {'success': True, 'message': 'Supplier updated successfully'}
    except pyodbc.Error as e:
        print(f"Error updating supplier: {e}")
        return {'success': False, 'message': f'Database error: {str(e)}'}


def delete_supplier(supplier_id):
    """Delete a supplier from the database."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Check if supplier has associated products
        cursor.execute("SELECT COUNT(*) FROM Products WHERE SupplierID = ?", (supplier_id,))
        product_count = cursor.fetchone()[0]
        
        if product_count > 0:
            cursor.close()
            conn.close()
            return {
                'success': False, 
                'message': f'Cannot delete supplier. {product_count} product(s) are associated with this supplier.'
            }
        
        # Delete supplier
        cursor.execute("DELETE FROM Suppliers WHERE SupplierID = ?", (supplier_id,))
        conn.commit()
        cursor.close()
        conn.close()
        
        return {'success': True, 'message': 'Supplier deleted successfully'}
    except pyodbc.Error as e:
        print(f"Error deleting supplier: {e}")
        return {'success': False, 'message': f'Database error: {str(e)}'}


# ==================== User Management Functions ====================

def get_all_users():
    """Get all users from the database."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT UserID, Username, Email, Role, IsActive, CreatedAt
            FROM Users
            ORDER BY CreatedAt DESC
        """)
        users = [
            {
                'UserID': row[0],
                'Username': row[1],
                'Email': row[2],
                'Role': row[3],
                'IsActive': row[4],
                'CreatedAt': row[5]
            }
            for row in cursor.fetchall()
        ]
        cursor.close()
        conn.close()
        return users
    except pyodbc.Error as e:
        print(f"Error getting users: {e}")
        return []


def promote_user_to_admin(user_id):
    """
    Promote a staff user to admin role.
    Only use when authorized by an existing admin.
    
    Args:
        user_id (int): User ID to promote
        
    Returns:
        dict: Success status and message
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Update user role to admin
        cursor.execute("""
            UPDATE Users
            SET Role = 'admin'
            WHERE UserID = ? AND Role = 'staff'
        """, (user_id,))
        
        conn.commit()
        
        if cursor.rowcount > 0:
            cursor.close()
            conn.close()
            return {'success': True, 'message': 'User promoted to admin successfully'}
        else:
            cursor.close()
            conn.close()
            return {'success': False, 'message': 'User not found or already an admin'}
            
    except pyodbc.Error as e:
        print(f"Error promoting user: {e}")
        return {'success': False, 'message': f'Database error: {str(e)}'}


def demote_admin_to_staff(user_id):
    """
    Demote an admin user to staff role.
    
    Args:
        user_id (int): User ID to demote
        
    Returns:
        dict: Success status and message
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Check if this is the last admin
        cursor.execute("SELECT COUNT(*) FROM Users WHERE Role = 'admin'")
        admin_count = cursor.fetchone()[0]
        
        if admin_count <= 1:
            cursor.close()
            conn.close()
            return {'success': False, 'message': 'Cannot demote the last admin. At least one admin must exist.'}
        
        # Update user role to staff
        cursor.execute("""
            UPDATE Users
            SET Role = 'staff'
            WHERE UserID = ? AND Role = 'admin'
        """, (user_id,))
        
        conn.commit()
        
        if cursor.rowcount > 0:
            cursor.close()
            conn.close()
            return {'success': True, 'message': 'Admin demoted to staff successfully'}
        else:
            cursor.close()
            conn.close()
            return {'success': False, 'message': 'User not found or not an admin'}
            
    except pyodbc.Error as e:
        print(f"Error demoting user: {e}")
        return {'success': False, 'message': f'Database error: {str(e)}'}


# ==================== Stock Management Functions (Staff) ====================

def add_stock(product_id, quantity, notes='', user_id=None):
    """
    Add stock to a product (Stock In).
    Staff function for receiving new inventory.
    
    Args:
        product_id (int): Product ID
        quantity (int): Quantity to add
        notes (str): Optional notes about the transaction
        user_id (int): ID of user performing the action
        
    Returns:
        dict: Success status and message
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Get current stock
        cursor.execute("SELECT StockQuantity, ProductName FROM Products WHERE ProductID = ?", (product_id,))
        result = cursor.fetchone()
        
        if not result:
            cursor.close()
            conn.close()
            return {'success': False, 'message': 'Product not found'}
        
        current_stock = result[0]
        product_name = result[1]
        new_stock = current_stock + quantity
        
        # Update stock quantity
        cursor.execute("""
            UPDATE Products
            SET StockQuantity = ?, UpdatedAt = GETDATE()
            WHERE ProductID = ?
        """, (new_stock, product_id))
        
        # Log transaction
        cursor.execute("""
            INSERT INTO StockTransactions (ProductID, UserID, TransactionType, Quantity, PreviousStock, NewStock, Reason, Notes)
            VALUES (?, ?, 'Stock In', ?, ?, ?, 'Stock Received', ?)
        """, (product_id, user_id, quantity, current_stock, new_stock, notes))
        
        conn.commit()
        cursor.close()
        conn.close()
        
        return {
            'success': True,
            'message': f'Stock added successfully. {product_name}: {current_stock} → {new_stock}',
            'old_stock': current_stock,
            'new_stock': new_stock
        }
        
    except pyodbc.Error as e:
        print(f"Error adding stock: {e}")
        return {'success': False, 'message': f'Database error: {str(e)}'}


def remove_stock(product_id, quantity, reason='', notes='', user_id=None):
    """
    Remove stock from a product (Stock Out).
    Staff function for damaged, expired, or wasted items.
    
    Args:
        product_id (int): Product ID
        quantity (int): Quantity to remove
        reason (str): Reason for stock removal (Damaged, Expired, Waste, etc.)
        notes (str): Optional notes about the transaction
        user_id (int): ID of user performing the action
        
    Returns:
        dict: Success status and message
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Get current stock
        cursor.execute("SELECT StockQuantity, ProductName FROM Products WHERE ProductID = ?", (product_id,))
        result = cursor.fetchone()
        
        if not result:
            cursor.close()
            conn.close()
            return {'success': False, 'message': 'Product not found'}
        
        current_stock = result[0]
        product_name = result[1]
        
        # Check if we have enough stock
        if current_stock < quantity:
            cursor.close()
            conn.close()
            return {
                'success': False, 
                'message': f'Insufficient stock. Available: {current_stock}, Requested: {quantity}'
            }
        
        new_stock = current_stock - quantity
        
        # Update stock quantity
        cursor.execute("""
            UPDATE Products
            SET StockQuantity = ?, UpdatedAt = GETDATE()
            WHERE ProductID = ?
        """, (new_stock, product_id))
        
        # Log transaction
        cursor.execute("""
            INSERT INTO StockTransactions (ProductID, UserID, TransactionType, Quantity, PreviousStock, NewStock, Reason, Notes)
            VALUES (?, ?, 'Stock Out', ?, ?, ?, ?, ?)
        """, (product_id, user_id, quantity, current_stock, new_stock, reason, notes))
        
        conn.commit()
        cursor.close()
        conn.close()
        
        return {
            'success': True,
            'message': f'Stock removed successfully. {product_name}: {current_stock} → {new_stock} (Reason: {reason})',
            'old_stock': current_stock,
            'new_stock': new_stock
        }
        
    except pyodbc.Error as e:
        print(f"Error removing stock: {e}")
        return {'success': False, 'message': f'Database error: {str(e)}'}


def record_sale(items, user_id=None):
    """
    Record a sale transaction and decrease stock (Stock Out).
    Staff function for selling products.
    
    Args:
        items (list): List of dicts with product_id and quantity
                     Example: [{'productId': 1, 'quantity': 2}, ...]
        user_id (int, optional): ID of the user recording the sale
        
    Returns:
        dict: Success status and message
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        total_amount = 0
        updated_products = []
        
        # Process each item
        for item in items:
            product_id = item['productId']
            quantity = item['quantity']
            
            # Get current stock and price
            cursor.execute("""
                SELECT StockQuantity, UnitPrice, ProductName 
                FROM Products 
                WHERE ProductID = ?
            """, (product_id,))
            result = cursor.fetchone()
            
            if not result:
                cursor.close()
                conn.close()
                return {'success': False, 'message': f'Product ID {product_id} not found'}
            
            current_stock = result[0]
            unit_price = result[1]
            product_name = result[2]
            
            # Check stock availability
            if current_stock < quantity:
                cursor.close()
                conn.close()
                return {
                    'success': False,
                    'message': f'Insufficient stock for {product_name}. Available: {current_stock}, Requested: {quantity}'
                }
            
            # Calculate new stock
            new_stock = current_stock - quantity
            
            # Update stock
            cursor.execute("""
                UPDATE Products
                SET StockQuantity = ?, UpdatedAt = GETDATE()
                WHERE ProductID = ?
            """, (new_stock, product_id))
            
            # Record transaction in StockTransactions table
            cursor.execute("""
                INSERT INTO StockTransactions 
                (ProductID, UserID, TransactionType, Quantity, PreviousStock, NewStock, Reason, Notes, TransactionDate)
                VALUES (?, ?, 'Sale', ?, ?, ?, 'Customer purchase', ?, GETDATE())
            """, (product_id, user_id, quantity, current_stock, new_stock, 
                  f'Sold {quantity} units of {product_name} - Revenue: ₱{unit_price * quantity:.2f}'))
            
            # Calculate item total
            item_total = unit_price * quantity
            total_amount += item_total
            
            updated_products.append({
                'name': product_name,
                'quantity': quantity,
                'old_stock': current_stock,
                'new_stock': new_stock
            })
        
        conn.commit()
        cursor.close()
        conn.close()
        
        return {
            'success': True,
            'message': 'Sale recorded successfully',
            'total_amount': total_amount,
            'updated_products': updated_products
        }
        
    except pyodbc.Error as e:
        print(f"Error recording sale: {e}")
        return {'success': False, 'message': f'Database error: {str(e)}'}


def get_stock_transactions(limit=50, transaction_type=None):
    """
    Get stock transaction history.
    
    Args:
        limit (int): Maximum number of records to return
        transaction_type (str): Filter by type ('Stock In', 'Stock Out', 'Sale')
        
    Returns:
        list: Transaction records
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        query = """
            SELECT 
                st.TransactionID,
                st.TransactionType,
                p.ProductName,
                p.SKU,
                st.Quantity,
                st.PreviousStock,
                st.NewStock,
                st.Reason,
                st.Notes,
                st.TransactionDate,
                u.Username
            FROM StockTransactions st
            INNER JOIN Products p ON st.ProductID = p.ProductID
            LEFT JOIN Users u ON st.UserID = u.UserID
        """
        
        if transaction_type:
            query += " WHERE st.TransactionType = ?"
            cursor.execute(query + " ORDER BY st.TransactionDate DESC", (transaction_type,))
        else:
            cursor.execute(query + " ORDER BY st.TransactionDate DESC")
        
        rows = cursor.fetchmany(limit)
        
        transactions = []
        for row in rows:
            transactions.append({
                'TransactionID': row[0],
                'TransactionType': row[1],
                'ProductName': row[2],
                'SKU': row[3],
                'Quantity': row[4],
                'PreviousStock': row[5],
                'NewStock': row[6],
                'Reason': row[7] or 'N/A',
                'Notes': row[8] or '',
                'TransactionDate': row[9],
                'Username': row[10] or 'System'
            })
        
        cursor.close()
        conn.close()
        
        return transactions
        
    except pyodbc.Error as e:
        print(f"Error getting transactions: {e}")
        return []


def get_sales_transaction_stats():
    """
    Get statistics for sales transactions (today's sales and overall).
    
    Returns:
        dict: Sales statistics including today's and total sales
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Get today's sales stats
        cursor.execute("""
            SELECT 
                COUNT(*) as TodaySalesCount,
                ISNULL(SUM(st.Quantity), 0) as TodayItemsSold,
                ISNULL(SUM(st.Quantity * p.UnitPrice), 0) as TodayRevenue
            FROM StockTransactions st
            INNER JOIN Products p ON st.ProductID = p.ProductID
            WHERE st.TransactionType = 'Sale'
                AND CAST(st.TransactionDate AS DATE) = CAST(GETDATE() AS DATE)
        """)
        today_row = cursor.fetchone()
        
        # Get total sales stats (all time)
        cursor.execute("""
            SELECT 
                COUNT(*) as TotalSalesCount,
                ISNULL(SUM(st.Quantity), 0) as TotalItemsSold,
                ISNULL(SUM(st.Quantity * p.UnitPrice), 0) as TotalRevenue
            FROM StockTransactions st
            INNER JOIN Products p ON st.ProductID = p.ProductID
            WHERE st.TransactionType = 'Sale'
        """)
        total_row = cursor.fetchone()
        
        # Get this week's sales stats
        cursor.execute("""
            SELECT 
                COUNT(*) as WeekSalesCount,
                ISNULL(SUM(st.Quantity), 0) as WeekItemsSold,
                ISNULL(SUM(st.Quantity * p.UnitPrice), 0) as WeekRevenue
            FROM StockTransactions st
            INNER JOIN Products p ON st.ProductID = p.ProductID
            WHERE st.TransactionType = 'Sale'
                AND st.TransactionDate >= DATEADD(DAY, -7, GETDATE())
        """)
        week_row = cursor.fetchone()
        
        # Get this month's sales stats
        cursor.execute("""
            SELECT 
                COUNT(*) as MonthSalesCount,
                ISNULL(SUM(st.Quantity), 0) as MonthItemsSold,
                ISNULL(SUM(st.Quantity * p.UnitPrice), 0) as MonthRevenue
            FROM StockTransactions st
            INNER JOIN Products p ON st.ProductID = p.ProductID
            WHERE st.TransactionType = 'Sale'
                AND MONTH(st.TransactionDate) = MONTH(GETDATE())
                AND YEAR(st.TransactionDate) = YEAR(GETDATE())
        """)
        month_row = cursor.fetchone()
        
        cursor.close()
        conn.close()
        
        return {
            'today_sales_count': today_row[0] if today_row else 0,
            'today_items_sold': today_row[1] if today_row else 0,
            'today_revenue': float(today_row[2]) if today_row else 0.0,
            'total_sales_count': total_row[0] if total_row else 0,
            'total_items_sold': total_row[1] if total_row else 0,
            'total_revenue': float(total_row[2]) if total_row else 0.0,
            'week_sales_count': week_row[0] if week_row else 0,
            'week_items_sold': week_row[1] if week_row else 0,
            'week_revenue': float(week_row[2]) if week_row else 0.0,
            'month_sales_count': month_row[0] if month_row else 0,
            'month_items_sold': month_row[1] if month_row else 0,
            'month_revenue': float(month_row[2]) if month_row else 0.0
        }
        
    except pyodbc.Error as e:
        print(f"Error getting sales transaction stats: {e}")
        return {
            'today_sales_count': 0,
            'today_items_sold': 0,
            'today_revenue': 0.0,
            'total_sales_count': 0,
            'total_items_sold': 0,
            'total_revenue': 0.0,
            'week_sales_count': 0,
            'week_items_sold': 0,
            'week_revenue': 0.0,
            'month_sales_count': 0,
            'month_items_sold': 0,
            'month_revenue': 0.0
        }
