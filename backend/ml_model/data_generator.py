import mysql.connector
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '9258043828@Vi', # <-- Your password
    'database': 'inventory_db'
}

def clear_old_data(cursor):
    print("Clearing old data...")
    cursor.execute("SET FOREIGN_KEY_CHECKS = 0;")
    cursor.execute("TRUNCATE TABLE Sales;"); cursor.execute("TRUNCATE TABLE StockMovements;")
    cursor.execute("TRUNCATE TABLE Products;"); cursor.execute("TRUNCATE TABLE Suppliers;")
    cursor.execute("SET FOREIGN_KEY_CHECKS = 1;"); print("Old data cleared.")

def insert_suppliers(cursor):
    print("Inserting suppliers...")
    suppliers = [
        ('Supplier A', 'John Doe', 'john@supplier-a.com', '111-222-3333', '123 Main St'),
        ('Supplier B', 'Jane Smith', 'jane@supplier-b.com', '444-555-6666', '456 Oak Ave'),
        ('Supplier C', 'Sam Wilson', 'sam@supplier-c.com', '777-888-9999', '789 Pine Ln')
    ]
    cursor.executemany("INSERT INTO Suppliers (name, contact_person, email, phone, address) VALUES (%s, %s, %s, %s, %s)", suppliers)
    return cursor.lastrowid

def insert_products(cursor, first_supplier_id):
    print("Inserting products...")
    products = [
        ('SKU-001', 'Laptop', 'Electronics', 1200.00, first_supplier_id, 50, 10, '100001'),
        ('SKU-002', 'Mouse', 'Electronics', 45.00, first_supplier_id, 150, 30, '100002'),
        ('SKU-003', 'Coffee Mug', 'Homeware', 15.00, first_supplier_id + 1, 300, 50, '100003'),
        ('SKU-004', 'Notebook', 'Stationery', 5.00, first_supplier_id + 2, 500, 100, '100004'),
        ('SKU-005', 'Desk Chair', 'Furniture', 150.00, first_supplier_id + 1, 80, 15, '100005')
    ]
    cursor.executemany(
        "INSERT INTO Products (sku, name, category, price, supplier_id, stock_quantity, reorder_level, barcode) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
        products
    )
    first_product_id = cursor.lastrowid
    product_ids = list(range(first_product_id, first_product_id + len(products)))
    product_prices = {pid: price for pid, price in zip(product_ids, [p[3] for p in products])}
    return product_ids, product_prices

def insert_sales(cursor, product_ids, product_prices, num_days=300):
    print(f"Generating {num_days} days of sales data for {len(product_ids)} products...")
    base_date = datetime.now().date() - timedelta(days=num_days); sales_data = []
    for product_id in product_ids: 
        price = product_prices[product_id]; base_sales = np.random.randint(5, 30)
        for i in range(num_days):
            current_date = base_date + timedelta(days=i); day_of_week = current_date.weekday()
            if day_of_week in [4, 5]: quantity = base_sales + np.random.randint(0, 15)
            else: quantity = base_sales + np.random.randint(-5, 5)
            quantity = max(0, quantity) 
            if quantity > 0:
                total_amount = float(quantity * price); sale_price = float(price)
                sales_data.append((product_id, quantity, sale_price, total_amount, current_date.strftime('%Y-%m-%d')))
    print(f"Inserting {len(sales_data)} sale records...")
    cursor.executemany("INSERT INTO Sales (product_id, quantity_sold, sale_price, total_amount, sale_date) VALUES (%s, %s, %s, %s, %s)", sales_data)

def main():
    try:
        conn = mysql.connector.connect(**DB_CONFIG); cursor = conn.cursor()
        clear_old_data(cursor); first_supplier_id = insert_suppliers(cursor)
        product_ids, product_prices = insert_products(cursor, first_supplier_id)
        insert_sales(cursor, product_ids, product_prices); conn.commit()
        print("\n✅ Success! Sample data has been generated and inserted (with barcodes).")
    except mysql.connector.Error as err:
        print(f"❌ Database Error: {err}")
    finally:
        if 'conn' in locals() and conn.is_connected():
            cursor.close(); conn.close()

if __name__ == "__main__":
    main()