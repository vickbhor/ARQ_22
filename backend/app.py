from flask import Flask
from flask_mysql_connector import MySQL
from flask_cors import CORS
from api_routes import api  # Import the blueprint

# Initialize the Flask app
app = Flask(__name__)

# --- Configuration (SEEDHA (DIRECT) CONFIGURATION) ---
CORS(app)

# Humne config.py ko hata diya hai. Sab kuch yahaan hai.
# (We have removed config.py. Everything is here.)
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_DATABASE_USER'] = 'root'
app.config['MYSQL_DATABASE_PASSWORD'] = '9258043828@Vi' # <-- Aapka Password
app.config['MYSQL_DATABASE_DB'] = 'inventory_db'
# ---------------------------------------------------

# Initialize MySQL
mysql = MySQL(app)

# --- Register API Routes ---
app.register_blueprint(api, url_prefix='/api')

# --- Root Endpoint ---
@app.route('/')
def home():
    """A simple route to test if the server is running."""
    return "Flask Backend (v1.0 - No Login) is running!"

# --- Main execution ---
if __name__ == '__main__':
    # Server ko 0.0.0.0 par chalu karein taaki network se connect ho sake
    app.run(host='0.0.0.0', debug=True, port=5000)