/*
-- =============================================================================
-- Smart Inventory Management Database Schema (v2.0 - with Users)
-- Database: inventory_db
-- =============================================================================
*/

-- First, create the database
CREATE DATABASE IF NOT EXISTS inventory_db;
USE inventory_db;

-- -----------------------------------------------------
-- Table: Suppliers
-- -----------------------------------------------------
CREATE TABLE IF NOT EXISTS Suppliers (
  supplier_id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(255) NOT NULL,
  contact_person VARCHAR(255),
  email VARCHAR(255),
  phone VARCHAR(20),
  address TEXT,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- -----------------------------------------------------
-- Table: Products
-- -----------------------------------------------------
CREATE TABLE IF NOT EXISTS Products (
  product_id INT AUTO_INCREMENT PRIMARY KEY,
  sku VARCHAR(50) UNIQUE NOT NULL,
  name VARCHAR(255) NOT NULL,
  description TEXT,
  category VARCHAR(100),
  price DECIMAL(10, 2) NOT NULL,
  supplier_id INT,
  stock_quantity INT DEFAULT 0,
  reorder_level INT DEFAULT 10,
  barcode VARCHAR(100),
  image_url VARCHAR(500),
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  FOREIGN KEY (supplier_id) REFERENCES Suppliers(supplier_id)
);

-- -----------------------------------------------------
-- Table: Sales
-- -----------------------------------------------------
CREATE TABLE IF NOT EXISTS Sales (
  sale_id INT AUTO_INCREMENT PRIMARY KEY,
  product_id INT NOT NULL,
  quantity_sold INT NOT NULL,
  sale_price DECIMAL(10, 2) NOT NULL,
  total_amount DECIMAL(10, 2) NOT NULL,
  sale_date DATE NOT NULL,
  sale_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (product_id) REFERENCES Products(product_id)
);

-- -----------------------------------------------------
-- Table: ReorderHistory
-- -----------------------------------------------------
CREATE TABLE IF NOT EXISTS ReorderHistory (
  reorder_id INT AUTO_INCREMENT PRIMARY KEY,
  product_id INT NOT NULL,
  quantity_ordered INT NOT NULL,
  order_date DATE NOT NULL,
  expected_delivery DATE,
  status ENUM('Pending', 'Delivered', 'Cancelled') DEFAULT 'Pending',
  supplier_id INT,
  cost_per_unit DECIMAL(10, 2),
  total_cost DECIMAL(10, 2),
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (product_id) REFERENCES Products(product_id),
  FOREIGN KEY (supplier_id) REFERENCES Suppliers(supplier_id)
);

-- -----------------------------------------------------
-- Table: Predictions
-- -----------------------------------------------------
CREATE TABLE IF NOT EXISTS Predictions (
  prediction_id INT AUTO_INCREMENT PRIMARY KEY,
  product_id INT NOT NULL,
  prediction_date DATE NOT NULL,
  predicted_demand INT NOT NULL,
  confidence_score DECIMAL(5, 2),
  model_version VARCHAR(50),
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (product_id) REFERENCES Products(product_id)
);

-- -----------------------------------------------------
-- Table: StockMovements
-- -----------------------------------------------------
CREATE TABLE IF NOT EXISTS StockMovements (
  movement_id INT AUTO_INCREMENT PRIMARY KEY,
  product_id INT NOT NULL,
  movement_type ENUM('IN', 'OUT', 'ADJUSTMENT') NOT NULL,
  quantity INT NOT NULL,
  reference_type VARCHAR(50) COMMENT 'e.g., Sale, Reorder, Manual',
  reference_id INT COMMENT 'e.g., sale_id, reorder_id',
  notes TEXT,
  movement_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (product_id) REFERENCES Products(product_id)
);

-- -----------------------------------------------------
-- Table: Users (YEH NAYI TABLE HAI)
-- (THIS IS THE NEW TABLE)
-- -----------------------------------------------------
CREATE TABLE IF NOT EXISTS Users (
  user_id INT AUTO_INCREMENT PRIMARY KEY,
  username VARCHAR(100) UNIQUE NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  store_name VARCHAR(255),
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);