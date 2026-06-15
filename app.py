from flask import Flask, request, jsonify
from flask_cors import CORS
import sqlite3
from datetime import datetime

app = Flask(__name__)
CORS(app)

DB_FILE = 'retail_erp.db'

def get_db_connection():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

# 初始化資料庫與預設數據
def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 建立商品表
    cursor.execute('''CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT, category TEXT, stock INTEGER, price INTEGER)''')
    
    # 建立客戶表
    cursor.execute('''CREATE TABLE IF NOT EXISTS customers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT, phone TEXT, email TEXT, level TEXT)''')
    
    # 建立訂單表 (customer_id 允許為 NULL)
    cursor.execute('''CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id INTEGER,
        product_id INTEGER,
        quantity INTEGER,
        total_price INTEGER,
        order_date TEXT,
        FOREIGN KEY(customer_id) REFERENCES customers(id),
        FOREIGN KEY(product_id) REFERENCES products(id))''')

    # 檢查是否需要預設資料
    cursor.execute("SELECT count(*) FROM products")
    if cursor.fetchone()[0] == 0:
        # 預設商品 (5筆)
        products = [
            ('旗艦智慧型手機', '消費電子', 50, 25900),
            ('高效能筆電', '消費電子', 20, 42000),
            ('純棉舒適T-Shirt', '生活服飾', 100, 590),
            ('無線降噪耳機', '消費電子', 35, 8900),
            ('機能防水外套', '生活服飾', 15, 3200)
        ]
        cursor.executemany("INSERT INTO products (name, category, stock, price) VALUES (?,?,?,?)", products)
        
        # 預設會員 (5筆)
        customers = [
            ('王大明', '0912-345-678', 'ming@example.com', '鑽石VVIP'),
            ('李小華', '0922-111-222', 'hua@example.com', '白金VIP'),
            ('張三', '0933-555-666', 'san@example.com', '一般會員'),
            ('趙六', '0988-777-888', 'six@example.com', '一般會員'),
            ('錢多多', '0955-888-999', 'rich@example.com', '白金VIP')
        ]
        cursor.executemany("INSERT INTO customers (name, phone, email, level) VALUES (?,?,?,?)", customers)
        
    conn.commit()
    conn.close()

init_db()

# --- 商品 API ---
@app.route('/api/products', methods=['GET', 'POST'])
def handle_products():
    conn = get_db_connection()
    if request.method == 'GET':
        rows = conn.execute("SELECT * FROM products").fetchall()
        conn.close()
        return jsonify([dict(r) for r in rows])
    else:
        d = request.json
        conn.execute("INSERT INTO products (name, category, stock, price) VALUES (?,?,?,?)",
                    (d['name'], d['category'], d['stock'], d['price']))
        conn.commit(); conn.close()
        return jsonify({"m": "ok"}), 201

@app.route('/api/products/<int:id>', methods=['PUT', 'DELETE'])
def update_product(id):
    conn = get_db_connection()
    if request.method == 'DELETE':
        conn.execute("DELETE FROM products WHERE id=?", (id,))
        conn.commit(); conn.close()
        return jsonify({"m": "ok"})
    else:
        d = request.json
        conn.execute("UPDATE products SET name=?, category=?, stock=?, price=? WHERE id=?",
                    (d['name'], d['category'], d['stock'], d['price'], id))
        conn.commit(); conn.close()
        return jsonify({"m": "ok"})

# --- 客戶 API ---
@app.route('/api/customers', methods=['GET', 'POST'])
def handle_customers():
    conn = get_db_connection()
    if request.method == 'GET':
        rows = conn.execute("SELECT * FROM customers").fetchall()
        conn.close()
        return jsonify([dict(r) for r in rows])
    else:
        d = request.json
        conn.execute("INSERT INTO customers (name, phone, email, level) VALUES (?,?,?,?)",
                    (d['name'], d['phone'], d['email'], d['level']))
        conn.commit(); conn.close()
        return jsonify({"m": "ok"}), 201

@app.route('/api/customers/<int:id>', methods=['PUT', 'DELETE'])
def update_customer(id):
    conn = get_db_connection()
    if request.method == 'DELETE':
        conn.execute("DELETE FROM customers WHERE id=?", (id,))
        conn.commit(); conn.close()
        return jsonify({"m": "ok"})
    else:
        d = request.json
        conn.execute("UPDATE customers SET name=?, phone=?, email=?, level=? WHERE id=?",
                    (d['name'], d['phone'], d['email'], d['level'], id))
        conn.commit(); conn.close()
        return jsonify({"m": "ok"})

# --- 訂單 API (關聯核心) ---
@app.route('/api/orders', methods=['GET'])
def get_orders():
    conn = get_db_connection()
    query = '''
        SELECT orders.id, IFNULL(customers.name, '一般散客') as customer_name, 
               products.name as product_name, orders.quantity, orders.total_price, orders.order_date
        FROM orders
        LEFT JOIN customers ON orders.customer_id = customers.id
        JOIN products ON orders.product_id = products.id
        ORDER BY orders.id DESC
    '''
    rows = conn.execute(query).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

@app.route('/api/orders', methods=['POST'])
def add_order():
    d = request.json
    conn = get_db_connection()
    # 獲取單價
    p = conn.execute("SELECT price FROM products WHERE id=?", (d['product_id'],)).fetchone()
    total = p['price'] * int(d['quantity'])
    date = datetime.now().strftime("%Y-%m-%d %H:%M")
    
    # 處理散客邏輯
    c_id = d.get('customer_id')
    if c_id == "0" or c_id == 0: c_id = None
    
    conn.execute("INSERT INTO orders (customer_id, product_id, quantity, total_price, order_date) VALUES (?,?,?,?,?)",
                (c_id, d['product_id'], d['quantity'], total, date))
    conn.commit(); conn.close()
    return jsonify({"m": "ok"}), 201

@app.route('/api/orders/<int:id>', methods=['DELETE'])
def delete_order(id):
    conn = get_db_connection()
    conn.execute("DELETE FROM orders WHERE id=?", (id,))
    conn.commit(); conn.close()
    return jsonify({"m": "ok"})

if __name__ == '__main__':
    app.run(debug=True, port=5000)