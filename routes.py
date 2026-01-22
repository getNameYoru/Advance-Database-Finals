from flask import render_template, request, redirect, url_for, flash, session, jsonify
from functools import wraps
from datetime import datetime, timedelta
import models
from app import app


# ==================== Authentication Decorators ====================

def login_required(f):
    """
    Decorator to protect routes that require authentication.
    Redirects to login page if user is not logged in.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function


def admin_required(f):
    """
    Decorator to restrict routes to Admin users only.
    Returns 403 error if user is not an admin.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('login'))
        
        if session.get('role') != 'admin':
            flash('Access denied. Admin privileges required.', 'danger')
            return redirect(url_for('dashboard'))
        
        return f(*args, **kwargs)
    return decorated_function


# ==================== Authentication Routes ====================

@app.route('/login', methods=['GET', 'POST'])
def login():
    """
    Login route using Flask Session.
    Authenticates user and creates session.
    """
    # Redirect if already logged in
    if 'user_id' in session:
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        remember = request.form.get('remember')
        
        if not username or not password:
            flash('Please enter both username and password.', 'danger')
            return render_template('login.html')
        
        # Verify credentials
        user = models.User.verify_password(username, password)
        
        if user:
            # Create session
            session['user_id'] = user['user_id']
            session['username'] = user['username']
            session['role'] = user['role']
            session['full_name'] = user['full_name']
            
            # Set session as permanent if remember me is checked
            if remember:
                session.permanent = True
            
            flash(f'Welcome back, {user["username"]}!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password.', 'danger')
    
    return render_template('login.html')


@app.route('/signup', methods=['GET', 'POST'])
def signup():
    """
    Sign up route for new user registration.
    """
    # Redirect if already logged in
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        role = request.form.get('role', 'user')
        full_name = request.form.get('full_name')
        
        # Validation
        if not all([username, email, password, confirm_password, role]):
            flash('Please fill in all required fields.', 'danger')
            return render_template('signup.html')
        
        if password != confirm_password:
            flash('Passwords do not match.', 'danger')
            return render_template('signup.html')
        
        if len(password) < 8:
            flash('Password must be at least 8 characters long.', 'danger')
            return render_template('signup.html')
        
        # Create user
        result = models.User.create_user(username, email, password, role, full_name)
        
        if result['success']:
            flash('Account created successfully! Please log in.', 'success')
            return redirect(url_for('login'))
        else:
            flash(result['message'], 'danger')
    
    return render_template('signup.html')


@app.route('/logout')
@login_required
def logout():
    """
    Logout route - clears Flask session.
    """
    username = session.get('username', 'User')
    session.clear()
    flash(f'Goodbye, {username}! You have been logged out.', 'info')
    return redirect(url_for('login'))


# ==================== Dashboard Route ====================

@app.route('/')
def root():
    """
    Root route - redirects to login if not authenticated, otherwise to dashboard.
    """
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return redirect(url_for('dashboard'))


@app.route('/dashboard')
@login_required
def dashboard():
    """
    Dashboard route - displays main statistics and charts.
    Fetches data using models.get_dashboard_stats() and models.get_expiring_products().
    Renders index.html with data for Chart.js visualization.
    """
    try:
        # Get dashboard statistics
        stats = models.get_dashboard_stats()
        
        # Get low stock items
        low_stock_items = models.get_low_stock_items(limit=10)
        
        # Get expiring products from vw_ExpiringSoon view
        expiring_soon_items = models.get_expiring_products()
        
        return render_template(
            'index.html',
            stats=stats,
            low_stock_items=low_stock_items,
            expiring_soon_items=expiring_soon_items,
            user=session
        )
    except Exception as e:
        flash(f'Error loading dashboard: {str(e)}', 'danger')
        return render_template('index.html', stats={}, low_stock_items=[], expiring_soon_items=[])


# ==================== Products Routes ====================

@app.route('/products')
@login_required
def products():
    """
    Products page - displays all products.
    """
    try:
        all_products = models.get_all_products()
        categories = models.get_all_categories()
        suppliers = models.get_all_suppliers()
        
        return render_template(
            'products.html',
            products=all_products,
            categories=categories,
            suppliers=suppliers,
            today=datetime.now().strftime('%Y-%m-%d')
        )
    except Exception as e:
        flash(f'Error loading products: {str(e)}', 'danger')
        return render_template('products.html', products=[], categories=[], suppliers=[])


# ==================== Sales Reports Route ====================

@app.route('/sale_reports')
@login_required
def sale_reports():
    """
    Sales reports page.
    Calls models.get_sales_report() and renders sale_reports.html.
    """
    try:
        # Get sales report from stored procedure or fallback query
        sales_report = models.get_sales_report()
        
        # Get time-based statistics (today, week, month)
        try:
            sales_stats = models.get_sales_transaction_stats()
        except Exception as stats_error:
            print(f"Error getting stats: {stats_error}")
            sales_stats = {
                'today_sales_count': 0,
                'today_items_sold': 0,
                'today_revenue': 0.0,
                'week_sales_count': 0,
                'week_items_sold': 0,
                'week_revenue': 0.0,
                'month_sales_count': 0,
                'month_items_sold': 0,
                'month_revenue': 0.0
            }
        
        # Calculate summary statistics
        total_sales = sum(item.get('TotalRevenue', 0) for item in sales_report) if sales_report else 0
        total_orders = len(sales_report) if sales_report else 0
        avg_order_value = total_sales / total_orders if total_orders > 0 else 0
        
        # Get best selling item (highest total quantity)
        best_selling_item = None
        if sales_report and len(sales_report) > 0:
            try:
                best_selling_item = max(sales_report, key=lambda x: x.get('TotalQuantity', 0))
            except:
                best_selling_item = None
        
        return render_template(
            'sale_reports.html',
            sales_report=sales_report if sales_report else [],
            total_sales=total_sales,
            total_orders=total_orders,
            avg_order_value=avg_order_value,
            best_selling_item=best_selling_item,
            stats=sales_stats
        )
    except Exception as e:
        print(f'Error loading sales report: {str(e)}')
        import traceback
        traceback.print_exc()
        flash('Error loading sales report. Please try again.', 'danger')
        return render_template(
            'sale_reports.html',
            sales_report=[],
            total_sales=0,
            total_orders=0,
            avg_order_value=0,
            best_selling_item=None,
            stats={
                'today_sales_count': 0,
                'today_items_sold': 0,
                'today_revenue': 0.0,
                'week_sales_count': 0,
                'week_items_sold': 0,
                'week_revenue': 0.0,
                'month_sales_count': 0,
                'month_items_sold': 0,
                'month_revenue': 0.0
            }
        )


# ==================== Suppliers Route ====================

@app.route('/suppliers')
@login_required
def suppliers():
    """
    Suppliers page - displays all suppliers.
    """
    try:
        all_suppliers = models.get_all_suppliers()
        return render_template('suppliers.html', suppliers=all_suppliers)
    except Exception as e:
        flash(f'Error loading suppliers: {str(e)}', 'danger')
        return render_template('suppliers.html', suppliers=[])


# ==================== Stock Management Routes (Staff) ====================

@app.route('/stock_in')
@login_required
def stock_in():
    """
    Stock In page - for staff to add stock when new products arrive.
    """
    try:
        all_products = models.get_all_products()
        return render_template('stock_in.html', products=all_products)
    except Exception as e:
        flash(f'Error loading stock in page: {str(e)}', 'danger')
        return render_template('stock_in.html', products=[])


@app.route('/stock_out')
@login_required
def stock_out():
    """
    Stock Out page - for staff to remove stock for damaged/expired items.
    """
    try:
        all_products = models.get_all_products()
        return render_template('stock_out.html', products=all_products)
    except Exception as e:
        flash(f'Error loading stock out page: {str(e)}', 'danger')
        return render_template('stock_out.html', products=[])


@app.route('/sales_transaction')
@login_required
def sales_transaction():
    """
    Sales Transaction page - for staff to record sales and decrease stock.
    """
    try:
        all_products = models.get_all_products()
        return render_template('sales_transaction.html', products=all_products)
    except Exception as e:
        flash(f'Error loading sales page: {str(e)}', 'danger')
        return render_template('sales_transaction.html', products=[])


@app.route('/api/stock/add', methods=['POST'])
@login_required
def api_add_stock():
    """
    API endpoint to add stock to a product.
    Staff can use this to record incoming inventory.
    """
    try:
        data = request.get_json()
        
        product_id = data.get('product_id')
        quantity = data.get('quantity')
        notes = data.get('notes', '')
        
        if not product_id or not quantity:
            return jsonify({'success': False, 'message': 'Missing required fields'}), 400
        
        if quantity < 1:
            return jsonify({'success': False, 'message': 'Quantity must be at least 1'}), 400
        
        user_id = session.get('user_id')
        result = models.add_stock(product_id, quantity, notes, user_id)
        
        if result['success']:
            return jsonify(result), 200
        else:
            return jsonify(result), 400
            
    except Exception as e:
        return jsonify({'success': False, 'message': f'Error: {str(e)}'}), 500


@app.route('/api/stock/remove', methods=['POST'])
@login_required
def api_remove_stock():
    """
    API endpoint to remove stock from a product.
    Staff can use this to record damaged, expired, or wasted items.
    """
    try:
        data = request.get_json()
        
        product_id = data.get('product_id')
        quantity = data.get('quantity')
        reason = data.get('reason', '')
        notes = data.get('notes', '')
        
        if not product_id or not quantity:
            return jsonify({'success': False, 'message': 'Missing required fields'}), 400
        
        if quantity < 1:
            return jsonify({'success': False, 'message': 'Quantity must be at least 1'}), 400
        
        if not reason:
            return jsonify({'success': False, 'message': 'Reason is required'}), 400
        
        user_id = session.get('user_id')
        result = models.remove_stock(product_id, quantity, reason, notes, user_id)
        
        if result['success']:
            return jsonify(result), 200
        else:
            return jsonify(result), 400
            
    except Exception as e:
        return jsonify({'success': False, 'message': f'Error: {str(e)}'}), 500


@app.route('/api/sales/record', methods=['POST'])
@login_required
def api_record_sale():
    """
    API endpoint to record a sale and decrease stock.
    Staff can use this to process customer purchases.
    """
    try:
        data = request.get_json()
        items = data.get('items', [])
        
        if not items:
            return jsonify({'success': False, 'message': 'No items in cart'}), 400
        
        # Pass user_id from session to record_sale
        user_id = session.get('user_id')
        result = models.record_sale(items, user_id)
        
        if result['success']:
            return jsonify(result), 200
        else:
            return jsonify(result), 400
            
    except Exception as e:
        return jsonify({'success': False, 'message': f'Error: {str(e)}'}), 500


@app.route('/api/stock/transactions')
@login_required
def api_stock_transactions():
    """
    API endpoint to get stock transaction history.
    """
    try:
        transaction_type = request.args.get('type')  # 'Stock In', 'Stock Out', or None for all
        limit = request.args.get('limit', 50, type=int)
        
        transactions = models.get_stock_transactions(limit, transaction_type)
        return jsonify({'success': True, 'transactions': transactions}), 200
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'Error: {str(e)}'}), 500


# ==================== Supplier API Routes ====================

@app.route('/api/suppliers/add', methods=['POST'])
@admin_required
def api_add_supplier():
    """API endpoint to add a new supplier. Admin only."""
    try:
        data = request.get_json()
        
        # Validate required fields
        required_fields = ['supplier_name', 'contact_person', 'email', 'phone']
        for field in required_fields:
            if not data.get(field):
                return jsonify({'success': False, 'message': f'Missing required field: {field}'}), 400
        
        result = models.add_supplier(
            data['supplier_name'],
            data['contact_person'],
            data['email'],
            data['phone']
        )
        
        return jsonify(result)
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@app.route('/api/suppliers/update/<int:supplier_id>', methods=['PUT'])
@admin_required
def api_update_supplier(supplier_id):
    """API endpoint to update a supplier. Admin only."""
    try:
        data = request.get_json()
        
        # Validate required fields
        required_fields = ['supplier_name', 'contact_person', 'email', 'phone']
        for field in required_fields:
            if not data.get(field):
                return jsonify({'success': False, 'message': f'Missing required field: {field}'}), 400
        
        result = models.update_supplier(
            supplier_id,
            data['supplier_name'],
            data['contact_person'],
            data['email'],
            data['phone']
        )
        
        return jsonify(result)
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@app.route('/api/suppliers/delete/<int:supplier_id>', methods=['DELETE'])
@admin_required
def api_delete_supplier(supplier_id):
    """API endpoint to delete a supplier. Admin only."""
    try:
        result = models.delete_supplier(supplier_id)
        return jsonify(result)
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


# ==================== API Routes ====================

@app.route('/api/dashboard')
@login_required
def api_dashboard():
    """
    API endpoint for dashboard data.
    Returns JSON data for Chart.js.
    """
    try:
        stats = models.get_dashboard_stats()
        return jsonify(stats), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/products/add', methods=['POST'])
@login_required
def api_add_product():
    """
    API endpoint to add a new product.
    """
    try:
        data = request.get_json()
        
        result = models.add_product(
            sku=data.get('sku'),
            name=data.get('name'),
            category_id=int(data.get('category_id')),
            price=float(data.get('price')),
            stock_quantity=int(data.get('stock')),
            reorder_level=int(data.get('reorder_level')),
            supplier_id=int(data.get('supplier_id')),
            expiry_date=data.get('expiry_date') if data.get('expiry_date') else None
        )
        
        if result['success']:
            return jsonify(result), 200
        else:
            return jsonify(result), 400
            
    except Exception as e:
        return jsonify({'success': False, 'message': f'Error: {str(e)}'}), 500


@app.route('/api/products/delete/<int:product_id>', methods=['DELETE'])
@admin_required
def api_delete_product(product_id):
    """
    API endpoint to delete a product.
    Restricted to Admin role only using @admin_required decorator.
    """
    try:
        result = models.delete_product(product_id)
        
        if result['success']:
            return jsonify(result), 200
        else:
            return jsonify(result), 400
            
    except Exception as e:
        return jsonify({'success': False, 'message': f'Error: {str(e)}'}), 500


@app.route('/api/products/update/<int:product_id>', methods=['PUT'])
@login_required
def api_update_product(product_id):
    """
    API endpoint to update a product.
    """
    try:
        data = request.get_json()
        
        # Map frontend field names to database column names
        field_mapping = {
            'name': 'ProductName',
            'price': 'UnitPrice',
            'sku': 'SKU',
            'category_id': 'CategoryID',
            'stock': 'StockQuantity',
            'reorder_level': 'ReorderLevel',
            'supplier_id': 'SupplierID',
            'expiry_date': 'ExpiryDate'
        }
        
        # Convert field names and filter out None values
        update_data = {}
        for frontend_key, db_key in field_mapping.items():
            if frontend_key in data and data[frontend_key] is not None:
                update_data[db_key] = data[frontend_key]
        
        result = models.update_product(product_id, **update_data)
        
        if result['success']:
            return jsonify(result), 200
        else:
            return jsonify(result), 400
            
    except Exception as e:
        return jsonify({'success': False, 'message': f'Error: {str(e)}'}), 500


@app.route('/api/reports/sales-trend')
@login_required
def api_sales_trend():
    """
    API endpoint for sales trend data.
    Returns daily revenue for Chart.js line graph.
    """
    try:
        days = request.args.get('days', 30, type=int)
        trend_data = models.get_sales_trend(days)
        return jsonify(trend_data), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/reports/sales-by-category')
@login_required
def api_sales_by_category():
    """
    API endpoint for sales by category.
    Returns category sales for Chart.js pie/doughnut chart.
    """
    try:
        category_data = models.get_sales_by_category()
        return jsonify(category_data), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/orders/stats/today')
@login_required
def api_orders_stats_today():
    """
    API endpoint for today's order statistics.
    """
    try:
        conn = models.get_db_connection()
        cursor = conn.cursor()
        
        # Total sales today
        cursor.execute("""
            SELECT ISNULL(SUM(TotalAmount), 0)
            FROM Orders
            WHERE CAST(OrderDate AS DATE) = CAST(GETDATE() AS DATE)
                AND Status = 'Completed'
        """)
        total_sales = float(cursor.fetchone()[0])
        
        # Total orders today
        cursor.execute("""
            SELECT COUNT(*)
            FROM Orders
            WHERE CAST(OrderDate AS DATE) = CAST(GETDATE() AS DATE)
        """)
        total_orders = cursor.fetchone()[0]
        
        cursor.close()
        conn.close()
        
        return jsonify({
            'total_sales': total_sales,
            'total_orders': total_orders
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ==================== User Management Routes (Admin Only) ====================

@app.route('/users')
@admin_required
def users():
    """
    User management page - Admin only.
    Display all users and allow role management.
    """
    try:
        all_users = models.get_all_users()
        return render_template('users.html', users=all_users)
    except Exception as e:
        flash(f'Error loading users: {str(e)}', 'danger')
        return render_template('users.html', users=[])


@app.route('/api/users/promote/<int:user_id>', methods=['POST'])
@admin_required
def promote_user(user_id):
    """
    API endpoint to promote a staff user to admin.
    Admin only.
    """
    try:
        result = models.promote_user_to_admin(user_id)
        
        if result['success']:
            return jsonify(result), 200
        else:
            return jsonify(result), 400
            
    except Exception as e:
        return jsonify({'success': False, 'message': f'Error: {str(e)}'}), 500


@app.route('/api/users/demote/<int:user_id>', methods=['POST'])
@admin_required
def demote_user(user_id):
    """
    API endpoint to demote an admin user to staff.
    Admin only. Cannot demote the last admin.
    """
    try:
        # Prevent admin from demoting themselves
        if session.get('user_id') == user_id:
            return jsonify({
                'success': False, 
                'message': 'You cannot demote yourself. Ask another admin to do it.'
            }), 400
        
        result = models.demote_admin_to_staff(user_id)
        
        if result['success']:
            return jsonify(result), 200
        else:
            return jsonify(result), 400
            
    except Exception as e:
        return jsonify({'success': False, 'message': f'Error: {str(e)}'}), 500


# ==================== Error Handlers ====================

@app.errorhandler(404)
def not_found(e):
    """Handle 404 errors."""
    return render_template('404.html'), 404


@app.errorhandler(403)
def forbidden(e):
    """Handle 403 errors."""
    flash('Access denied. You do not have permission to access this resource.', 'danger')
    return redirect(url_for('dashboard'))


@app.errorhandler(500)
def internal_error(e):
    """Handle 500 errors."""
    flash('An internal error occurred. Please try again later.', 'danger')
    return redirect(url_for('dashboard'))


# ==================== Context Processors ====================

@app.context_processor
def inject_user():
    """
    Make user session data available to all templates.
    """
    return dict(
        current_user=session,
        is_authenticated='user_id' in session,
        is_admin=session.get('role') == 'admin'
    )
