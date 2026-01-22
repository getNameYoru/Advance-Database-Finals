# Staff Permissions & Features Guide
## Philippine Grocery Inventory System

Last Updated: January 21, 2026

---

## 🔹 STAFF PERMISSIONS

### ✅ What Staff CAN Do

#### 1. **Record Sales / Stock Out** 📉
- **Page:** Record Sale (`/sales_transaction`)
- **Feature:** Complete sales transactions
- **Actions:**
  - Add products to shopping cart
  - Set quantities for each product
  - View real-time cart total
  - Complete sale transaction
  - Automatically decrease stock quantities
  - View transaction confirmation

#### 2. **Stock In** 📦
- **Page:** Stock In (`/stock_in`)
- **Feature:** Add stock when new products arrive
- **Actions:**
  - Select products from inventory
  - Enter quantity to add
  - Add notes (e.g., supplier, invoice number)
  - Automatically increase stock quantities
  - View before/after stock levels
  - Track recent stock-in history

#### 3. **View Inventory** 👁️
- **Page:** Products (`/products`)
- **Feature:** View all product information
- **Actions:**
  - View complete product list
  - See stock quantities
  - Check product details (SKU, price, category, supplier)
  - View expiry dates
  - Search and filter products
  - Add new products
  - Edit existing products

#### 4. **View Alerts** ⚠️
- **Page:** Dashboard (`/dashboard`)
- **Feature:** Monitor inventory health
- **Actions:**
  - View low stock items alert list
  - Check expiring products (within 30 days)
  - See stock level by category
  - Monitor total products count

#### 5. **Generate Reports** 📊
- **Page:** Sales Reports (`/sale_reports`)
- **Feature:** View and export sales data
- **Actions:**
  - View sales transactions table
  - See sales trend chart (30 days)
  - Analyze sales by category
  - Export sales data to CSV
  - Calculate summary statistics

#### 6. **Manage Suppliers** 🚚
- **Page:** Suppliers (`/suppliers`)
- **Feature:** Supplier information management
- **Actions:**
  - View all suppliers
  - Add new suppliers
  - Edit supplier information
  - Delete suppliers
  - Track supplier contact details

---

### ❌ What Staff CANNOT Do

#### 1. **User Management** 🚫
- Cannot access Users page
- Cannot promote/demote users
- Cannot view user list
- Cannot manage roles

#### 2. **Delete Products** 🚫
- Cannot delete products from inventory
- (Only Admin can delete products)

---

## 🔸 ADMIN ADDITIONAL PERMISSIONS

Admins have ALL staff permissions PLUS:

### ✅ Admin-Only Features

#### 1. **User Management** 👥
- **Page:** Users (`/users`)
- **Actions:**
  - View all registered users
  - Promote staff to admin role
  - Demote admin to staff role
  - View role distribution statistics
  - Cannot demote last admin (safety feature)

#### 2. **Delete Products** 🗑️
- **Action:** Delete products from inventory
- **Location:** Products page delete button
- **Note:** Uses `@admin_required` decorator

---

## 📋 NAVIGATION MENU

### Staff View:
```
🏠 Dashboard
📦 Products
💰 Record Sale    ← NEW!
📥 Stock In       ← NEW!
🚚 Suppliers
📊 Sales Reports
```

### Admin View:
```
🏠 Dashboard
📦 Products
💰 Record Sale    ← NEW!
📥 Stock In       ← NEW!
🚚 Suppliers
📊 Sales Reports
⚙️ Users          ← ADMIN ONLY
```

---

## 🔐 AUTHENTICATION & SECURITY

### Session-Based Authentication
- PBKDF2-SHA256 password hashing
- Secure session management
- Automatic session expiry (1 hour)
- Remember me functionality

### Route Protection
- `@login_required` - Both admin and staff
- `@admin_required` - Admin only

### Role Assignment
- Default signup role: **staff**
- Admin can promote staff to admin
- Minimum 1 admin required (cannot demote last admin)

---

## 🚀 NEW STAFF FEATURES IMPLEMENTED

### 1. Sales Transaction System
**File:** `templates/sales_transaction.html`
**Backend:** `models.record_sale()`, `/api/sales/record`

**Features:**
- Shopping cart interface
- Real-time total calculation
- Stock validation before sale
- Automatic stock decrease
- Transaction confirmation modal
- Success/error handling

### 2. Stock In System
**File:** `templates/stock_in.html`
**Backend:** `models.add_stock()`, `/api/stock/add`

**Features:**
- Product selection dropdown
- Quantity input with preview
- Before/after stock display
- Optional transaction notes
- Stock increase confirmation
- Recent activity tracking

---

## 📊 DATABASE OPERATIONS

### Sales Transaction (Stock Out)
```python
# Decreases StockQuantity
models.record_sale(items)
# Updates: Products.StockQuantity -= quantity
```

### Stock In
```python
# Increases StockQuantity
models.add_stock(product_id, quantity, notes)
# Updates: Products.StockQuantity += quantity
```

---

## 🎯 STAFF WORKFLOW

### Daily Operations:

1. **Morning:**
   - Check Dashboard for low stock alerts
   - Review expiring products
   - Plan stock replenishment

2. **Receiving Inventory:**
   - Go to Stock In page
   - Select received products
   - Enter quantities
   - Add supplier/invoice notes
   - Confirm stock additions

3. **Selling Products:**
   - Go to Record Sale page
   - Add products to cart
   - Review quantities and totals
   - Complete sale transaction
   - Stock automatically updated

4. **End of Day:**
   - Generate Sales Reports
   - Export CSV for records
   - Review daily performance
   - Check inventory status

---

## 🛠️ API ENDPOINTS

### Staff-Accessible Endpoints:

| Endpoint | Method | Purpose | Access |
|----------|--------|---------|--------|
| `/stock_in` | GET | Stock In page | Staff & Admin |
| `/sales_transaction` | GET | Record Sale page | Staff & Admin |
| `/api/stock/add` | POST | Add stock | Staff & Admin |
| `/api/sales/record` | POST | Record sale | Staff & Admin |
| `/api/products/add` | POST | Add product | Staff & Admin |
| `/api/products/update` | PUT | Update product | Staff & Admin |
| `/api/products/delete` | DELETE | Delete product | **Admin Only** |

---

## ✅ VERIFICATION CHECKLIST

- [x] Staff can record sales
- [x] Staff can add stock
- [x] Staff can view inventory
- [x] Staff can see alerts
- [x] Staff can generate reports
- [x] Staff can manage suppliers
- [x] Staff cannot access user management
- [x] Staff cannot delete products
- [x] Admin has all staff permissions
- [x] Admin can manage users
- [x] Admin can delete products

---

## 📝 NOTES

- All stock transactions update `Products.UpdatedAt` timestamp
- Stock validation prevents overselling
- Sales transaction is atomic (all or nothing)
- Philippine Peso (₱) currency format used
- Real-time stock level previews
- Bootstrap 5 modals for confirmations

---

## 🎨 UI COMPONENTS

### Color Schemes:
- **Record Sale:** Purple gradient (`#667eea` → `#764ba2`)
- **Stock In:** Green gradient (`#11998e` → `#38ef7d`)
- **Dashboard:** Purple gradient
- **Products:** Standard Bootstrap theme

### Icons:
- Record Sale: 💰 `fa-cash-register`
- Stock In: 📦 `fa-box-open`
- Products: 📦 `fa-box`
- Dashboard: 🏠 `fa-home`

---

**System Status:** ✅ Fully Operational
**Last Modified:** January 21, 2026
**Version:** 2.0 (Staff Features Complete)
