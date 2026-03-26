from flask import Flask, render_template_string, request, redirect, url_for, session, flash
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
import random
import os
from datetime import datetime, timedelta

app = Flask(__name__)
app.secret_key = "tk_worldwide_secret_2026"

CUSTOMER_CARE_NUMBER = "+2348036454804"

def get_db():
    db = sqlite3.connect('tk_worldwide.db')
    db.row_factory = sqlite3.Row
    return db

def init_db():
    db = get_db()
    db.executescript('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            is_admin INTEGER DEFAULT 0,
            email_verified INTEGER DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            designer TEXT NOT NULL,
            price REAL NOT NULL,
            category TEXT NOT NULL,
            sizes TEXT NOT NULL,
            colors TEXT NOT NULL,
            stock INTEGER NOT NULL,
            description TEXT,
            image_url TEXT
        );
        CREATE TABLE IF NOT EXISTS cart (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            product_id INTEGER,
            quantity INTEGER DEFAULT 1,
            UNIQUE(user_id, product_id)
        );
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            total REAL,
            status TEXT DEFAULT 'Processing',
            tracking_number TEXT,
            estimated_delivery TEXT,
            date TEXT DEFAULT CURRENT_TIMESTAMP,
            address TEXT
        );
        CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER,
            product_id INTEGER,
            quantity INTEGER,
            price REAL
        );
        CREATE TABLE IF NOT EXISTS reviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER,
            user_id INTEGER,
            rating INTEGER CHECK(rating >= 1 AND rating <= 5),
            comment TEXT,
            date TEXT DEFAULT CURRENT_TIMESTAMP
        );
    ''')
    db.commit()

    # Admin account
    if not db.execute("SELECT 1 FROM users WHERE username = 'atilola'").fetchone():
        db.execute("INSERT INTO users (username, email, password, is_admin, email_verified) VALUES (?, ?, ?, 1, 1)",
                   ('atilola', 'atilola@example.com', generate_password_hash('admin123')))
        db.commit()

    # Sample products
    if not db.execute("SELECT COUNT(*) FROM products").fetchone()[0]:
        samples = [
            ("Adire Silk Maxi Gown", "Tosin Fashola", 45000, "Women", "S,M,L,XL", "Indigo,Coral,Gold", 15, "Elegant hand-dyed adire silk with modern tailoring.", "https://images.unsplash.com/photo-1595777457583-95e059d581b8?w=800"),
            ("Beaded Lace Boubou", "Lisa Folawiyo", 65000, "Women", "M,L", "Teal,Magenta", 10, "Luxurious beaded lace boubou perfect for special occasions.", "https://images.unsplash.com/photo-1594633313593-bab3825d0caf?w=800"),
            ("Luxury Senator Set", "Mai Atafo", 85000, "Men", "M,L,XL", "Navy,Gold", 8, "Modern senator wear with exquisite embroidery.", "https://images.unsplash.com/photo-1507679799987-c73779587ccf?w=800"),
            ("Grand Agbada", "Onalaja", 95000, "Men", "L,XL,XXL", "Black,Burgundy", 6, "Premium embroidered agbada for traditional events.", "https://images.unsplash.com/photo-1593032465175-d529cb1e790e?w=800"),
            ("Premium Adire Fabric (6 yards)", "Traditional Weavers", 12000, "Materials", "One Size", "Indigo,White", 50, "Authentic hand-dyed adire fabric from Abeokuta.", "https://images.unsplash.com/photo-1558171813-4c088753af8f?w=800"),
            ("Mini Ankara Gown", "Vivelle Kids", 8500, "Kids", "2-12 years", "Pink,Yellow", 20, "Cute Ankara gown for young fashionistas.", "https://images.unsplash.com/photo-1519238263530-99bdd11df2ea?w=800"),
            ("Aso-Oke Bridal Set", "Deola Sagoe", 125000, "Women", "S,M,L", "Gold,Cream", 5, "Luxurious traditional bridal aso-oke with beadwork.", "https://images.unsplash.com/photo-1594552072238-b8a33785b261?w=800"),
            ("Modern Danshiki", "Orange Culture", 35000, "Men", "S,M,L,XL", "White,Black,Red", 12, "Contemporary danshiki with African print accents.", "https://images.unsplash.com/photo-1596755094514-f87e34085b2c?w=800"),
        ]
        for p in samples:
            db.execute("""INSERT INTO products 
                          (name, designer, price, category, sizes, colors, stock, description, image_url) 
                          VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""", p)
        db.commit()

init_db()

def get_current_user():
    if 'user_id' in session:
        return get_db().execute("SELECT * FROM users WHERE id = ?", (session['user_id'],)).fetchone()
    return None

def get_fashion_advice(query):
    query_lower = query.lower()
    if any(word in query_lower for word in ["wedding", "party", "occasion", "event"]):
        return "For a stunning occasion look, bold colors and luxurious fabrics like Adire or Lace are perfect. Consider our Beaded Lace Boubou or Grand Agbada!"
    elif any(word in query_lower for word in ["work", "office", "professional", "business"]):
        return "For professional settings, our Senator sets and modern Danshiki styles offer sophistication while maintaining cultural elegance."
    elif any(word in query_lower for word in ["casual", "everyday", "simple"]):
        return "For casual wear, try our Adire fabrics made into simple gowns or shirts. They're comfortable and stylish!"
    elif any(word in query_lower for word in ["kids", "children", "child"]):
        return "We have beautiful Mini Ankara Gowns for kids that are both comfortable and culturally vibrant!"
    elif any(word in query_lower for word in ["fabric", "material", "cloth"]):
        return "Our Premium Adire Fabric (6 yards) is perfect for custom designs. Hand-dyed by traditional weavers from Abeokuta!"
    return "Think about the occasion and your favorite colors. Popular picks include Senator sets, Ankara styles, and Adire fabrics. How can I help you choose?"

# ====================== HOME ======================
@app.route('/')
def home():
    db = get_db()
    products = db.execute("SELECT * FROM products ORDER BY id DESC").fetchall()
    return render_template_string(HTML_TEMPLATE, page='home', products=products, user=get_current_user())

# ====================== AUTH ======================
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        if not username or not email or not password:
            flash("All fields are required.", "danger")
            return render_template_string(HTML_TEMPLATE, page='register')
        db = get_db()
        try:
            db.execute("INSERT INTO users (username, email, password, email_verified) VALUES (?, ?, ?, 0)",
                       (username, email, generate_password_hash(password)))
            db.commit()
            flash("Registration successful! Please verify your email (demo: click the link in your email or visit /verify-email/1).", "success")
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash("Username or email already exists.", "danger")
    return render_template_string(HTML_TEMPLATE, page='register')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        db = get_db()
        user = db.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        if user and check_password_hash(user['password'], password):
            if user['email_verified'] == 0:
                flash("Please verify your email first.", "warning")
            else:
                session['user_id'] = user['id']
                session['is_admin'] = bool(user['is_admin'])
                flash("Login successful!", "success")
                return redirect(url_for('home'))
        flash("Invalid username or password.", "danger")
    return render_template_string(HTML_TEMPLATE, page='login')

@app.route('/verify-email/<int:user_id>')
def verify_email(user_id):
    db = get_db()
    db.execute("UPDATE users SET email_verified = 1 WHERE id = ?", (user_id,))
    db.commit()
    flash("Email verified successfully! You can now log in.", "success")
    return redirect(url_for('login'))

@app.route('/logout')
def logout():
    session.clear()
    flash("Logged out successfully.", "success")
    return redirect(url_for('home'))

# ====================== CART ======================
@app.route('/add_to_cart/<int:product_id>', methods=['POST'])
def add_to_cart(product_id):
    if 'user_id' not in session:
        flash("Please login to add to cart.", "danger")
        return redirect(url_for('login'))
    quantity = int(request.form.get('quantity', 1))
    db = get_db()
    existing = db.execute("SELECT * FROM cart WHERE user_id = ? AND product_id = ?", 
                         (session['user_id'], product_id)).fetchone()
    if existing:
        db.execute("UPDATE cart SET quantity = quantity + ? WHERE id = ?", 
                  (quantity, existing['id']))
    else:
        db.execute("INSERT INTO cart (user_id, product_id, quantity) VALUES (?, ?, ?)",
                  (session['user_id'], product_id, quantity))
    db.commit()
    flash("Added to cart!", "success")
    return redirect(url_for('view_cart'))

@app.route('/cart')
def view_cart():
    if 'user_id' not in session:
        flash("Please login to view cart.", "danger")
        return redirect(url_for('login'))
    db = get_db()
    items = db.execute('''SELECT c.id as cart_id, p.*, c.quantity 
                          FROM cart c JOIN products p ON c.product_id = p.id 
                          WHERE c.user_id = ?''', (session['user_id'],)).fetchall()
    total = sum(float(item['price']) * item['quantity'] for item in items)
    return render_template_string(HTML_TEMPLATE, page='cart', cart_items=items, total=total, user=get_current_user())

@app.route('/remove_from_cart/<int:cart_id>')
def remove_from_cart(cart_id):
    if 'user_id' in session:
        db = get_db()
        db.execute("DELETE FROM cart WHERE id = ? AND user_id = ?", (cart_id, session['user_id']))
        db.commit()
        flash("Item removed from cart.", "success")
    return redirect(url_for('view_cart'))

# ====================== PAYMENT + ORDER MANAGEMENT ======================
@app.route('/checkout', methods=['POST'])
def checkout():
    if 'user_id' not in session:
        flash("Please login to checkout.", "danger")
        return redirect(url_for('login'))
    db = get_db()
    items = db.execute('''SELECT p.id, p.name, p.price, c.quantity, p.stock
                          FROM cart c JOIN products p ON c.product_id = p.id 
                          WHERE c.user_id = ?''', (session['user_id'],)).fetchall()
    if not items:
        flash("Your cart is empty.", "danger")
        return redirect(url_for('view_cart'))
    
    total = sum(float(item['price']) * item['quantity'] for item in items)
    
    # Check stock availability
    for item in items:
        if item['quantity'] > item['stock']:
            flash(f"Sorry, only {item['stock']} units of {item['name']} available.", "danger")
            return redirect(url_for('view_cart'))
    
    tracking = f"TK{random.randint(100000,999999)}"
    estimated = (datetime.now() + timedelta(days=5)).strftime("%Y-%m-%d")
    
    db.execute("INSERT INTO orders (user_id, total, status, tracking_number, estimated_delivery, address) VALUES (?, ?, 'Processing', ?, ?, 'Lagos, Nigeria')",
               (session['user_id'], total, tracking, estimated))
    order_id = db.execute("SELECT last_insert_rowid()").fetchone()[0]
    
    for item in items:
        db.execute("INSERT INTO order_items (order_id, product_id, quantity, price) VALUES (?, ?, ?, ?)",
                   (order_id, item['id'], item['quantity'], item['price']))
        # Update stock
        db.execute("UPDATE products SET stock = stock - ? WHERE id = ?", 
                  (item['quantity'], item['id']))
    
    db.execute("DELETE FROM cart WHERE user_id = ?", (session['user_id'],))
    db.commit()
    
    flash(f"Order #{order_id} placed successfully! Tracking: {tracking}. Confirmation email sent.", "success")
    return redirect(url_for('orders'))

@app.route('/orders')
def orders():
    if 'user_id' not in session:
        flash("Please login to view orders.", "danger")
        return redirect(url_for('login'))
    db = get_db()
    user_orders = db.execute('''
        SELECT o.*, GROUP_CONCAT(p.name, ', ') as items 
        FROM orders o 
        LEFT JOIN order_items oi ON o.id = oi.order_id 
        LEFT JOIN products p ON oi.product_id = p.id 
        WHERE o.user_id = ? GROUP BY o.id ORDER BY o.date DESC
    ''', (session['user_id'],)).fetchall()
    return render_template_string(HTML_TEMPLATE, page='orders', orders=user_orders, user=get_current_user())

# ====================== ADMIN FULL CONTROL ======================
@app.route('/admin')
def admin_panel():
    if not session.get('is_admin'):
        flash("Admin access only!", "danger")
        return redirect(url_for('home'))
    db = get_db()
    products = db.execute("SELECT * FROM products").fetchall()
    users_list = db.execute("SELECT * FROM users").fetchall()
    orders_list = db.execute('''SELECT o.*, u.username FROM orders o JOIN users u ON o.user_id = u.id ORDER BY o.date DESC''').fetchall()
    return render_template_string(HTML_TEMPLATE, page='admin', products=products, users=users_list, orders=orders_list, user=get_current_user())

@app.route('/admin/add_product', methods=['POST'])
def admin_add_product():
    if not session.get('is_admin'):
        return redirect(url_for('home'))
    db = get_db()
    db.execute("""INSERT INTO products (name, designer, price, category, sizes, colors, stock, description, image_url) 
                  VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
               (request.form['name'], request.form['designer'], float(request.form['price']),
                request.form['category'], request.form['sizes'], request.form['colors'],
                int(request.form['stock']), request.form['description'], request.form['image_url']))
    db.commit()
    flash("Product added successfully!", "success")
    return redirect(url_for('admin_panel'))

@app.route('/admin/delete_product/<int:product_id>')
def admin_delete_product(product_id):
    if not session.get('is_admin'):
        return redirect(url_for('home'))
    db = get_db()
    db.execute("DELETE FROM products WHERE id = ?", (product_id,))
    db.commit()
    flash("Product deleted!", "success")
    return redirect(url_for('admin_panel'))

@app.route('/admin/update_order/<int:order_id>', methods=['POST'])
def admin_update_order(order_id):
    if not session.get('is_admin'):
        return redirect(url_for('home'))
    status = request.form.get('status')
    db = get_db()
    db.execute("UPDATE orders SET status = ? WHERE id = ?", (status, order_id))
    db.commit()
    flash(f"Order #{order_id} updated to {status}", "success")
    return redirect(url_for('admin_panel'))

# ====================== CUSTOMER CARE ======================
@app.route('/customer-care', methods=['GET', 'POST'])
def customer_care():
    chat_messages = session.get('chat_messages', [])
    email_message = None
    if request.method == 'POST':
        if 'chat_message' in request.form:
            msg = request.form['chat_message'].strip()
            if msg:
                chat_messages.append({"sender": "user", "text": msg})
                # Simple bot responses
                reply = "Thank you for contacting us. Our support team will respond within 24 hours."
                if "order" in msg.lower():
                    reply = "You can check your order status in the 'My Orders' section. Need help finding it?"
                elif "return" in msg.lower() or "refund" in msg.lower():
                    reply = "We accept returns within 14 days of delivery. Please check your order details to initiate a return."
                elif "size" in msg.lower():
                    reply = "Each product page has a size guide. For custom sizing, please contact us directly at " + CUSTOMER_CARE_NUMBER
                elif "shipping" in msg.lower() or "delivery" in msg.lower():
                    reply = "We deliver nationwide within 3-5 business days. International shipping available on request."
                chat_messages.append({"sender": "bot", "text": reply})
                session['chat_messages'] = chat_messages
        elif 'email' in request.form:
            email_message = "Your email has been sent to our support team. We'll get back to you soon!"
    return render_template_string(HTML_TEMPLATE, page='customer_care', chat_messages=chat_messages, email_message=email_message, customer_care_number=CUSTOMER_CARE_NUMBER, user=get_current_user())

# ====================== AI STYLIST ======================
@app.route('/ai-stylist', methods=['GET', 'POST'])
def ai_stylist():
    response = None
    user_query = ""
    if request.method == 'POST':
        user_query = request.form.get('query', '').strip()
        if user_query:
            response = get_fashion_advice(user_query)
    return render_template_string(HTML_TEMPLATE, page='ai_stylist', ai_response=response, user_query=user_query, user=get_current_user())

# ====================== PRODUCT DETAIL ======================
@app.route('/product/<int:product_id>', methods=['GET', 'POST'])
def product_detail(product_id):
    db = get_db()
    product = db.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    if not product:
        flash("Product not found", "danger")
        return redirect(url_for('home'))

    if request.method == 'POST' and 'user_id' in session:
        rating = int(request.form.get('rating', 5))
        comment = request.form.get('comment', '')
        # Check if user already reviewed
        existing = db.execute("SELECT * FROM reviews WHERE product_id = ? AND user_id = ?", 
                             (product_id, session['user_id'])).fetchone()
        if existing:
            flash("You have already reviewed this product.", "warning")
        else:
            db.execute("INSERT INTO reviews (product_id, user_id, rating, comment) VALUES (?,?,?,?)",
                       (product_id, session['user_id'], rating, comment))
            db.commit()
            flash("Thank you for your review!", "success")
        return redirect(url_for('product_detail', product_id=product_id))

    reviews = db.execute('''SELECT r.*, u.username FROM reviews r 
                            JOIN users u ON r.user_id = u.id 
                            WHERE r.product_id = ? ORDER BY r.date DESC''', (product_id,)).fetchall()
    avg_rating = db.execute("SELECT AVG(rating) FROM reviews WHERE product_id = ?", (product_id,)).fetchone()[0] or 0
    avg_rating = round(float(avg_rating), 1)

    return render_template_string(HTML_TEMPLATE, page='product_detail', product=product, reviews=reviews, avg_rating=avg_rating, user=get_current_user())

# ====================== PROFILE ======================
@app.route('/profile', methods=['GET', 'POST'])
def profile():
    if 'user_id' not in session:
        flash("Please login first.", "danger")
        return redirect(url_for('login'))
    db = get_db()
    user = db.execute("SELECT * FROM users WHERE id = ?", (session['user_id'],)).fetchone()
    if request.method == 'POST':
        new_username = request.form.get('username', user['username'])
        new_email = request.form.get('email', user['email'])
        new_password = request.form.get('new_password')
        try:
            db.execute("UPDATE users SET username = ?, email = ? WHERE id = ?", 
                       (new_username, new_email, session['user_id']))
            if new_password:
                db.execute("UPDATE users SET password = ? WHERE id = ?", 
                           (generate_password_hash(new_password), session['user_id']))
            db.commit()
            flash("Profile updated successfully!", "success")
        except sqlite3.IntegrityError:
            flash("Username or email already taken.", "danger")
    return render_template_string(HTML_TEMPLATE, page='profile', user=user)

# ====================== HTML TEMPLATE (Complete) ======================
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>TK Worldwide Clothing • Global Style, Timeless Fashion</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.1/css/all.min.css" rel="stylesheet">
    <link href="https://fonts.googleapis.com/css2?family=Playfair+Display:wght@400;700&family=Inter:wght@300;400;600&display=swap" rel="stylesheet">
    <style>
        :root { 
            --bg: #0a0a0a; 
            --card: #1a1a1a; 
            --gold: #d4af77; 
            --gold-hover: #c4a065;
        }
        body { 
            background: var(--bg); 
            color: #f0f0f0; 
            font-family: 'Inter', sans-serif;
        }
        h1, h2, h3, h4, h5, .navbar-brand {
            font-family: 'Playfair Display', serif;
        }
        .navbar { 
            background: rgba(10,10,10,0.95) !important; 
            backdrop-filter: blur(10px);
            border-bottom: 1px solid rgba(212,175,119,0.2);
        }
        .navbar-brand {
            color: var(--gold) !important;
            font-size: 1.5rem;
            font-weight: 700;
        }
        .nav-link {
            color: #f0f0f0 !important;
            transition: color 0.3s;
        }
        .nav-link:hover {
            color: var(--gold) !important;
        }
        .product-card { 
            background: var(--card); 
            transition: all 0.3s ease;
            border: 1px solid rgba(255,255,255,0.05);
        }
        .product-card:hover { 
            transform: translateY(-10px); 
            box-shadow: 0 20px 40px rgba(212,175,119,0.1);
            border-color: rgba(212,175,119,0.3);
        }
        .btn-gold { 
            background: var(--gold); 
            color: #0a0a0a; 
            font-weight: 600;
            border: none;
            transition: all 0.3s;
        }
        .btn-gold:hover {
            background: var(--gold-hover);
            transform: translateY(-2px);
            box-shadow: 0 5px 15px rgba(212,175,119,0.3);
        }
        .btn-outline-gold {
            border: 2px solid var(--gold);
            color: var(--gold);
            background: transparent;
            transition: all 0.3s;
        }
        .btn-outline-gold:hover {
            background: var(--gold);
            color: #0a0a0a;
        }
        .chat-box { 
            height: 320px; 
            overflow-y: auto; 
            background: #1a1a1a; 
            padding: 15px; 
            border-radius: 10px;
            border: 1px solid rgba(255,255,255,0.1);
        }
        .chat-message {
            margin-bottom: 10px;
            padding: 10px 15px;
            border-radius: 15px;
            max-width: 80%;
        }
        .chat-message.user {
            background: var(--gold);
            color: #0a0a0a;
            margin-left: auto;
            text-align: right;
        }
        .chat-message.bot {
            background: #2a2a2a;
            color: #f0f0f0;
        }
        .hero-section {
            background: linear-gradient(135deg, rgba(10,10,10,0.9), rgba(26,26,26,0.9)), url('https://images.unsplash.com/photo-1558171813-4c088753af8f?w=1600');
            background-size: cover;
            background-position: center;
            padding: 120px 0 80px;
            margin-top: -20px;
        }
        .form-control, .form-select {
            background: #1a1a1a !important;
            border: 1px solid rgba(255,255,255,0.1);
            color: #f0f0f0 !important;
        }
        .form-control:focus, .form-select:focus {
            background: #1a1a1a !important;
            border-color: var(--gold);
            box-shadow: 0 0 0 0.2rem rgba(212,175,119,0.25);
            color: #f0f0f0 !important;
        }
        .badge-gold {
            background: var(--gold);
            color: #0a0a0a;
        }
        .text-gold {
            color: var(--gold);
        }
        .border-gold {
            border-color: var(--gold) !important;
        }
        .table-dark {
            background: #1a1a1a;
        }
        .table-dark th {
            border-color: rgba(212,175,119,0.3);
            color: var(--gold);
        }
        .alert {
            border: none;
        }
        .alert-success {
            background: rgba(40,167,69,0.2);
            color: #28a745;
        }
        .alert-danger {
            background: rgba(220,53,69,0.2);
            color: #dc3545;
        }
        .alert-warning {
            background: rgba(255,193,7,0.2);
            color: #ffc107;
        }
        .rating-stars {
            color: var(--gold);
        }
        .review-card {
            background: #1a1a1a;
            border-left: 3px solid var(--gold);
            padding: 15px;
            margin-bottom: 15px;
        }
    </style>
</head>
<body>

<nav class="navbar navbar-expand-lg navbar-dark fixed-top">
    <div class="container">
        <a class="navbar-brand" href="/">TK Worldwide Clothing</a>
        <button class="navbar-toggler" type="button" data-bs-toggle="collapse" data-bs-target="#navbarNav">
            <span class="navbar-toggler-icon"></span>
        </button>
        <div class="collapse navbar-collapse" id="navbarNav">
            <ul class="navbar-nav me-auto">
                <li class="nav-item"><a class="nav-link" href="/"><i class="fas fa-home me-1"></i> Home</a></li>
                <li class="nav-item"><a class="nav-link" href="/ai-stylist"><i class="fas fa-magic me-1"></i> AI Stylist</a></li>
                <li class="nav-item"><a class="nav-link" href="/customer-care"><i class="fas fa-headset me-1"></i> Support</a></li>
                <li class="nav-item"><a class="nav-link" href="/cart"><i class="fas fa-shopping-cart me-1"></i> Cart</a></li>
                <li class="nav-item"><a class="nav-link" href="/orders"><i class="fas fa-box me-1"></i> My Orders</a></li>
            </ul>
            <div class="d-flex align-items-center">
                {% if user and user['is_admin'] %}
                <a href="/admin" class="btn btn-warning me-2"><i class="fas fa-cog"></i> Admin</a>
                {% endif %}
                {% if user %}
                <a href="/profile" class="btn btn-outline-light me-2"><i class="fas fa-user"></i> {{ user['username'] }}</a>
                <a href="/logout" class="btn btn-outline-danger"><i class="fas fa-sign-out-alt"></i> Logout</a>
                {% else %}
                <a href="/login" class="btn btn-outline-light me-2">Login</a>
                <a href="/register" class="btn btn-gold">Register</a>
                {% endif %}
            </div>
        </div>
    </div>
</nav>

<div class="container mt-5 pt-4">
    {% with messages = get_flashed_messages(with_categories=true) %}
        {% if messages %}
            {% for cat, msg in messages %}
            <div class="alert alert-{{ 'success' if cat=='success' else 'danger' if cat=='danger' else 'warning' }} alert-dismissible fade show mt-3">
                {{ msg }}
                <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
            </div>
            {% endfor %}
        {% endif %}
    {% endwith %}

    {% if page == 'home' %}
    <div class="hero-section text-center mb-5 rounded">
        <h1 class="display-4 mb-3" style="color:var(--gold);">Global Style, Timeless Fashion</h1>
        <p class="lead mb-4">Discover authentic Nigerian fashion crafted by world-renowned designers</p>
        <a href="#collection" class="btn btn-gold btn-lg px-5">Shop Now</a>
    </div>
    
    <h2 id="collection" class="text-center mb-5" style="color:var(--gold);">
        <i class="fas fa-gem me-2"></i>Featured Collection
    </h2>
    <div class="row g-4 mb-5">
        {% for p in products %}
        <div class="col-md-6 col-lg-3">
            <div class="product-card card h-100">
                <div style="height:300px; overflow:hidden;">
                    <img src="{{ p['image_url'] }}" class="card-img-top" style="height:100%; width:100%; object-fit:cover; transition:transform 0.3s;" onmouseover="this.style.transform='scale(1.05)'" onmouseout="this.style.transform='scale(1)'">
                </div>
                <div class="card-body d-flex flex-column">
                    <span class="badge bg-secondary mb-2" style="width:fit-content;">{{ p['category'] }}</span>
                    <h5 class="card-title">{{ p['name'] }}</h5>
                    <p class="text-muted mb-1"><i class="fas fa-user-tie me-1"></i> {{ p['designer'] }}</p>
                    <p class="fw-bold fs-5 mt-auto" style="color:var(--gold);">₦{{ "{:,.0f}".format(p['price']) }}</p>
                    <a href="/product/{{ p['id'] }}" class="btn btn-outline-gold w-100">View Details</a>
                </div>
            </div>
        </div>
        {% endfor %}
    </div>
    
    <div class="row text-center py-5 my-5 border-top border-bottom border-gold">
        <div class="col-md-4 mb-4">
            <i class="fas fa-shipping-fast fa-3x mb-3" style="color:var(--gold);"></i>
            <h4>Fast Delivery</h4>
            <p class="text-muted">3-5 business days nationwide</p>
        </div>
        <div class="col-md-4 mb-4">
            <i class="fas fa-shield-alt fa-3x mb-3" style="color:var(--gold);"></i>
            <h4>Secure Payment</h4>
            <p class="text-muted">100% secure checkout</p>
        </div>
        <div class="col-md-4 mb-4">
            <i class="fas fa-undo fa-3x mb-3" style="color:var(--gold);"></i>
            <h4>Easy Returns</h4>
            <p class="text-muted">14-day return policy</p>
        </div>
    </div>
    {% endif %}

    {% if page == 'product_detail' %}
    <div class="row mt-4">
        <div class="col-md-6 mb-4">
            <div class="position-sticky" style="top:100px;">
                <img src="{{ product['image_url'] }}" class="img-fluid rounded shadow" style="width:100%; max-height:600px; object-fit:cover;">
            </div>
        </div>
        <div class="col-md-6">
            <span class="badge bg-secondary mb-2">{{ product['category'] }}</span>
            <h2>{{ product['name'] }}</h2>
            <p class="text-muted"><i class="fas fa-user-tie me-1"></i> Designed by {{ product['designer'] }}</p>
            <h3 class="mb-3" style="color:var(--gold);">₦{{ "{:,.0f}".format(product['price']) }}</h3>
            
            <div class="card bg-dark p-4 mb-4">
                <h5>Description</h5>
                <p class="mb-0">{{ product['description'] or 'Beautiful fashion piece crafted with premium materials.' }}</p>
                <hr class="border-secondary">
                <p class="mb-1"><strong>Available Sizes:</strong> {{ product['sizes'] }}</p>
                <p class="mb-1"><strong>Colors:</strong> {{ product['colors'] }}</p>
                <p class="mb-0"><strong>Stock:</strong> {{ product['stock'] }} units available</p>
            </div>
            
            {% if product['stock'] > 0 %}
            <form action="/add_to_cart/{{ product['id'] }}" method="post" class="mb-5">
                <div class="row g-2 align-items-center">
                    <div class="col-auto">
                        <label class="form-label mb-0">Quantity:</label>
                    </div>
                    <div class="col-auto">
                        <input type="number" name="quantity" value="1" min="1" max="{{ product['stock'] }}" class="form-control" style="width:80px;">
                    </div>
                    <div class="col">
                        <button type="submit" class="btn btn-gold btn-lg w-100"><i class="fas fa-cart-plus me-2"></i>Add to Cart</button>
                    </div>
                </div>
            </form>
            {% else %}
            <div class="alert alert-warning mb-5">Out of Stock</div>
            {% endif %}
            
            <div class="mb-4">
                <h4 class="mb-3">Customer Reviews <span class="fs-5 text-muted">({{ reviews|length }})</span></h4>
                <div class="d-flex align-items-center mb-3">
                    <h2 class="mb-0 me-2">{{ avg_rating }}</h2>
                    <div class="rating-stars fs-4">
                        {% for i in range(5) %}
                            {% if i < avg_rating|int %}
                                <i class="fas fa-star"></i>
                            {% else %}
                                <i class="far fa-star"></i>
                            {% endif %}
                        {% endfor %}
                    </div>
                </div>
                
                {% for r in reviews %}
                <div class="review-card">
                    <div class="d-flex justify-content-between align-items-start">
                        <strong><i class="fas fa-user-circle me-1"></i> {{ r['username'] }}</strong>
                        <small class="text-muted">{{ r['date'][:10] }}</small>
                    </div>
                    <div class="rating-stars mb-2">
                        {% for i in range(5) %}
                            {% if i < r['rating'] %}
                                <i class="fas fa-star"></i>
                            {% else %}
                                <i class="far fa-star"></i>
                            {% endif %}
                        {% endfor %}
                    </div>
                    <p class="mb-0">{{ r['comment'] }}</p>
                </div>
                {% else %}
                <p class="text-muted">No reviews yet. Be the first to review!</p>
                {% endfor %}
            </div>
            
            {% if user %}
            <div class="card bg-dark p-4">
                <h5>Write a Review</h5>
                <form method="POST">
                    <div class="mb-3">
                        <label class="form-label">Rating</label>
                        <select name="rating" class="form-select">
                            <option value="5">5 Stars - Excellent</option>
                            <option value="4">4 Stars - Very Good</option>
                            <option value="3">3 Stars - Good</option>
                            <option value="2">2 Stars - Fair</option>
                            <option value="1">1 Star - Poor</option>
                        </select>
                    </div>
                    <div class="mb-3">
                        <label class="form-label">Your Review</label>
                        <textarea name="comment" class="form-control" rows="3" placeholder="Share your experience..." required></textarea>
                    </div>
                    <button type="submit" class="btn btn-gold">Submit Review</button>
                </form>
            </div>
            {% else %}
            <div class="alert alert-info">
                <a href="/login" class="alert-link">Login</a> to write a review.
            </div>
            {% endif %}
        </div>
    </div>
    {% endif %}

    {% if page == 'cart' %}
    <h2 class="mb-4" style="color:var(--gold);"><i class="fas fa-shopping-cart me-2"></i>Your Shopping Cart</h2>
    {% if cart_items %}
    <div class="row">
        <div class="col-lg-8">
            {% for item in cart_items %}
            <div class="d-flex align-items-center bg-dark p-3 rounded mb-3 border border-secondary">
                <img src="{{ item['image_url'] }}" style="width:100px;height:100px;object-fit:cover;" class="me-3 rounded">
                <div class="flex-grow-1">
                    <h5 class="mb-1">{{ item['name'] }}</h5>
                    <p class="text-muted mb-1">{{ item['designer'] }}</p>
                    <p class="mb-0">₦{{ "{:,.0f}".format(item['price']) }} × {{ item['quantity'] }} = <strong style="color:var(--gold);">₦{{ "{:,.0f}".format(item['price'] * item['quantity']) }}</strong></p>
                </div>
                <a href="/remove_from_cart/{{ item['cart_id'] }}" class="btn btn-outline-danger btn-sm"><i class="fas fa-trash"></i></a>
            </div>
            {% endfor %}
        </div>
        <div class="col-lg-4">
            <div class="card bg-dark p-4 border border-secondary sticky-top" style="top:100px;">
                <h4 class="mb-3">Order Summary</h4>
                <div class="d-flex justify-content-between mb-2">
                    <span>Subtotal</span>
                    <span>₦{{ "{:,.0f}".format(total) }}</span>
                </div>
                <div class="d-flex justify-content-between mb-2">
                    <span>Shipping</span>
                    <span>Free</span>
                </div>
                <hr class="border-secondary">
                <div class="d-flex justify-content-between mb-4">
                    <strong>Total</strong>
                    <strong class="fs-4" style="color:var(--gold);">₦{{ "{:,.0f}".format(total) }}</strong>
                </div>
                <form action="/checkout" method="post">
                    <button type="submit" class="btn btn-gold w-100 btn-lg"><i class="fas fa-credit-card me-2"></i>Checkout</button>
                </form>
                <a href="/" class="btn btn-outline-light w-100 mt-2">Continue Shopping</a>
            </div>
        </div>
    </div>
    {% else %}
    <div class="text-center py-5">
        <i class="fas fa-shopping-basket fa-4x mb-3 text-muted"></i>
        <h3>Your cart is empty</h3>
        <p class="text-muted">Looks like you haven't added anything yet.</p>
        <a href="/" class="btn btn-gold btn-lg mt-3">Start Shopping</a>
    </div>
    {% endif %}
    {% endif %}

    {% if page == 'orders' %}
    <h2 class="mb-4" style="color:var(--gold);"><i class="fas fa-box me-2"></i>My Orders & Tracking</h2>
    {% if orders %}
        {% for o in orders %}
        <div class="card bg-dark mb-4 border border-secondary">
            <div class="card-header d-flex justify-content-between align-items-center">
                <div>
                    <strong>Order #{{ o['id'] }}</strong>
                    <span class="text-muted ms-2">{{ o['date'][:10] }}</span>
                </div>
                <span class="badge bg-{{ 'success' if o['status']=='Delivered' else 'info' if o['status']=='Shipped' else 'warning' }}">
                    {{ o['status'] }}
                </span>
            </div>
            <div class="card-body">
                <div class="row">
                    <div class="col-md-6">
                        <p class="mb-1"><strong>Items:</strong> {{ o['items'] or 'N/A' }}</p>
                        <p class="mb-1"><strong>Total:</strong> <span style="color:var(--gold);">₦{{ "{:,.0f}".format(o['total']) }}</span></p>
                    </div>
                    <div class="col-md-6">
                        <p class="mb-1"><strong>Tracking #:</strong> <code>{{ o['tracking_number'] or 'Pending' }}</code></p>
                        <p class="mb-0"><strong>Est. Delivery:</strong> {{ o['estimated_delivery'] or 'TBD' }}</p>
                    </div>
                </div>
            </div>
        </div>
        {% endfor %}
    {% else %}
    <div class="text-center py-5">
        <i class="fas fa-box-open fa-4x mb-3 text-muted"></i>
        <h3>No orders yet</h3>
        <p class="text-muted">Your order history will appear here.</p>
        <a href="/" class="btn btn-gold btn-lg mt-3">Shop Now</a>
    </div>
    {% endif %}
    {% endif %}

    {% if page == 'customer_care' %}
    <h2 class="text-center mb-5" style="color:var(--gold);"><i class="fas fa-headset me-2"></i>Customer Care</h2>
    <div class="row">
        <div class="col-md-4 mb-4">
            <div class="card bg-dark p-4 text-center h-100 border border-secondary">
                <i class="fas fa-phone-alt fa-3x mb-3" style="color:var(--gold);"></i>
                <h4>Call Us</h4>
                <p class="text-muted">Mon-Fri, 9am-6pm WAT</p>
                <a href="tel:{{ customer_care_number }}" class="btn btn-success btn-lg">
                    <i class="fas fa-phone me-2"></i>{{ customer_care_number }}
                </a>
            </div>
        </div>
        <div class="col-md-4 mb-4">
            <div class="card bg-dark p-4 text-center h-100 border border-secondary">
                <i class="fas fa-envelope fa-3x mb-3" style="color:var(--gold);"></i>
                <h4>Email Support</h4>
                <p class="text-muted">Response within 24 hours</p>
                <form method="POST" class="text-start">
                    <input type="email" name="email" class="form-control mb-2" placeholder="Your email" required>
                    <textarea class="form-control mb-2" rows="2" placeholder="How can we help?"></textarea>
                    <button type="submit" class="btn btn-gold w-100">Send Email</button>
                </form>
                {% if email_message %}
                <div class="alert alert-success mt-2 mb-0 py-2">{{ email_message }}</div>
                {% endif %}
            </div>
        </div>
        <div class="col-md-4 mb-4">
            <div class="card bg-dark p-4 text-center h-100 border border-secondary">
                <i class="fas fa-robot fa-3x mb-3" style="color:var(--gold);"></i>
                <h4>Live Chat</h4>
                <p class="text-muted">Instant automated responses</p>
                <div class="chat-box text-start mb-3">
                    {% for msg in chat_messages %}
                    <div class="chat-message {{ msg['sender'] }}">
                        {{ msg['text'] }}
                    </div>
                    {% endfor %}
                    {% if not chat_messages %}
                    <div class="text-center text-muted mt-5">
                        <i class="fas fa-comments fa-2x mb-2"></i>
                        <p>Start a conversation...</p>
                    </div>
                    {% endif %}
                </div>
                <form method="POST" class="d-flex gap-2">
                    <input type="text" name="chat_message" class="form-control" placeholder="Type message..." required>
                    <button type="submit" class="btn btn-gold"><i class="fas fa-paper-plane"></i></button>
                </form>
            </div>
        </div>
    </div>
    {% endif %}

    {% if page == 'ai_stylist' %}
    <div class="text-center mb-5">
        <h2 style="color:var(--gold);"><i class="fas fa-magic me-2"></i>AI Fashion Stylist</h2>
        <p class="lead text-muted">Get personalized fashion advice powered by AI</p>
    </div>
    <div class="row justify-content-center">
        <div class="col-md-8 col-lg-6">
            <div class="card bg-dark p-4 border border-secondary">
                <form method="POST" class="mb-4">
                    <div class="input-group input-group-lg">
                        <span class="input-group-text bg-dark border-secondary text-gold"><i class="fas fa-search"></i></span>
                        <input type="text" name="query" class="form-control" placeholder="Ask anything... (e.g., 'What should I wear to a wedding?')" value="{{ user_query }}" required>
                        <button type="submit" class="btn btn-gold px-4">Ask</button>
                    </div>
                </form>
                
                {% if ai_response %}
                <div class="alert alert-info bg-dark border border-info">
                    <h5 class="alert-heading"><i class="fas fa-robot me-2"></i>Stylist Says:</h5>
                    <p class="mb-0">{{ ai_response }}</p>
                </div>
                {% endif %}
                
                <div class="mt-4">
                    <h6 class="text-muted mb-3">Popular Questions:</h6>
                    <div class="d-flex flex-wrap gap-2">
                        <form method="POST" class="d-inline">
                            <input type="hidden" name="query" value="What should I wear to a wedding?">
                            <button type="submit" class="btn btn-outline-secondary btn-sm">Wedding outfit?</button>
                        </form>
                        <form method="POST" class="d-inline">
                            <input type="hidden" name="query" value="Office wear suggestions">
                            <button type="submit" class="btn btn-outline-secondary btn-sm">Office wear?</button>
                        </form>
                        <form method="POST" class="d-inline">
                            <input type="hidden" name="query" value="Kids fashion">
                            <button type="submit" class="btn btn-outline-secondary btn-sm">Kids fashion?</button>
                        </form>
                        <form method="POST" class="d-inline">
                            <input type="hidden" name="query" value="Traditional fabrics">
                            <button type="submit" class="btn btn-outline-secondary btn-sm">Fabrics?</button>
                        </form>
                    </div>
                </div>
            </div>
        </div>
    </div>
    {% endif %}

    {% if page == 'profile' %}
    <div class="row justify-content-center">
        <div class="col-md-8 col-lg-6">
            <h2 class="mb-4 text-center" style="color:var(--gold);"><i class="fas fa-user-circle me-2"></i>My Profile</h2>
            <div class="card bg-dark p-4 border border-secondary">
                <form method="POST">
                    <div class="mb-3">
                        <label class="form-label">Username</label>
                        <div class="input-group">
                            <span class="input-group-text bg-dark border-secondary"><i class="fas fa-user text-gold"></i></span>
                            <input type="text" name="username" value="{{ user['username'] }}" class="form-control" required>
                        </div>
                    </div>
                    <div class="mb-3">
                        <label class="form-label">Email</label>
                        <div class="input-group">
                            <span class="input-group-text bg-dark border-secondary"><i class="fas fa-envelope text-gold"></i></span>
                            <input type="email" name="email" value="{{ user['email'] }}" class="form-control" required>
                        </div>
                    </div>
                    <div class="mb-4">
                        <label class="form-label">New Password <small class="text-muted">(leave blank to keep current)</small></label>
                        <div class="input-group">
                            <span class="input-group-text bg-dark border-secondary"><i class="fas fa-lock text-gold"></i></span>
                            <input type="password" name="new_password" class="form-control" placeholder="••••••••">
                        </div>
                    </div>
                    <button type="submit" class="btn btn-gold w-100"><i class="fas fa-save me-2"></i>Update Profile</button>
                </form>
            </div>
        </div>
    </div>
    {% endif %}

    {% if page == 'admin' %}
    <h2 class="mb-4" style="color:var(--gold);"><i class="fas fa-cog me-2"></i>Admin Panel</h2>
    
    <ul class="nav nav-tabs mb-4" id="adminTab" role="tablist">
        <li class="nav-item" role="presentation">
            <button class="nav-link active text-gold" id="products-tab" data-bs-toggle="tab" data-bs-target="#products" type="button">Products</button>
        </li>
        <li class="nav-item" role="presentation">
            <button class="nav-link text-gold" id="orders-tab" data-bs-toggle="tab" data-bs-target="#orders" type="button">Orders</button>
        </li>
        <li class="nav-item" role="presentation">
            <button class="nav-link text-gold" id="users-tab" data-bs-toggle="tab" data-bs-target="#users" type="button">Users</button>
        </li>
    </ul>
    
    <div class="tab-content" id="adminTabContent">
        <div class="tab-pane fade show active" id="products" role="tabpanel">
            <div class="card bg-dark p-4 mb-4 border border-secondary">
                <h5 class="mb-3">Add New Product</h5>
                <form action="/admin/add_product" method="post" class="row g-3">
                    <div class="col-md-6">
                        <input type="text" name="name" class="form-control" placeholder="Product Name" required>
                    </div>
                    <div class="col-md-6">
                        <input type="text" name="designer" class="form-control" placeholder="Designer Name" required>
                    </div>
                    <div class="col-md-3">
                        <input type="number" name="price" class="form-control" placeholder="Price (₦)" required>
                    </div>
                    <div class="col-md-3">
                        <select name="category" class="form-select" required>
                            <option value="Women">Women</option>
                            <option value="Men">Men</option>
                            <option value="Kids">Kids</option>
                            <option value="Materials">Materials</option>
                        </select>
                    </div>
                    <div class="col-md-3">
                        <input type="text" name="sizes" class="form-control" placeholder="Sizes (e.g., S,M,L)" required>
                    </div>
                    <div class="col-md-3">
                        <input type="number" name="stock" class="form-control" placeholder="Stock Qty" required>
                    </div>
                    <div class="col-md-6">
                        <input type="text" name="colors" class="form-control" placeholder="Colors" required>
                    </div>
                    <div class="col-md-6">
                        <input type="url" name="image_url" class="form-control" placeholder="Image URL" required>
                    </div>
                    <div class="col-12">
                        <textarea name="description" class="form-control" rows="2" placeholder="Description"></textarea>
                    </div>
                    <div class="col-12">
                        <button type="submit" class="btn btn-gold"><i class="fas fa-plus me-2"></i>Add Product</button>
                    </div>
                </form>
            </div>
            
            <div class="table-responsive">
                <table class="table table-dark table-hover">
                    <thead>
                        <tr>
                            <th>ID</th>
                            <th>Image</th>
                            <th>Name</th>
                            <th>Designer</th>
                            <th>Price</th>
                            <th>Stock</th>
                            <th>Action</th>
                        </tr>
                    </thead>
                    <tbody>
                        {% for p in products %}
                        <tr>
                            <td>{{ p['id'] }}</td>
                            <td><img src="{{ p['image_url'] }}" style="width:50px;height:50px;object-fit:cover;border-radius:4px;"></td>
                            <td>{{ p['name'] }}</td>
                            <td>{{ p['designer'] }}</td>
                            <td style="color:var(--gold);">₦{{ "{:,.0f}".format(p['price']) }}</td>
                            <td>{{ p['stock'] }}</td>
                            <td>
                                <a href="/admin/delete_product/{{ p['id'] }}" class="btn btn-danger btn-sm" onclick="return confirm('Delete this product?')"><i class="fas fa-trash"></i></a>
                            </td>
                        </tr>
                        {% endfor %}
                    </tbody>
                </table>
            </div>
        </div>
        
        <div class="tab-pane fade" id="orders" role="tabpanel">
            <div class="table-responsive">
                <table class="table table-dark table-hover">
                    <thead>
                        <tr>
                            <th>Order #</th>
                            <th>Customer</th>
                            <th>Total</th>
                            <th>Status</th>
                            <th>Tracking</th>
                            <th>Update</th>
                        </tr>
                    </thead>
                    <tbody>
                        {% for o in orders %}
                        <tr>
                            <td>{{ o['id'] }}</td>
                            <td>{{ o['username'] }}</td>
                            <td style="color:var(--gold);">₦{{ "{:,.0f}".format(o['total']) }}</td>
                            <td><span class="badge bg-{{ 'success' if o['status']=='Delivered' else 'info' if o['status']=='Shipped' else 'warning' }}">{{ o['status'] }}</span></td>
                            <td><code>{{ o['tracking_number'] }}</code></td>
                            <td>
                                <form action="/admin/update_order/{{ o['id'] }}" method="post" class="d-flex gap-2">
                                    <select name="status" class="form-select form-select-sm" style="width:auto;">
                                        <option value="Processing" {% if o['status']=='Processing' %}selected{% endif %}>Processing</option>
                                        <option value="Shipped" {% if o['status']=='Shipped' %}selected{% endif %}>Shipped</option>
                                        <option value="Delivered" {% if o['status']=='Delivered' %}selected{% endif %}>Delivered</option>
                                        <option value="Cancelled" {% if o['status']=='Cancelled' %}selected{% endif %}>Cancelled</option>
                                    </select>
                                    <button type="submit" class="btn btn-gold btn-sm">Update</button>
                                </form>
                            </td>
                        </tr>
                        {% endfor %}
                    </tbody>
                </table>
            </div>
        </div>
        
        <div class="tab-pane fade" id="users" role="tabpanel">
            <div class="table-responsive">
                <table class="table table-dark table-hover">
                    <thead>
                        <tr>
                            <th>ID</th>
                            <th>Username</th>
                            <th>Email</th>
                            <th>Admin</th>
                            <th>Verified</th>
                        </tr>
                    </thead>
                    <tbody>
                        {% for u in users %}
                        <tr>
                            <td>{{ u['id'] }}</td>
                            <td>{{ u['username'] }}</td>
                            <td>{{ u['email'] }}</td>
                            <td>{% if u['is_admin'] %}<span class="badge bg-warning text-dark">Yes</span>{% else %}No{% endif %}</td>
                            <td>{% if u['email_verified'] %}<span class="badge bg-success">Yes</span>{% else %}<span class="badge bg-secondary">No</span>{% endif %}</td>
                        </tr>
                        {% endfor %}
                    </tbody>
                </table>
            </div>
        </div>
    </div>
    {% endif %}

    {% if page == 'login' %}
    <div class="row justify-content-center mt-5">
        <div class="col-md-6 col-lg-4">
            <div class="card bg-dark p-4 border border-secondary">
                <h2 class="text-center mb-4" style="color:var(--gold);"><i class="fas fa-sign-in-alt me-2"></i>Login</h2>
                <form method="POST">
                    <div class="mb-3">
                        <label class="form-label">Username</label>
                        <input type="text" name="username" class="form-control" required>
                    </div>
                    <div class="mb-4">
                        <label class="form-label">Password</label>
                        <input type="password" name="password" class="form-control" required>
                    </div>
                    <button type="submit" class="btn btn-gold w-100 mb-3">Login</button>
                    <p class="text-center mb-0">Don't have an account? <a href="/register" class="text-gold">Register</a></p>
                </form>
            </div>
        </div>
    </div>
    {% endif %}

    {% if page == 'register' %}
    <div class="row justify-content-center mt-5">
        <div class="col-md-6 col-lg-4">
            <div class="card bg-dark p-4 border border-secondary">
                <h2 class="text-center mb-4" style="color:var(--gold);"><i class="fas fa-user-plus me-2"></i>Register</h2>
                <form method="POST">
                    <div class="mb-3">
                        <label class="form-label">Username</label>
                        <input type="text" name="username" class="form-control" required>
                    </div>
                    <div class="mb-3">
                        <label class="form-label">Email</label>
                        <input type="email" name="email" class="form-control" required>
                    </div>
                    <div class="mb-4">
                        <label class="form-label">Password</label>
                        <input type="password" name="password" class="form-control" required>
                    </div>
                    <button type="submit" class="btn btn-gold w-100 mb-3">Create Account</button>
                    <p class="text-center mb-0">Already have an account? <a href="/login" class="text-gold">Login</a></p>
                </form>
            </div>
        </div>
    </div>
    {% endif %}
</div>

<footer class="mt-5 py-4 text-center text-muted border-top border-secondary">
    <div class="container">
        <p class="mb-0">&copy; 2026 TK Worldwide Clothing. All rights reserved.</p>
        <small>Global Style, Timeless Fashion</small>
    </div>
</footer>

<script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js"></script>
</body>
</html>
"""

if __name__ == '__main__':
    print("=" * 60)
    print("🚀 TK Worldwide Clothing - Fashion E-Commerce Platform")
    print("=" * 60)
    print("Customer Care: +2348036454804")
    print("Admin Login: atilola / admin123")
    print("=" * 60)
    app.run(debug=True, host='0.0.0.0', port=5000)
