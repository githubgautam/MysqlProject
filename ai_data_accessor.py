"""
MySQL AI-Powered Data Accessor
Demonstrates intelligent data retrieval using unique IDs with ML-based recommendations.
"""

import mysql.connector
from mysql.connector import Error
import numpy as np
from datetime import datetime
from collections import defaultdict

class MySQLAIDataAccessor:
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
            self.conn = mysql.connector.connect(
                host=self.host,
                user=self.user,
                password=self.password,
                database=self.database
            )
            self.cursor = self.conn.cursor(dictionary=True)
            print("[OK] Connected to MySQL database")
        except Error as e:
            print(f"[ERROR] Error connecting to MySQL: {e}")
            raise
    
    # ==================== Core Data Access by Unique ID ====================
    
    def get_user_by_id(self, user_id):
        """Retrieve user data by unique ID"""
        query = "SELECT * FROM users WHERE user_id = %s"
        self.cursor.execute(query, (user_id,))
        result = self.cursor.fetchone()
        return result
    
    def get_product_by_id(self, product_id):
        """Retrieve product data by unique ID"""
        query = "SELECT * FROM products WHERE product_id = %s"
        self.cursor.execute(query, (product_id,))
        result = self.cursor.fetchone()
        return result
    
    def get_order_by_id(self, order_id):
        """Retrieve order data by unique ID with related information"""
        query = """
            SELECT 
                o.*,
                u.username,
                u.email,
                p.product_name,
                p.category
            FROM orders o
            JOIN users u ON o.user_id = u.user_id
            JOIN products p ON o.product_id = p.product_id
            WHERE o.order_id = %s
        """
        self.cursor.execute(query, (order_id,))
        result = self.cursor.fetchone()
        return result
    
    def get_multiple_records(self, table, ids):
        """Batch retrieve multiple records by IDs"""
        if not ids:
            return []
        placeholders = ','.join(['%s'] * len(ids))
        query = f"SELECT * FROM {table} WHERE {table[:-1]}_id IN ({placeholders})"
        self.cursor.execute(query, ids)
        return self.cursor.fetchall()
    
    # ==================== AI-Powered Features ====================
    
    def build_user_profile(self, user_id):
        """Build AI-enhanced user profile based on purchase history"""
        user = self.get_user_by_id(user_id)
        if not user:
            return None
        
        # Get user's order history
        query = """
            SELECT 
                o.order_id,
                o.product_id,
                o.quantity,
                o.total_price,
                o.order_date,
                p.product_name,
                p.category,
                p.price
            FROM orders o
            JOIN products p ON o.product_id = p.product_id
            WHERE o.user_id = %s
            ORDER BY o.order_date DESC
        """
        self.cursor.execute(query, (user_id,))
        orders = self.cursor.fetchall()
        
        # Calculate user statistics
        total_spent = sum(float(order['total_price']) for order in orders)
        total_orders = len(orders)
        avg_order_value = total_spent / total_orders if total_orders > 0 else 0
        
        # Category preferences
        category_counts = defaultdict(int)
        category_spending = defaultdict(float)
        for order in orders:
            category_counts[order['category']] += 1
            category_spending[order['category']] += float(order['total_price'])
        
        # Sort categories by preference
        favorite_categories = sorted(
            category_counts.items(),
            key=lambda x: (x[1], category_spending[x[0]]),
            reverse=True
        )
        
        profile = {
            'user_info': user,
            'total_orders': total_orders,
            'total_spent': round(total_spent, 2),
            'avg_order_value': round(avg_order_value, 2),
            'favorite_categories': [cat[0] for cat in favorite_categories[:3]],
            'recent_orders': orders[:5],
            'customer_segment': self._classify_customer(total_spent, total_orders)
        }
        
        return profile
    
    def _classify_customer(self, total_spent, total_orders):
        """AI-based customer segmentation"""
        if total_spent > 2000 and total_orders > 10:
            return "VIP Customer"
        elif total_spent > 1000 or total_orders > 5:
            return "Regular Customer"
        elif total_orders > 0:
            return "Occasional Buyer"
        else:
            return "New User"
    
    def recommend_products_for_user(self, user_id, limit=5):
        """AI-powered product recommendations based on user history"""
        profile = self.build_user_profile(user_id)
        if not profile or not profile['favorite_categories']:
            return self._get_popular_products(limit)
        
        # Get products from favorite categories that user hasn't bought
        purchased_product_ids = {order['product_id'] for order in profile['recent_orders']}
        favorite_cats = profile['favorite_categories']
        
        placeholders = ','.join(['%s'] * len(favorite_cats))
        query = f"""
            SELECT 
                p.*,
                COUNT(o.order_id) as popularity_score
            FROM products p
            LEFT JOIN orders o ON p.product_id = o.product_id
            WHERE p.category IN ({placeholders})
            AND p.stock_quantity > 0
            GROUP BY p.product_id
            ORDER BY popularity_score DESC
            LIMIT %s
        """
        
        self.cursor.execute(query, (*favorite_cats, limit * 2))
        all_recommendations = self.cursor.fetchall()
        
        # Filter out already purchased items
        recommendations = [
            prod for prod in all_recommendations 
            if prod['product_id'] not in purchased_product_ids
        ][:limit]
        
        return recommendations
    
    def _get_popular_products(self, limit=5):
        """Get most popular products for cold start"""
        query = """
            SELECT 
                p.*,
                COUNT(o.order_id) as order_count
            FROM products p
            LEFT JOIN orders o ON p.product_id = o.product_id
            WHERE p.stock_quantity > 0
            GROUP BY p.product_id
            ORDER BY order_count DESC
            LIMIT %s
        """
        self.cursor.execute(query, (limit,))
        return self.cursor.fetchall()
    
    def close(self):
        """Close database connection"""
        if self.cursor:
            self.cursor.close()
        if self.conn:
            self.conn.close()


def demo_ai_features():
    """Demonstrate AI-powered data access features"""
    print("\n" + "="*70)
    print("MYSQL AI-POWERED DATA ACCESSOR DEMONSTRATION")
    print("="*70)
    
    ai = MySQLAIDataAccessor(
        host='localhost',
        user='root',
        password='root',
        database='optimized_db'
    )
    
    try:
        ai.connect()
        
        # Demo 1: Direct access by unique ID
        print("\n" + "="*70)
        print("1. DIRECT DATA ACCESS BY UNIQUE ID")
        print("="*70)
        
        user_id = 15
        user = ai.get_user_by_id(user_id)
        if user:
            print(f"\n[USER] User #{user_id}:")
            print(f"   Username: {user['username']}")
            print(f"   Email: {user['email']}")
            print(f"   Active: {'Yes' if user['is_active'] else 'No'}")
        
        product_id = 10
        product = ai.get_product_by_id(product_id)
        if product:
            print(f"\n[PRODUCT] Product #{product_id}:")
            print(f"   Name: {product['product_name']}")
            print(f"   Category: {product['category']}")
            print(f"   Price: ${product['price']}")
            print(f"   Stock: {product['stock_quantity']} units")
        
        order_id = 50
        order = ai.get_order_by_id(order_id)
        if order:
            print(f"\n[ORDER] Order #{order_id}:")
            print(f"   Customer: {order['username']}")
            print(f"   Product: {order['product_name']}")
            print(f"   Quantity: {order['quantity']}")
            print(f"   Total: ${order['total_price']}")
            print(f"   Status: {order['status']}")
        
        # Demo 2: AI User Profile
        print("\n" + "="*70)
        print("2. AI-POWERED USER PROFILE")
        print("="*70)
        
        profile = ai.build_user_profile(user_id)
        if profile:
            print(f"\n[AI PROFILE] AI Profile for User #{user_id} ({profile['user_info']['username']}):")
            print(f"   Customer Segment: {profile['customer_segment']}")
            print(f"   Total Orders: {profile['total_orders']}")
            print(f"   Total Spent: ${profile['total_spent']}")
            print(f"   Avg Order Value: ${profile['avg_order_value']}")
            print(f"   Favorite Categories: {', '.join(profile['favorite_categories'])}")
        
        # Demo 3: Product Recommendations
        print("\n" + "="*70)
        print("3. AI PRODUCT RECOMMENDATIONS")
        print("="*70)
        
        recommendations = ai.recommend_products_for_user(user_id, limit=5)
        print(f"\n[RECOMMENDATIONS] Personalized Recommendations for User #{user_id}:")
        for i, rec in enumerate(recommendations, 1):
            print(f"   {i}. {rec['product_name']} ({rec['category']}) - ${rec['price']}")
        
        # Demo 4: Batch Retrieval
        print("\n" + "="*70)
        print("4. BATCH DATA RETRIEVAL BY IDs")
        print("="*70)
        
        user_ids = [5, 10, 15, 20, 25]
        users = ai.get_multiple_records('users', user_ids)
        print(f"\n[BATCH] Retrieved {len(users)} users in batch:")
        for u in users:
            print(f"   - User #{u['user_id']}: {u['username']}")
        
        print("\n" + "="*70)
        print("[SUCCESS] AI-powered data access demonstration completed!")
        print("="*70 + "\n")
        
    except Error as e:
        print(f"\n[ERROR] MySQL error: {e}")
    except Exception as e:
        print(f"\n[ERROR] Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        ai.close()


if __name__ == "__main__":
    demo_ai_features()
