"""
MySQL Database Setup with Optimization
Creates an optimized database with proper indexing and sample data.
"""

import mysql.connector
from mysql.connector import Error
import random
from datetime import datetime, timedelta

class MySQLDatabaseSetup:
    def __init__(self, host='localhost', user='root', password='', database='optimized_db'):
        self.host = host
        self.user = user
        self.password = password
        self.database = database
        self.conn = None
        self.cursor = None
    
    def connect(self):
        """Establish database connection"""
        try:
            # First connect without database to create it
            self.conn = mysql.connector.connect(
                host=self.host,
                user=self.user,
                password=self.password
            )
            self.cursor = self.conn.cursor()
            
            # Create database if not exists
            self.cursor.execute(f"CREATE DATABASE IF NOT EXISTS {self.database}")
            self.cursor.execute(f"USE {self.database}")
            
            print(f"[OK] Connected to MySQL database: {self.database}")
        except Error as e:
            print(f"[ERROR] Error connecting to MySQL: {e}")
            raise
    
    def create_tables(self):
        """Create optimized database tables with proper schema"""
        
        # Drop tables if they exist (for clean setup)
        drop_tables = [
            "DROP TABLE IF EXISTS orders",
            "DROP TABLE IF EXISTS products",
            "DROP TABLE IF EXISTS users"
        ]
        
        for drop_query in drop_tables:
            self.cursor.execute(drop_query)
        
        # Users table with proper constraints
        self.cursor.execute('''
            CREATE TABLE users (
                user_id INT AUTO_INCREMENT PRIMARY KEY,
                username VARCHAR(100) NOT NULL UNIQUE,
                email VARCHAR(255) NOT NULL UNIQUE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                is_active BOOLEAN DEFAULT TRUE,
                INDEX idx_users_email (email),
                INDEX idx_users_username (username),
                INDEX idx_users_active (is_active, created_at)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        ''')
        
        # Products table
        self.cursor.execute('''
            CREATE TABLE products (
                product_id INT AUTO_INCREMENT PRIMARY KEY,
                product_name VARCHAR(255) NOT NULL,
                category VARCHAR(100) NOT NULL,
                price DECIMAL(10, 2) NOT NULL CHECK(price >= 0),
                stock_quantity INT DEFAULT 0 CHECK(stock_quantity >= 0),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_products_category (category),
                INDEX idx_products_price (price),
                INDEX idx_products_category_price (category, price)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        ''')
        
        # Orders table with foreign keys
        self.cursor.execute('''
            CREATE TABLE orders (
                order_id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                product_id INT NOT NULL,
                quantity INT NOT NULL CHECK(quantity > 0),
                total_price DECIMAL(10, 2) NOT NULL,
                order_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                status VARCHAR(50) DEFAULT 'pending',
                INDEX idx_orders_user_id (user_id),
                INDEX idx_orders_product_id (product_id),
                INDEX idx_orders_date (order_date),
                INDEX idx_orders_status_date (status, order_date),
                FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
                FOREIGN KEY (product_id) REFERENCES products(product_id) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        ''')
        
        self.conn.commit()
        print("[OK] Tables created successfully")
    
    def populate_sample_data(self, num_users=100, num_products=50, num_orders=500):
        """Populate database with sample data for testing"""
        
        # Sample data generators
        categories = ['Electronics', 'Clothing', 'Books', 'Home & Garden', 'Sports', 'Toys']
        statuses = ['pending', 'processing', 'shipped', 'delivered', 'cancelled']
        
        # Insert users
        users_data = []
        for i in range(1, num_users + 1):
            username = f"user_{i:04d}"
            email = f"user{i:04d}@example.com"
            is_active = random.choice([True, True, True, False])  # 75% active
            users_data.append((username, email, is_active))
        
        insert_user_query = 'INSERT IGNORE INTO users (username, email, is_active) VALUES (%s, %s, %s)'
        self.cursor.executemany(insert_user_query, users_data)
        print(f"[OK] Inserted {num_users} users")
        
        # Insert products
        products_data = []
        for i in range(1, num_products + 1):
            product_name = f"Product_{i:03d}"
            category = random.choice(categories)
            price = round(random.uniform(9.99, 999.99), 2)
            stock = random.randint(0, 500)
            products_data.append((product_name, category, price, stock))
        
        insert_product_query = 'INSERT INTO products (product_name, category, price, stock_quantity) VALUES (%s, %s, %s, %s)'
        self.cursor.executemany(insert_product_query, products_data)
        print(f"[OK] Inserted {num_products} products")
        
        # Insert orders
        orders_data = []
        base_date = datetime.now() - timedelta(days=365)
        
        for _ in range(num_orders):
            user_id = random.randint(1, num_users)
            product_id = random.randint(1, num_products)
            quantity = random.randint(1, 5)
            
            # Get product price
            self.cursor.execute('SELECT price FROM products WHERE product_id = %s', (product_id,))
            result = self.cursor.fetchone()
            if result:
                price = float(result[0])
                total_price = round(price * quantity, 2)
                
                # Random order date within last year
                order_date = base_date + timedelta(days=random.randint(0, 365))
                status = random.choice(statuses)
                
                orders_data.append((user_id, product_id, quantity, total_price, order_date, status))
        
        insert_order_query = '''INSERT INTO orders (user_id, product_id, quantity, total_price, order_date, status) 
                               VALUES (%s, %s, %s, %s, %s, %s)'''
        self.cursor.executemany(insert_order_query, orders_data)
        print(f"[OK] Inserted {num_orders} orders")
        
        self.conn.commit()
    
    def analyze_database(self):
        """Analyze database and display statistics"""
        
        # Optimize tables for better query planning
        tables = ['users', 'products', 'orders']
        for table in tables:
            self.cursor.execute(f'OPTIMIZE TABLE {table}')
        
        print("\n" + "="*50)
        print("DATABASE STATISTICS")
        print("="*50)
        
        # Count records in each table
        for table in tables:
            self.cursor.execute(f'SELECT COUNT(*) FROM {table}')
            count = self.cursor.fetchone()[0]
            print(f"{table.capitalize()}: {count:,} records")
        
        # Display index information
        print("\nIndexes created:")
        for table in tables:
            self.cursor.execute(f"SHOW INDEX FROM {table} WHERE Key_name != 'PRIMARY'")
            indexes = self.cursor.fetchall()
            for idx in indexes:
                if idx[2] not in ['PRIMARY']:  # Skip primary key
                    print(f"  - {table}.{idx[2]} on ({idx[4]})")
        
        print("="*50)
    
    def close(self):
        """Close database connection"""
        if self.cursor:
            self.cursor.close()
        if self.conn:
            self.conn.close()
            print("\n[OK] Database connection closed")


def main():
    """Main execution function"""
    print("\n" + "="*50)
    print("MYSQL DATABASE SETUP & OPTIMIZATION")
    print("="*50 + "\n")
    
    # Configure your MySQL connection here
    db = MySQLDatabaseSetup(
        host='localhost',
        user='root',
        password='root',
        database='optimized_db'
    )
    
    try:
        db.connect()
        db.create_tables()
        db.populate_sample_data(num_users=100, num_products=50, num_orders=500)
        db.analyze_database()
        
        print("\n[OK] Database setup completed successfully!")
        print(f"[OK] Database: {db.database}")
        
    except Error as e:
        print(f"\n[ERROR] Error during setup: {e}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
