import mysql.connector
import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from datetime import datetime, timedelta

# --- IMPORTANT: CONFIGURE THIS ---
# Use the same credentials as your config.py
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '9258043828@Vi', # <-- Your password is set
    'database': 'inventory_db'
}
MODEL_VERSION = "v1.0-linear"
# ----------------------------------

def get_db_connection():
    """Establishes database connection."""
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        return conn
    except mysql.connector.Error as err:
        print(f"❌ Database Error: {err}")
        return None

def fetch_sales_data(conn, product_id):
    """Fetches and aggregates daily sales for a specific product."""
    print(f"\nFetching sales data for Product ID: {product_id}...")
    query = """
    SELECT sale_date, SUM(quantity_sold) as daily_quantity
    FROM Sales
    WHERE product_id = %s
    GROUP BY sale_date
    ORDER BY sale_date;
    """
    df = pd.read_sql(query, conn, params=(product_id,))
    df['sale_date'] = pd.to_datetime(df['sale_date'])
    df = df.set_index('sale_date').asfreq('D').fillna(0) # Fill missing dates with 0 sales
    return df

def create_features(df):
    """Engineers time-based features."""
    df['day_of_week'] = df.index.dayofweek
    df['day_of_month'] = df.index.day
    df['month'] = df.index.month
    df['week_of_year'] = df.index.isocalendar().week
    
    # Lag features
    df['lag_1'] = df['daily_quantity'].shift(1).fillna(0)
    df['lag_7'] = df['daily_quantity'].shift(7).fillna(0)
    df['lag_14'] = df['daily_quantity'].shift(14).fillna(0)
    
    # Rolling statistics
    df['rolling_mean_7'] = df['daily_quantity'].shift(1).rolling(window=7).mean().fillna(0)
    df['rolling_mean_14'] = df['daily_quantity'].shift(1).rolling(window=14).mean().fillna(0)
    
    return df.dropna() # Drop rows with NaNs created by initial shifts

def train_model(df):
    """Trains the Linear Regression model."""
    print("Training model...")
    
    feature_columns = [
        'day_of_week', 'day_of_month', 'month', 'week_of_year',
        'lag_1', 'lag_7', 'lag_14', 'rolling_mean_7', 'rolling_mean_14'
    ]
    target_column = 'daily_quantity'
    
    X = df[feature_columns]
    y = df[target_column]
    
    # No shuffle for time series
    X_train, X_test = X[:-30], X[-30:] # Use last 30 days for test
    y_train, y_test = y[:-30], y[-30:]
    
    model = LinearRegression()
    model.fit(X_train, y_train)
    
    # Evaluate model
    y_pred = model.predict(X_test)
    mae = mean_absolute_error(y_test, y_pred)
    rmse = np.sqrt(mean_squared_error(y_test, y_pred))
    r2 = r2_score(y_test, y_pred)
    
    print(f"--- Model Evaluation ---")
    print(f"  MAE (Mean Absolute Error): {mae:.2f}")
    print(f"  RMSE (Root Mean Squared Error): {rmse:.2f}")
    print(f"  R² Score: {r2:.2f}")
    print("-------------------------")
    
    return model, feature_columns

def generate_predictions(model, feature_columns, last_data, days_to_predict=7):
    """Generates 7-day future predictions."""
    print(f"Generating predictions for next {days_to_predict} days...")
    
    # Use a copy to avoid warnings
    future_data = last_data.copy()
    predictions = []
    
    last_known_date = future_data.index[-1]

    for i in range(1, days_to_predict + 1):
        # Create date for the next prediction
        next_date = last_known_date + timedelta(days=i)
        
        # Create features for this new date
        features = {
            'day_of_week': next_date.dayofweek,
            'day_of_month': next_date.day,
            'month': next_date.month,
            'week_of_year': next_date.isocalendar().week,
            'lag_1': future_data.iloc[-1]['daily_quantity'],
            'lag_7': future_data.iloc[-7]['daily_quantity'],
            'lag_14': future_data.iloc[-14]['daily_quantity'],
            'rolling_mean_7': future_data['daily_quantity'].rolling(window=7).mean().iloc[-1],
            'rolling_mean_14': future_data['daily_quantity'].rolling(window=14).mean().iloc[-1]
        }
        
        # Convert to DataFrame for prediction
        features_df = pd.DataFrame([features], columns=feature_columns)
        
        # Predict and store
        predicted_demand = model.predict(features_df)[0]
        predicted_demand = max(0, int(predicted_demand)) # Ensure non-negative and integer
        
        predictions.append((next_date, predicted_demand))
        
        # Add this new prediction to our 'history' to be used for the next loop
        new_row = pd.DataFrame(
            {'daily_quantity': [predicted_demand]}, 
            index=[next_date]
        )
        future_data = pd.concat([future_data, new_row])

    return predictions

def save_predictions_to_db(conn, product_id, predictions):
    """Saves the 7-day forecast to the Predictions table."""
    print("Saving predictions to database...")
    cursor = conn.cursor()
    
    # Clear old predictions for this product
    cursor.execute("DELETE FROM Predictions WHERE product_id = %s", (product_id,))
    
    insert_query = """
    INSERT INTO Predictions (product_id, prediction_date, predicted_demand, model_version)
    VALUES (%s, %s, %s, %s)
    """
    
    data_to_insert = [
        (product_id, date.strftime('%Y-%m-%d'), demand, MODEL_VERSION)
        for date, demand in predictions
    ]
    
    cursor.executemany(insert_query, data_to_insert)
    conn.commit()
    cursor.close()
    print(f"Successfully saved {len(predictions)} predictions.")

def main():
    conn = get_db_connection()
    if not conn:
        return
        
    try:
        # Get all product IDs
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT product_id FROM Products")
        products = cursor.fetchall()
        cursor.close()
        
        if not products:
            print("❌ No products found. Run data_generator.py first.")
            return

        # Train a separate model for each product
        for product in products:
            product_id = product['product_id']
            
            df = fetch_sales_data(conn, product_id)
            if len(df) < 30: # Need at least ~30 days to train
                print(f"Skipping Product ID {product_id}: Not enough sales data.")
                continue

            df_featured = create_features(df)
            model, feature_columns = train_model(df_featured)
            
            # Use all available data (including features) for predicting the future
            future_predictions = generate_predictions(model, feature_columns, df_featured)
            
            save_predictions_to_db(conn, product_id, future_predictions)

        print("\n✅ All models trained and predictions saved.")
            
    except mysql.connector.Error as err:
        print(f"❌ Error during ML process: {err}")
    finally:
        if conn.is_connected():
            conn.close()

if __name__ == "__main__":
    main()
