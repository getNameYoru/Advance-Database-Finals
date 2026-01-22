"""
Migration script to add StockTransactions table
Run this script to add transaction tracking to existing database
"""

import pyodbc
from config import Config

def run_migration():
    try:
        print("Connecting to database...")
        conn = pyodbc.connect(Config.SQL_SERVER_CONNECTION)
        cursor = conn.cursor()
        
        print("Checking if StockTransactions table exists...")
        
        # Check if table exists
        cursor.execute("""
            SELECT COUNT(*) 
            FROM sys.tables 
            WHERE name = 'StockTransactions'
        """)
        
        exists = cursor.fetchone()[0]
        
        if exists:
            print("✓ StockTransactions table already exists!")
        else:
            print("Creating StockTransactions table...")
            
            # Create table
            cursor.execute("""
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
                )
            """)
            
            conn.commit()
            print("✓ StockTransactions table created successfully!")
            
            # Create indexes
            print("Creating indexes...")
            
            cursor.execute("""
                CREATE INDEX IX_StockTransactions_ProductID 
                ON StockTransactions(ProductID)
            """)
            
            cursor.execute("""
                CREATE INDEX IX_StockTransactions_TransactionDate 
                ON StockTransactions(TransactionDate DESC)
            """)
            
            conn.commit()
            print("✓ Indexes created successfully!")
        
        cursor.close()
        conn.close()
        
        print("\n" + "="*60)
        print("✓ Migration completed successfully!")
        print("  Stock transaction tracking is now enabled.")
        print("="*60)
        
    except Exception as e:
        print(f"\n✗ Error during migration: {e}")
        print("Please check your database connection and try again.")

if __name__ == "__main__":
    print("="*60)
    print("Stock Transaction Table Migration")
    print("="*60)
    run_migration()
