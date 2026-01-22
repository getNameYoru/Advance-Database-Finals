# 🛒 Philippine Grocery Inventory System

A comprehensive inventory management system built with Flask, MS SQL Server, and Bootstrap 5.

## ✨ Features

### 👤 For Staff Users:
- ✅ **Record Sales** - Process customer purchases and automatically decrease stock
- ✅ **Stock In** - Add inventory when new products arrive
- ✅ **View Inventory** - Browse all products with details
- ✅ **Dashboard** - Monitor low stock and expiring items
- ✅ **Sales Reports** - Generate and export sales analytics
- ✅ **Supplier Management** - Manage supplier information

### 👑 For Admin Users:
- ✅ All Staff features PLUS:
- ✅ **User Management** - Promote/demote users, manage roles
- ✅ **Delete Products** - Remove products from inventory

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- SQL Server 2019+ or SQL Server Express
- ODBC Driver 17 for SQL Server

### Installation

1. **Clone or extract the project**
```powershell
cd "d:\Documents\Visual Studio Code\GroceryInventorySystem"
```

2. **Activate virtual environment**
```powershell
.\venv\Scripts\activate
```

3. **Install dependencies** (if needed)
```powershell
pip install flask pyodbc werkzeug
```

4. **Setup Database**
   - Open SQL Server Management Studio (SSMS)
   - Connect to `localhost\SQLEXPRESS`
   - Open `database_setup.sql`
   - Execute the script (F5)
   - Database `inventory_db` will be created with sample data

5. **Run the application**
```powershell
python app.py
```

6. **Access the system**
   - Open browser: http://localhost:5000
   - Create your first account (will be **staff** by default)
   - First registered user should be promoted to **admin**

## 📊 Database Schema

### Tables:
- **Users** - User accounts and authentication
- **Categories** - Product categories (10 Philippine categories)
- **Suppliers** - Supplier information (5 Philippine suppliers)
- **Products** - Inventory items (25+ Philippine grocery products)

### Sample Data:
- Categories: Beverages, Dairy, Canned Goods, Snacks, Personal Care, etc.
- Products: Coca-Cola, Alaska Milk, 555 Sardines, Jack n Jill Piattos, etc.
- Suppliers: Manila Foods Corp, Cebu Beverages Inc, etc.

## 🎯 Usage Guide

### For Staff:

#### Recording a Sale:
1. Navigate to **Record Sale** in the menu
2. Select products and quantities
3. Review cart and total
4. Click **Complete Sale**
5. Stock automatically decreases

#### Adding Stock:
1. Navigate to **Stock In** in the menu
2. Select product
3. Enter quantity to add
4. Add notes (optional)
5. Click **Add Stock**
6. Stock automatically increases

#### Viewing Reports:
1. Navigate to **Sales Reports**
2. View sales table and charts
3. Click **Export CSV** for records

### For Admin:

#### Managing Users:
1. Navigate to **Users** (admin only)
2. See all registered users
3. Use **Promote** to make users admins
4. Use **Demote** to change admins to staff
5. Cannot demote the last admin (safety feature)

#### Deleting Products:
1. Navigate to **Products**
2. Find product to delete
3. Click red **Delete** button
4. Confirm deletion

## 🔐 Security Features

- **Password Hashing:** PBKDF2-SHA256
- **Session Management:** Secure Flask sessions
- **Role-Based Access:** `@login_required` and `@admin_required` decorators
- **Input Validation:** Parameterized SQL queries prevent injection
- **CSRF Protection:** Form validation
- **Last Admin Protection:** Cannot demote the only admin

## 📁 Project Structure

```
GroceryInventorySystem/
├── app.py                      # Flask application entry point
├── config.py                   # Configuration (database, session)
├── models.py                   # Database operations and business logic
├── routes.py                   # Flask routes and API endpoints
├── database_setup.sql          # Database initialization script
├── STAFF_PERMISSIONS.md        # Complete staff permissions guide
├── README.md                   # This file
├── templates/
│   ├── base.html              # Base template with navbar
│   ├── index.html             # Dashboard
│   ├── login.html             # Login page
│   ├── signup.html            # Registration page
│   ├── products.html          # Product management
│   ├── sales_transaction.html # Record sales (NEW!)
│   ├── stock_in.html          # Stock in (NEW!)
│   ├── suppliers.html         # Supplier management
│   ├── users.html             # User management (admin only)
│   └── sale_reports.html      # Sales reports and analytics
└── static/
    ├── styles.css             # Custom styling
    └── dashboard.js           # Dashboard charts
```

## 🔧 Configuration

### Database Connection (config.py):
```python
SQL_SERVER_CONNECTION = (
    'DRIVER={ODBC Driver 17 for SQL Server};'
    'SERVER=localhost\\SQLEXPRESS;'
    'DATABASE=inventory_db;'
    'Trusted_Connection=yes;'
)
```

### Change to SQL Authentication:
```python
SQL_SERVER_CONNECTION = (
    'DRIVER={ODBC Driver 17 for SQL Server};'
    'SERVER=localhost;'
    'DATABASE=inventory_db;'
    'UID=your_username;'
    'PWD=your_password;'
)
```

## 🎨 Technologies Used

### Backend:
- **Flask 3.x** - Web framework
- **pyodbc** - SQL Server connectivity
- **Werkzeug** - Password hashing

### Frontend:
- **Bootstrap 5.3.0** - UI framework
- **Font Awesome 6.4.0** - Icons
- **Chart.js 4.4.0** - Data visualization
- **Vanilla JavaScript** - Interactivity

### Database:
- **MS SQL Server 2025 Express** - Database engine
- **ODBC Driver 17** - Database connectivity

## 📝 API Endpoints

### Authentication:
- `POST /login` - User login
- `POST /signup` - User registration
- `GET /logout` - User logout

### Dashboard:
- `GET /dashboard` - Main dashboard
- `GET /api/dashboard` - Dashboard data (JSON)

### Products:
- `GET /products` - Product list page
- `POST /api/products/add` - Add product
- `PUT /api/products/update/<id>` - Update product
- `DELETE /api/products/delete/<id>` - Delete product (admin only)

### Stock Management (NEW):
- `GET /sales_transaction` - Record sale page
- `POST /api/sales/record` - Record sale transaction
- `GET /stock_in` - Stock in page
- `POST /api/stock/add` - Add stock

### Suppliers:
- `GET /suppliers` - Supplier list page
- `POST /api/suppliers/add` - Add supplier
- `PUT /api/suppliers/update/<id>` - Update supplier
- `DELETE /api/suppliers/delete/<id>` - Delete supplier

### Reports:
- `GET /sale_reports` - Sales reports page
- `GET /api/reports/sales-trend` - Sales trend data
- `GET /api/reports/sales-by-category` - Category breakdown

### Users (Admin Only):
- `GET /users` - User management page
- `POST /api/users/promote/<id>` - Promote to admin
- `POST /api/users/demote/<id>` - Demote to staff

## 🐛 Troubleshooting

### Database Connection Issues:
1. Verify SQL Server is running
2. Check SQL Server Configuration Manager
3. Enable TCP/IP protocol
4. Verify instance name (SQLEXPRESS)
5. Check Windows Firewall settings

### Login Issues:
1. Ensure database is set up (run `database_setup.sql`)
2. Register a new account
3. Check password requirements (min 8 characters)

### Stock Issues:
1. Verify product exists in database
2. Check stock quantity before sale
3. Ensure quantities are positive integers

## 📈 Future Enhancements

- [ ] Barcode scanning support
- [ ] Receipt printing
- [ ] Multi-location inventory
- [ ] Purchase order management
- [ ] Vendor performance tracking
- [ ] Advanced analytics dashboard
- [ ] Mobile responsive optimization
- [ ] Email notifications for low stock
- [ ] Batch product import/export

## 👥 User Roles

### Staff (Default)
- Can record sales and manage stock
- Can view inventory and reports
- Can manage suppliers
- **Cannot** delete products
- **Cannot** manage users

### Admin
- All staff permissions
- Can delete products
- Can manage user roles
- Can promote/demote users

## 📞 Support

For issues or questions:
1. Check `STAFF_PERMISSIONS.md` for detailed feature documentation
2. Review database logs in SQL Server
3. Check Flask console for error messages
4. Verify all dependencies are installed

## 📄 License

This project is for educational purposes as part of the ADS Final Project.

---

**Version:** 2.0
**Last Updated:** January 21, 2026
**Status:** ✅ Production Ready

**Key Features:**
- ✅ Authentication & Authorization
- ✅ Dashboard with Charts
- ✅ Product CRUD Operations
- ✅ Sales Transaction System (NEW)
- ✅ Stock In Management (NEW)
- ✅ Supplier Management
- ✅ User Management (Admin)
- ✅ Sales Reports & Analytics
- ✅ Philippine Sample Data

🎉 **Ready to use!** Run `python app.py` and start managing your inventory!
