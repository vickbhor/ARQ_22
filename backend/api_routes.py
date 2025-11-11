from flask import Blueprint, request, jsonify
from flask_mysql_connector import MySQL
from datetime import datetime

api = Blueprint('api', __name__)

def get_mysql():
    """Helper function to get the mysql object from the app context."""
    from app import mysql
    return mysql

# -----------------------------------------------------
# PRODUCT API ENDPOINTS (No Login Required)
# -----------------------------------------------------

@api.route('/products', methods=['GET'])
def get_products():
    mysql = get_mysql()
    try:
        cur = mysql.connection.cursor(dictionary=True)
        cur.execute("SELECT * FROM Products")
        products = cur.fetchall(); cur.close()
        return jsonify(products), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@api.route('/products/<int:product_id>', methods=['GET'])
def get_product_by_id(product_id):
    mysql = get_mysql()
    try:
        cur = mysql.connection.cursor(dictionary=True)
        cur.execute("SELECT * FROM Products WHERE product_id = %s", (product_id,))
        product = cur.fetchone(); cur.close()
        if product: return jsonify(product), 200
        else: return jsonify({"error": "Product not found"}), 404
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@api.route('/products/barcode/<string:barcode>', methods=['GET'])
def get_product_by_barcode(barcode):
    mysql = get_mysql()
    try:
        cur = mysql.connection.cursor(dictionary=True)
        cur.execute("SELECT * FROM Products WHERE barcode = %s", (barcode,))
        product = cur.fetchone(); cur.close()
        if product: return jsonify(product), 200
        else: return jsonify({"error": "Product not found with that barcode"}), 404
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@api.route('/products', methods=['POST'])
def create_product():
    mysql = get_mysql()
    try:
        data = request.json
        sku = data['sku']; name = data['name']; category = data['category']; price = data['price']
        description = data.get('description'); supplier_id = data.get('supplier_id')
        stock_quantity = data.get('stock_quantity', 0); reorder_level = data.get('reorder_level', 10)
        barcode = data.get('barcode')
        cur = mysql.connection.cursor()
        cur.execute(
            "INSERT INTO Products (sku, name, category, price, description, supplier_id, stock_quantity, reorder_level, barcode) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)",
            (sku, name, category, price, description, supplier_id, stock_quantity, reorder_level, barcode)
        )
        mysql.connection.commit(); new_product_id = cur.lastrowid; cur.close()
        return jsonify({"message": "Product created", "product_id": new_product_id}), 201
    except Exception as e:
        mysql.connection.rollback(); return jsonify({"error": str(e)}), 500

@api.route('/products/<int:product_id>', methods=['PUT'])
def update_product(product_id):
    mysql = get_mysql()
    try:
        data = request.json; fields_to_update = []; values = []
        if 'name' in data: fields_to_update.append("name = %s"); values.append(data['name'])
        if 'description' in data: fields_to_update.append("description = %s"); values.append(data['description'])
        if 'category' in data: fields_to_update.append("category = %s"); values.append(data['category'])
        if 'price' in data: fields_to_update.append("price = %s"); values.append(data['price'])
        if 'supplier_id' in data: fields_to_update.append("supplier_id = %s"); values.append(data['supplier_id'])
        if 'stock_quantity' in data: fields_to_update.append("stock_quantity = %s"); values.append(data['stock_quantity'])
        if 'reorder_level' in data: fields_to_update.append("reorder_level = %s"); values.append(data['reorder_level'])
        if 'barcode' in data: fields_to_update.append("barcode = %s"); values.append(data['barcode'])
        if not fields_to_update: return jsonify({"error": "No fields to update"}), 400
        values.append(product_id); query = f"UPDATE Products SET {', '.join(fields_to_update)} WHERE product_id = %s"
        cur = mysql.connection.cursor(); cur.execute(query, tuple(values)); mysql.connection.commit()
        rows_affected = cur.rowcount; cur.close()
        if rows_affected == 0: return jsonify({"error": "Product not found or no data changed"}), 404
        return jsonify({"message": "Product updated"}), 200
    except Exception as e:
        mysql.connection.rollback(); return jsonify({"error": str(e)}), 500

@api.route('/products/<int:product_id>', methods=['DELETE'])
def delete_product(product_id):
    mysql = get_mysql()
    try:
        cur = mysql.connection.cursor(); cur.execute("DELETE FROM Products WHERE product_id = %s", (product_id,)); mysql.connection.commit()
        rows_affected = cur.rowcount; cur.close()
        if rows_affected == 0: return jsonify({"error": "Product not found"}), 404
        return jsonify({"message": "Product deleted"}), 200
    except Exception as e:
        mysql.connection.rollback()
        if 'foreign key constraint' in str(e).lower(): return jsonify({"error": "Cannot delete product. It is referenced by sales or other records."}), 409
        return jsonify({"error": str(e)}), 500

@api.route('/sales', methods=['GET'])
def get_sales():
    mysql = get_mysql()
    try:
        cur = mysql.connection.cursor(dictionary=True)
        cur.execute("SELECT s.*, p.name AS product_name FROM Sales s JOIN Products p ON s.product_id = p.product_id ORDER BY s.sale_timestamp DESC LIMIT 100")
        sales = cur.fetchall(); cur.close()
        return jsonify(sales), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@api.route('/sales', methods=['POST'])
def record_sale():
    mysql = get_mysql(); cur = None
    try:
        data = request.json; product_id = data['product_id']; quantity_sold = data['quantity_sold']; sale_price = data['sale_price']
        if quantity_sold <= 0: return jsonify({"error": "Quantity must be positive"}), 400
        cur = mysql.connection.cursor(dictionary=True)
        cur.execute("SELECT stock_quantity FROM Products WHERE product_id = %s FOR UPDATE", (product_id,)); product = cur.fetchone()
        if not product: return jsonify({"error": "Product not found"}), 404
        if product['stock_quantity'] < quantity_sold: return jsonify({"error": "Insufficient stock"}), 400
        cur.execute("UPDATE Products SET stock_quantity = stock_quantity - %s WHERE product_id = %s", (quantity_sold, product_id))
        sale_date = data.get('sale_date', datetime.now().strftime('%Y-%m-%d')); total_amount = sale_price * quantity_sold
        cur.execute("INSERT INTO Sales (product_id, quantity_sold, sale_price, total_amount, sale_date) VALUES (%s, %s, %s, %s, %s)", (product_id, quantity_sold, sale_price, total_amount, sale_date))
        new_sale_id = cur.lastrowid
        cur.execute("INSERT INTO StockMovements (product_id, movement_type, quantity, reference_type, reference_id, notes) VALUES (%s, 'OUT', %s, 'Sale', %s, %s)", (product_id, quantity_sold, new_sale_id, f"Sale of {quantity_sold} units"))
        mysql.connection.commit()
        return jsonify({"message": "Sale recorded successfully", "sale_id": new_sale_id}), 201
    except Exception as e:
        if cur: mysql.connection.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        if cur: cur.close()

@api.route('/suppliers', methods=['GET'])
def get_suppliers():
    mysql = get_mysql()
    try:
        cur = mysql.connection.cursor(dictionary=True); cur.execute("SELECT * FROM Suppliers"); suppliers = cur.fetchall(); cur.close()
        return jsonify(suppliers), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@api.route('/suppliers', methods=['POST'])
def add_supplier():
    mysql = get_mysql()
    try:
        data = request.json; name = data['name']; contact_person = data.get('contact_person'); email = data.get('email'); phone = data.get('phone'); address = data.get('address')
        cur = mysql.connection.cursor()
        cur.execute("INSERT INTO Suppliers (name, contact_person, email, phone, address) VALUES (%s, %s, %s, %s, %s)", (name, contact_person, email, phone, address))
        mysql.connection.commit(); new_supplier_id = cur.lastrowid; cur.close()
        return jsonify({"message": "Supplier added", "supplier_id": new_supplier_id}), 201
    except Exception as e:
        mysql.connection.rollback(); return jsonify({"error": str(e)}), 500

@api.route('/analytics/dashboard', methods=['GET'])
def get_dashboard_stats():
    mysql = get_mysql()
    try:
        cur = mysql.connection.cursor(dictionary=True)
        cur.execute("SELECT COUNT(*) as total_products FROM Products"); total_products = cur.fetchone()['total_products']
        cur.execute("SELECT COUNT(*) as low_stock_items FROM Products WHERE stock_quantity < reorder_level"); low_stock_items = cur.fetchone()['low_stock_items']
        cur.execute("SELECT SUM(total_amount) as monthly_sales FROM Sales WHERE sale_date >= DATE_SUB(CURDATE(), INTERVAL 30 DAY)"); monthly_sales = cur.fetchone()['monthly_sales'] or 0
        cur.execute("SELECT SUM(stock_quantity * price) as inventory_value FROM Products"); inventory_value = cur.fetchone()['inventory_value'] or 0
        cur.close()
        stats = {"total_products": total_products, "low_stock_items": low_stock_items, "monthly_sales": f"{monthly_sales:.2f}", "inventory_value": f"{inventory_value:.2f}"}
        return jsonify(stats), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@api.route('/analytics/low-stock', methods=['GET'])
def get_low_stock_items():
    mysql = get_mysql()
    try:
        cur = mysql.connection.cursor(dictionary=True)
        cur.execute("SELECT product_id, name, sku, stock_quantity, reorder_level FROM Products WHERE stock_quantity < reorder_level ORDER BY (reorder_level - stock_quantity) DESC")
        items = cur.fetchall(); cur.close()
        return jsonify(items), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@api.route('/analytics/predictions', methods=['GET'])
def get_all_predictions():
    mysql = get_mysql()
    try:
        cur = mysql.connection.cursor(dictionary=True)
        cur.execute("""
            SELECT p.product_id, p.name as product_name, pr.prediction_date, pr.predicted_demand
            FROM Predictions pr JOIN Products p ON pr.product_id = p.product_id
            WHERE pr.prediction_date >= CURDATE() ORDER BY p.product_id, pr.prediction_date
        """)
        predictions = cur.fetchall(); cur.close()
        grouped_predictions = {};
        for pred in predictions:
            pid = pred['product_id'];
            if pid not in grouped_predictions: grouped_predictions[pid] = {"product_id": pid, "product_name": pred['product_name'], "forecast": []};
            pred_date_str = pred['prediction_date'].strftime('%Y-%m-%d');
            grouped_predictions[pid]['forecast'].append({"date": pred_date_str, "demand": pred['predicted_demand']});
        return jsonify(list(grouped_predictions.values())), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500