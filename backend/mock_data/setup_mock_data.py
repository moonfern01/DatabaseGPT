"""
Mock Data Generator for DatabaseGPT

This script creates sample database tables and populates them with realistic
mock data for testing and demonstrating DatabaseGPT features.

Features:
- Creates a sample e-commerce schema (customers, products, orders, order_items)
- Uses B+ tree indexes for optimal query performance
- Generates ~1000+ realistic records using Faker
- Supports both NeonDB and local PostgreSQL

Usage:
    python setup_mock_data.py --create-tables --seed-data --create-indexes
"""

import os
import sys
import argparse
import random
from datetime import datetime, timedelta
from decimal import Decimal

# Add the backend directory to path for Django settings
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')

import django
django.setup()

from dotenv import load_dotenv
import psycopg2
from psycopg2.extras import execute_values

# Try to import Faker, fall back to basic random data if not available
try:
    from faker import Faker
    fake = Faker()
    HAS_FAKER = True
except ImportError:
    HAS_FAKER = False
    print("Warning: Faker not installed. Using basic random data generation.")


# Load environment variables
load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))
load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env.local'))


# Schema definitions with B+ tree indexes
SCHEMA_SQL = """
-- Drop existing tables if they exist (for clean setup)
DROP TABLE IF EXISTS order_items CASCADE;
DROP TABLE IF EXISTS orders CASCADE;
DROP TABLE IF EXISTS products CASCADE;
DROP TABLE IF EXISTS customers CASCADE;
DROP TABLE IF EXISTS employees CASCADE;
DROP TABLE IF EXISTS categories CASCADE;

-- Categories table
CREATE TABLE categories (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Customers table
CREATE TABLE customers (
    id SERIAL PRIMARY KEY,
    email VARCHAR(255) NOT NULL UNIQUE,
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,
    phone VARCHAR(20),
    address_street VARCHAR(255),
    address_city VARCHAR(100),
    address_state VARCHAR(50),
    address_zip VARCHAR(20),
    address_country VARCHAR(100) DEFAULT 'USA',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_active BOOLEAN DEFAULT TRUE,
    loyalty_points INTEGER DEFAULT 0,
    total_spent DECIMAL(12, 2) DEFAULT 0.00
);

-- Products table
CREATE TABLE products (
    id SERIAL PRIMARY KEY,
    sku VARCHAR(50) NOT NULL UNIQUE,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    category_id INTEGER REFERENCES categories(id),
    price DECIMAL(10, 2) NOT NULL,
    cost DECIMAL(10, 2),
    stock_quantity INTEGER DEFAULT 0,
    reorder_level INTEGER DEFAULT 10,
    weight_kg DECIMAL(8, 3),
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Employees table
CREATE TABLE employees (
    id SERIAL PRIMARY KEY,
    email VARCHAR(255) NOT NULL UNIQUE,
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,
    department VARCHAR(100),
    job_title VARCHAR(100),
    hire_date DATE,
    salary DECIMAL(12, 2),
    manager_id INTEGER REFERENCES employees(id),
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Orders table
CREATE TABLE orders (
    id SERIAL PRIMARY KEY,
    order_number VARCHAR(50) NOT NULL UNIQUE,
    customer_id INTEGER NOT NULL REFERENCES customers(id),
    employee_id INTEGER REFERENCES employees(id),
    order_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    shipped_date TIMESTAMP,
    delivered_date TIMESTAMP,
    status VARCHAR(50) DEFAULT 'pending',
    shipping_address TEXT,
    shipping_method VARCHAR(50),
    subtotal DECIMAL(12, 2) NOT NULL,
    tax_amount DECIMAL(10, 2) DEFAULT 0.00,
    shipping_cost DECIMAL(10, 2) DEFAULT 0.00,
    total_amount DECIMAL(12, 2) NOT NULL,
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Order Items table
CREATE TABLE order_items (
    id SERIAL PRIMARY KEY,
    order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    product_id INTEGER NOT NULL REFERENCES products(id),
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    unit_price DECIMAL(10, 2) NOT NULL,
    discount_percent DECIMAL(5, 2) DEFAULT 0.00,
    line_total DECIMAL(12, 2) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Add comments for documentation
COMMENT ON TABLE customers IS 'Customer information including contact details and loyalty tracking';
COMMENT ON TABLE products IS 'Product catalog with inventory management';
COMMENT ON TABLE orders IS 'Customer orders with shipping and payment tracking';
COMMENT ON TABLE order_items IS 'Individual line items within orders';
COMMENT ON TABLE employees IS 'Staff members who can process orders';
COMMENT ON TABLE categories IS 'Product categorization for organization';

COMMENT ON COLUMN customers.loyalty_points IS 'Points earned through purchases, 1 point per dollar spent';
COMMENT ON COLUMN products.reorder_level IS 'Stock quantity at which reorder should be triggered';
COMMENT ON COLUMN orders.status IS 'Order status: pending, processing, shipped, delivered, cancelled';
"""

# B+ Tree Index definitions for optimal query performance
INDEX_SQL = """
-- ===========================================
-- B+ TREE INDEXES FOR QUERY OPTIMIZATION
-- ===========================================
-- PostgreSQL uses B+ trees for btree indexes by default.
-- These indexes are optimized for range queries and equality checks.

-- Customer Indexes
-- ----------------
-- Email lookup (unique, already indexed) - used for login
-- Name search for customer lookup
CREATE INDEX idx_customers_name ON customers USING btree (last_name, first_name);
-- City-based queries for regional analysis
CREATE INDEX idx_customers_city ON customers USING btree (address_city);
-- Active customer filtering
CREATE INDEX idx_customers_active ON customers USING btree (is_active) WHERE is_active = TRUE;
-- Loyalty program queries (high-value customers)
CREATE INDEX idx_customers_loyalty ON customers USING btree (loyalty_points DESC);
-- Total spent for customer segmentation
CREATE INDEX idx_customers_spent ON customers USING btree (total_spent DESC);

-- Product Indexes
-- ---------------
-- Category filtering for browsing
CREATE INDEX idx_products_category ON products USING btree (category_id);
-- Price range queries for filtering
CREATE INDEX idx_products_price ON products USING btree (price);
-- Stock management queries
CREATE INDEX idx_products_stock ON products USING btree (stock_quantity) WHERE stock_quantity <= reorder_level;
-- Active products only
CREATE INDEX idx_products_active ON products USING btree (is_active) WHERE is_active = TRUE;
-- Name search (for product lookup)
CREATE INDEX idx_products_name ON products USING btree (name);

-- Order Indexes
-- -------------
-- Customer order history lookup (most common query)
CREATE INDEX idx_orders_customer ON orders USING btree (customer_id, order_date DESC);
-- Date range queries for reporting
CREATE INDEX idx_orders_date ON orders USING btree (order_date DESC);
-- Status filtering for order management
CREATE INDEX idx_orders_status ON orders USING btree (status);
-- Employee performance tracking
CREATE INDEX idx_orders_employee ON orders USING btree (employee_id, order_date DESC);
-- Shipped but not delivered (tracking)
CREATE INDEX idx_orders_shipping ON orders USING btree (shipped_date) WHERE shipped_date IS NOT NULL AND delivered_date IS NULL;

-- Order Items Indexes
-- -------------------
-- Order lookup (for order details)
CREATE INDEX idx_order_items_order ON order_items USING btree (order_id);
-- Product sales analysis
CREATE INDEX idx_order_items_product ON order_items USING btree (product_id);
-- Composite for order-product lookup
CREATE INDEX idx_order_items_composite ON order_items USING btree (order_id, product_id);

-- Employee Indexes
-- ----------------
-- Department queries
CREATE INDEX idx_employees_department ON employees USING btree (department);
-- Manager hierarchy
CREATE INDEX idx_employees_manager ON employees USING btree (manager_id);
-- Hire date for tenure analysis
CREATE INDEX idx_employees_hire_date ON employees USING btree (hire_date);

-- Category Indexes
-- ----------------
-- Name lookup
CREATE INDEX idx_categories_name ON categories USING btree (name);

-- ===========================================
-- INDEX USAGE NOTES FOR INTERVIEWS
-- ===========================================
-- 
-- 1. B+ Tree Structure:
--    - Internal nodes contain keys and pointers
--    - Leaf nodes contain actual data pointers
--    - All leaf nodes are linked for range scans
--    - Balanced tree ensures O(log n) lookups
--
-- 2. Composite Indexes:
--    - idx_customers_name (last_name, first_name) supports:
--      * WHERE last_name = 'Smith'
--      * WHERE last_name = 'Smith' AND first_name = 'John'
--      * But NOT: WHERE first_name = 'John' (leftmost prefix rule)
--
-- 3. Partial Indexes:
--    - idx_customers_active only indexes active customers
--    - Smaller index = faster lookups for common queries
--    - Uses WHERE clause in index definition
--
-- 4. DESC Indexes:
--    - idx_customers_loyalty DESC optimizes "ORDER BY loyalty_points DESC"
--    - Important for "top N" queries
--
-- 5. Covering Indexes:
--    - If all columns needed are in the index, no table access needed
--    - PostgreSQL supports INCLUDE clause for additional columns
"""


def get_connection():
    """Get database connection from environment"""
    database_url = os.getenv('DATABASE_URL')
    
    if database_url:
        return psycopg2.connect(database_url)
    else:
        # Fallback to individual params
        return psycopg2.connect(
            host=os.getenv('DB_HOST', 'localhost'),
            port=os.getenv('DB_PORT', '5432'),
            dbname=os.getenv('DB_NAME', 'databasegpt'),
            user=os.getenv('DB_USER', 'postgres'),
            password=os.getenv('DB_PASSWORD', 'postgres')
        )


def create_tables(conn):
    """Create all tables"""
    print("Creating tables...")
    with conn.cursor() as cur:
        cur.execute(SCHEMA_SQL)
    conn.commit()
    print("✓ Tables created successfully")


def create_indexes(conn):
    """Create B+ tree indexes"""
    print("Creating indexes...")
    with conn.cursor() as cur:
        # Split and execute each statement individually
        statements = [s.strip() for s in INDEX_SQL.split(';') if s.strip() and not s.strip().startswith('--')]
        for stmt in statements:
            if stmt and not stmt.startswith('--'):
                try:
                    cur.execute(stmt + ';')
                except psycopg2.errors.DuplicateTable:
                    # Index already exists, skip
                    conn.rollback()
                    continue
    conn.commit()
    print("✓ Indexes created successfully")


def generate_categories():
    """Generate product categories"""
    return [
        ('Electronics', 'Electronic devices and accessories'),
        ('Clothing', 'Apparel and fashion items'),
        ('Home & Garden', 'Home improvement and garden supplies'),
        ('Books', 'Physical and digital books'),
        ('Sports & Outdoors', 'Sports equipment and outdoor gear'),
        ('Toys & Games', 'Children toys and board games'),
        ('Food & Beverages', 'Consumable food items and drinks'),
        ('Health & Beauty', 'Personal care and beauty products'),
        ('Automotive', 'Car parts and accessories'),
        ('Office Supplies', 'Office and school supplies')
    ]


def generate_customers(count=500):
    """Generate customer data"""
    customers = []
    used_emails = set()
    
    cities = ['New York', 'Los Angeles', 'Chicago', 'Houston', 'Phoenix', 
              'Philadelphia', 'San Antonio', 'San Diego', 'Dallas', 'San Jose',
              'Austin', 'Seattle', 'Denver', 'Boston', 'Atlanta']
    states = ['NY', 'CA', 'IL', 'TX', 'AZ', 'PA', 'TX', 'CA', 'TX', 'CA',
              'TX', 'WA', 'CO', 'MA', 'GA']
    
    for i in range(count):
        if HAS_FAKER:
            first_name = fake.first_name()
            last_name = fake.last_name()
            email = f"{first_name.lower()}.{last_name.lower()}{i}@{fake.free_email_domain()}"
            phone = fake.phone_number()[:20]
            street = fake.street_address()
            city_idx = random.randint(0, len(cities) - 1)
            city = cities[city_idx]
            state = states[city_idx]
            zipcode = fake.zipcode()
        else:
            first_name = f"First{i}"
            last_name = f"Last{i}"
            email = f"customer{i}@example.com"
            phone = f"555-{i:04d}"
            street = f"{i} Main Street"
            city_idx = i % len(cities)
            city = cities[city_idx]
            state = states[city_idx]
            zipcode = f"{10000 + i}"
        
        while email in used_emails:
            email = f"{email.split('@')[0]}{random.randint(1,999)}@{email.split('@')[1]}"
        used_emails.add(email)
        
        created_at = datetime.now() - timedelta(days=random.randint(1, 730))
        loyalty_points = random.randint(0, 5000)
        total_spent = round(random.uniform(0, 10000), 2)
        
        customers.append((
            email, first_name, last_name, phone,
            street, city, state, zipcode, 'USA',
            created_at, created_at, True, loyalty_points, total_spent
        ))
    
    return customers


def generate_products(count=200, category_ids=None):
    """Generate product data"""
    products = []
    used_skus = set()
    
    adjectives = ['Premium', 'Deluxe', 'Ultra', 'Pro', 'Classic', 'Modern', 'Compact', 'Advanced']
    nouns = ['Widget', 'Gadget', 'Device', 'Tool', 'Item', 'Product', 'Unit', 'System']
    
    for i in range(count):
        adj = random.choice(adjectives)
        noun = random.choice(nouns)
        
        if HAS_FAKER:
            name = f"{adj} {noun} {fake.word().title()} {i+1}"
            description = fake.paragraph(nb_sentences=3)
        else:
            name = f"{adj} {noun} Model {i+1}"
            description = f"High-quality {noun.lower()} for various applications. Model number {i+1}."
        
        sku = f"SKU-{i+1:05d}"
        while sku in used_skus:
            sku = f"SKU-{random.randint(10000, 99999)}"
        used_skus.add(sku)
        
        category_id = random.choice(category_ids) if category_ids else 1
        price = round(random.uniform(9.99, 999.99), 2)
        cost = round(price * random.uniform(0.4, 0.7), 2)
        stock = random.randint(0, 500)
        reorder = random.randint(5, 50)
        weight = round(random.uniform(0.1, 25.0), 3)
        
        products.append((
            sku, name, description, category_id, price, cost,
            stock, reorder, weight, True
        ))
    
    return products


def generate_employees(count=50):
    """Generate employee data"""
    employees = []
    departments = ['Sales', 'Customer Service', 'Warehouse', 'IT', 'Marketing', 'HR', 'Finance']
    titles_by_dept = {
        'Sales': ['Sales Representative', 'Sales Manager', 'Account Executive'],
        'Customer Service': ['Support Agent', 'Support Lead', 'Customer Success Manager'],
        'Warehouse': ['Warehouse Associate', 'Shipping Coordinator', 'Inventory Manager'],
        'IT': ['Software Engineer', 'DevOps Engineer', 'IT Manager'],
        'Marketing': ['Marketing Specialist', 'Content Creator', 'Marketing Manager'],
        'HR': ['HR Specialist', 'Recruiter', 'HR Manager'],
        'Finance': ['Accountant', 'Financial Analyst', 'Finance Manager']
    }
    
    for i in range(count):
        if HAS_FAKER:
            first_name = fake.first_name()
            last_name = fake.last_name()
            email = f"{first_name.lower()}.{last_name.lower()}{i}@company.com"
        else:
            first_name = f"Employee{i}"
            last_name = f"Last{i}"
            email = f"employee{i}@company.com"
        
        department = random.choice(departments)
        title = random.choice(titles_by_dept[department])
        hire_date = datetime.now().date() - timedelta(days=random.randint(30, 2000))
        salary = round(random.uniform(40000, 150000), 2)
        manager_id = random.randint(1, max(1, i)) if i > 5 else None
        
        employees.append((
            email, first_name, last_name, department, title,
            hire_date, salary, manager_id, True
        ))
    
    return employees


def generate_orders(count=1000, customer_ids=None, employee_ids=None):
    """Generate order data"""
    orders = []
    statuses = ['pending', 'processing', 'shipped', 'delivered', 'cancelled']
    status_weights = [0.1, 0.15, 0.2, 0.5, 0.05]
    shipping_methods = ['Standard', 'Express', 'Next Day', 'Economy']
    
    for i in range(count):
        order_number = f"ORD-{datetime.now().year}-{i+1:06d}"
        customer_id = random.choice(customer_ids) if customer_ids else 1
        employee_id = random.choice(employee_ids) if employee_ids and random.random() > 0.3 else None
        
        order_date = datetime.now() - timedelta(days=random.randint(1, 365))
        status = random.choices(statuses, weights=status_weights)[0]
        
        shipped_date = None
        delivered_date = None
        if status in ['shipped', 'delivered']:
            shipped_date = order_date + timedelta(days=random.randint(1, 3))
        if status == 'delivered':
            delivered_date = shipped_date + timedelta(days=random.randint(1, 7))
        
        subtotal = round(random.uniform(20, 500), 2)
        tax = round(subtotal * 0.08, 2)
        shipping = random.choice([0, 5.99, 9.99, 14.99])
        total = round(subtotal + tax + shipping, 2)
        
        orders.append((
            order_number, customer_id, employee_id, order_date,
            shipped_date, delivered_date, status,
            f"Customer Address {i+1}", random.choice(shipping_methods),
            subtotal, tax, shipping, total, None
        ))
    
    return orders


def generate_order_items(order_ids, product_data):
    """Generate order items"""
    items = []
    
    for order_id in order_ids:
        # 1-5 items per order
        num_items = random.randint(1, 5)
        selected_products = random.sample(range(len(product_data)), min(num_items, len(product_data)))
        
        for prod_idx in selected_products:
            product_id = prod_idx + 1  # 1-indexed
            quantity = random.randint(1, 5)
            unit_price = product_data[prod_idx][4]  # price field
            discount = random.choice([0, 5, 10, 15, 20]) if random.random() > 0.7 else 0
            line_total = round(quantity * float(unit_price) * (1 - discount/100), 2)
            
            items.append((
                order_id, product_id, quantity, unit_price, discount, line_total
            ))
    
    return items


def seed_data(conn):
    """Seed all tables with mock data"""
    print("Seeding data...")
    
    with conn.cursor() as cur:
        # Categories
        print("  - Inserting categories...")
        categories = generate_categories()
        execute_values(cur, 
            "INSERT INTO categories (name, description) VALUES %s",
            categories
        )
        cur.execute("SELECT id FROM categories")
        category_ids = [row[0] for row in cur.fetchall()]
        
        # Customers
        print("  - Inserting customers (500 records)...")
        customers = generate_customers(500)
        execute_values(cur,
            """INSERT INTO customers 
               (email, first_name, last_name, phone, address_street, address_city, 
                address_state, address_zip, address_country, created_at, updated_at,
                is_active, loyalty_points, total_spent) 
               VALUES %s""",
            customers
        )
        cur.execute("SELECT id FROM customers")
        customer_ids = [row[0] for row in cur.fetchall()]
        
        # Products
        print("  - Inserting products (200 records)...")
        products = generate_products(200, category_ids)
        execute_values(cur,
            """INSERT INTO products 
               (sku, name, description, category_id, price, cost, stock_quantity,
                reorder_level, weight_kg, is_active)
               VALUES %s""",
            products
        )
        
        # Employees
        print("  - Inserting employees (50 records)...")
        employees = generate_employees(50)
        execute_values(cur,
            """INSERT INTO employees 
               (email, first_name, last_name, department, job_title, hire_date,
                salary, manager_id, is_active)
               VALUES %s""",
            employees
        )
        cur.execute("SELECT id FROM employees")
        employee_ids = [row[0] for row in cur.fetchall()]
        
        # Orders
        print("  - Inserting orders (1000 records)...")
        orders = generate_orders(1000, customer_ids, employee_ids)
        execute_values(cur,
            """INSERT INTO orders 
               (order_number, customer_id, employee_id, order_date, shipped_date,
                delivered_date, status, shipping_address, shipping_method,
                subtotal, tax_amount, shipping_cost, total_amount, notes)
               VALUES %s""",
            orders
        )
        cur.execute("SELECT id FROM orders")
        order_ids = [row[0] for row in cur.fetchall()]
        
        # Order Items
        print("  - Inserting order items (~2500 records)...")
        order_items = generate_order_items(order_ids, products)
        execute_values(cur,
            """INSERT INTO order_items 
               (order_id, product_id, quantity, unit_price, discount_percent, line_total)
               VALUES %s""",
            order_items
        )
    
    conn.commit()
    print("✓ Data seeded successfully")
    
    # Print summary
    with conn.cursor() as cur:
        tables = ['categories', 'customers', 'products', 'employees', 'orders', 'order_items']
        print("\nData Summary:")
        for table in tables:
            cur.execute(f"SELECT COUNT(*) FROM {table}")
            count = cur.fetchone()[0]
            print(f"  - {table}: {count} records")


def verify_data(conn):
    """Verify data integrity and print sample queries"""
    print("\nVerifying data...")
    
    with conn.cursor() as cur:
        # Test some sample queries that would use our indexes
        queries = [
            ("Top 5 customers by spending", 
             "SELECT first_name, last_name, total_spent FROM customers ORDER BY total_spent DESC LIMIT 5"),
            ("Products low on stock",
             "SELECT name, stock_quantity, reorder_level FROM products WHERE stock_quantity <= reorder_level LIMIT 5"),
            ("Recent orders",
             "SELECT order_number, status, total_amount FROM orders ORDER BY order_date DESC LIMIT 5"),
            ("Orders by status",
             "SELECT status, COUNT(*) as count FROM orders GROUP BY status ORDER BY count DESC"),
            ("Top selling products",
             """SELECT p.name, SUM(oi.quantity) as total_sold 
                FROM products p 
                JOIN order_items oi ON p.id = oi.product_id 
                GROUP BY p.id, p.name 
                ORDER BY total_sold DESC LIMIT 5"""),
        ]
        
        for title, query in queries:
            print(f"\n{title}:")
            cur.execute(query)
            rows = cur.fetchall()
            for row in rows:
                print(f"  {row}")
    
    print("\n✓ Data verification complete")


def main():
    parser = argparse.ArgumentParser(description='Setup mock data for DatabaseGPT')
    parser.add_argument('--create-tables', action='store_true', help='Create database tables')
    parser.add_argument('--create-indexes', action='store_true', help='Create B+ tree indexes')
    parser.add_argument('--seed-data', action='store_true', help='Seed tables with mock data')
    parser.add_argument('--verify', action='store_true', help='Verify data and run sample queries')
    parser.add_argument('--all', action='store_true', help='Run all steps')
    
    args = parser.parse_args()
    
    if not any([args.create_tables, args.create_indexes, args.seed_data, args.verify, args.all]):
        parser.print_help()
        return
    
    try:
        print("Connecting to database...")
        conn = get_connection()
        print("✓ Connected successfully")
        
        if args.all or args.create_tables:
            create_tables(conn)
        
        if args.all or args.seed_data:
            seed_data(conn)
        
        if args.all or args.create_indexes:
            create_indexes(conn)
        
        if args.all or args.verify:
            verify_data(conn)
        
        conn.close()
        print("\n✓ All operations completed successfully!")
        
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
