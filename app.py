# =============================================================================
# app.py — E-Commerce Sales Analytics Dashboard (Flask Backend)
# =============================================================================
# This is the main entry point of the application.
# It loads the dataset, cleans it, and exposes REST API endpoints
# that the frontend fetches to render charts and KPI cards.
#
# How to run:
#   pip install -r requirements.txt
#   python app.py
#   Open http://localhost:5000 in your browser
# =============================================================================

import os

import numpy as np
import pandas as pd
from dotenv import load_dotenv
from flask import Flask, jsonify, render_template

# Load environment variables from .env before anything else
load_dotenv()

# Create the Flask application instance
app = Flask(__name__)

# Register the AI chatbot blueprint (defined in chatbot/routes.py)
from chatbot.routes import chatbot_bp
app.register_blueprint(chatbot_bp)


# =============================================================================
# Data Loading & Cleaning
# =============================================================================
# This function runs ONCE when the server starts.
# It produces the global DataFrame 'df' that all API endpoints use.
# =============================================================================

def load_and_clean_data():
    """
    Load the Online Retail II CSV dataset and clean it for analysis.

    Cleaning steps:
      1. Remove duplicate rows
      2. Drop rows with missing Customer ID
      3. Remove cancelled transactions (Invoice starts with 'C')
      4. Keep only rows with positive Quantity and Price
      5. Add computed columns for analysis (TotalRevenue, time fields)

    Returns:
        pd.DataFrame: The cleaned and enriched dataset.
    """
    print("📦 Loading dataset...")
    raw_data = pd.read_csv("data/online_retail_II.csv", parse_dates=["InvoiceDate"])
    print(f"   Raw rows: {len(raw_data):,}")

    # --- Step 1: Remove exact duplicate rows ---
    raw_data.drop_duplicates(inplace=True)

    # --- Step 2: Remove rows where Customer ID is missing ---
    # We cannot analyze transactions without a customer identifier
    raw_data.dropna(subset=["Customer ID"], inplace=True)

    # --- Step 3: Remove cancelled orders ---
    # Cancelled invoices start with the letter 'C' (e.g., "C536391")
    raw_data["Invoice"] = raw_data["Invoice"].astype(str)
    cleaned_data = raw_data[~raw_data["Invoice"].str.startswith("C")]

    # --- Step 4: Keep only valid positive values ---
    # Negative or zero Quantity/Price are data errors or stock adjustments
    cleaned_data = cleaned_data[
        (cleaned_data["Quantity"] > 0) & (cleaned_data["Price"] > 0)
    ]

    # --- Step 5: Add computed columns for analysis ---
    # Revenue for each line item = how many units × price per unit
    cleaned_data["TotalRevenue"] = cleaned_data["Quantity"] * cleaned_data["Price"]

    # Time-based columns used by the trend and temporal endpoints
    cleaned_data["Month"]     = cleaned_data["InvoiceDate"].dt.month
    cleaned_data["Year"]      = cleaned_data["InvoiceDate"].dt.year
    cleaned_data["YearMonth"] = cleaned_data["InvoiceDate"].dt.to_period("M").astype(str)
    cleaned_data["DayOfWeek"] = cleaned_data["InvoiceDate"].dt.day_name()
    cleaned_data["Hour"]      = cleaned_data["InvoiceDate"].dt.hour

    print(f"   Cleaned rows: {len(cleaned_data):,}")
    return cleaned_data


# Run the data pipeline at startup and store result in a global variable
print("🚀 Starting data pipeline...")
df = load_and_clean_data()
print("✅ Data ready!\n")


# =============================================================================
# Page Route
# =============================================================================

@app.route("/")
def index():
    """Serve the main dashboard HTML page."""
    return render_template("index.html")


# =============================================================================
# API Endpoint: Key Performance Indicators
# =============================================================================

@app.route("/api/kpis")
def kpis():
    """
    Calculate and return the four main KPI metrics.

    Returns JSON:
        total_revenue    — sum of all TotalRevenue values
        total_orders     — count of unique Invoice numbers
        total_customers  — count of unique Customer IDs
        avg_order_value  — total_revenue / total_orders
    """
    # Calculate each metric from the cleaned DataFrame
    total_revenue   = float(df["TotalRevenue"].sum())
    total_orders    = int(df["Invoice"].nunique())
    total_customers = int(df["Customer ID"].nunique())

    # Guard against division by zero (in case dataset is empty)
    if total_orders > 0:
        avg_order_value = round(total_revenue / total_orders, 2)
    else:
        avg_order_value = 0

    return jsonify({
        "total_revenue":   round(total_revenue, 2),
        "total_orders":    total_orders,
        "total_customers": total_customers,
        "avg_order_value": avg_order_value,
    })


# =============================================================================
# API Endpoint: Monthly Revenue Trend
# =============================================================================

@app.route("/api/monthly-revenue")
def monthly_revenue():
    """
    Aggregate total revenue by year-month for the trend line chart.

    Returns JSON:
        labels — list of year-month strings, e.g. ["2009-12", "2010-01", ...]
        data   — list of revenue totals for each month
    """
    # Group by the pre-computed YearMonth column and sum revenue
    monthly_totals = df.groupby("YearMonth")["TotalRevenue"].sum().reset_index()

    # Sort chronologically so the chart displays in time order
    monthly_totals.sort_values("YearMonth", inplace=True)

    return jsonify({
        "labels": monthly_totals["YearMonth"].tolist(),
        "data":   monthly_totals["TotalRevenue"].round(2).tolist(),
    })


# =============================================================================
# API Endpoint: Top 10 Products by Quantity Sold
# =============================================================================

@app.route("/api/top-products")
def top_products():
    """
    Find the 10 best-selling products by total units sold.

    Returns JSON:
        labels — product names (Description)
        data   — total quantity sold for each product
    """
    # Group by product name, sum the quantities, keep only the top 10
    top_by_quantity = (
        df.groupby("Description")["Quantity"]
        .sum()
        .nlargest(10)
        .reset_index()
    )

    return jsonify({
        "labels": top_by_quantity["Description"].tolist(),
        "data":   top_by_quantity["Quantity"].tolist(),
    })


# =============================================================================
# API Endpoint: Top 10 Products by Revenue
# =============================================================================

@app.route("/api/top-products-revenue")
def top_products_revenue():
    """
    Find the 10 highest-revenue products.

    Returns JSON:
        labels — product names (Description)
        data   — total revenue for each product (rounded to 2 decimals)
    """
    # Group by product name, sum the revenue, keep only the top 10
    top_by_revenue = (
        df.groupby("Description")["TotalRevenue"]
        .sum()
        .nlargest(10)
        .reset_index()
    )

    return jsonify({
        "labels": top_by_revenue["Description"].tolist(),
        "data":   top_by_revenue["TotalRevenue"].round(2).tolist(),
    })


# =============================================================================
# API Endpoint: Revenue by Country (excluding UK)
# =============================================================================

@app.route("/api/revenue-by-country")
def revenue_by_country():
    """
    Find the top 10 international markets by revenue.
    The United Kingdom is excluded because as the home market
    it would dominate and make other countries invisible on the chart.

    Returns JSON:
        labels — country names
        data   — total revenue per country (rounded to 2 decimals)
    """
    # Filter out the UK before grouping
    international_sales = df[df["Country"] != "United Kingdom"]

    # Group by country, sum revenue, keep top 10
    top_countries = (
        international_sales.groupby("Country")["TotalRevenue"]
        .sum()
        .nlargest(10)
        .reset_index()
    )

    return jsonify({
        "labels": top_countries["Country"].tolist(),
        "data":   top_countries["TotalRevenue"].round(2).tolist(),
    })


# =============================================================================
# API Endpoint: Sales by Day of Week
# =============================================================================

@app.route("/api/sales-by-weekday")
def sales_by_weekday():
    """
    Calculate revenue for each day of the week (Monday to Sunday).

    The days must be returned in calendar order (Mon→Sun),
    not alphabetical order.

    Returns JSON:
        labels — day names in order, e.g. ["Monday", "Tuesday", ...]
        data   — total revenue for each day
    """
    # Define the correct calendar ordering
    day_order = [
        "Monday", "Tuesday", "Wednesday", "Thursday",
        "Friday", "Saturday", "Sunday",
    ]

    # Group revenue by day name
    revenue_by_day = df.groupby("DayOfWeek")["TotalRevenue"].sum()

    # Build lists in calendar order, skipping any days with no data
    labels = [day for day in day_order if day in revenue_by_day.index]
    data   = [round(float(revenue_by_day[day]), 2) for day in labels]

    return jsonify({"labels": labels, "data": data})


# =============================================================================
# API Endpoint: Sales by Hour of Day
# =============================================================================

@app.route("/api/sales-by-hour")
def sales_by_hour():
    """
    Calculate revenue for each hour of the day (00:00 to 23:00).

    Returns JSON:
        labels — formatted hour strings, e.g. ["06:00", "07:00", ...]
        data   — total revenue for each hour
    """
    # Group revenue by hour and sort from 0 to 23
    revenue_by_hour = (
        df.groupby("Hour")["TotalRevenue"]
        .sum()
        .reset_index()
        .sort_values("Hour")
    )

    # Format hour numbers as "HH:00" strings (e.g., 9 → "09:00")
    hour_labels = [f"{int(hour):02d}:00" for hour in revenue_by_hour["Hour"]]

    return jsonify({
        "labels": hour_labels,
        "data":   revenue_by_hour["TotalRevenue"].round(2).tolist(),
    })


# =============================================================================
# API Endpoint: Top 10 Customers by Revenue
# =============================================================================

@app.route("/api/top-customers")
def top_customers():
    """
    Find the 10 highest-spending customers.

    Customer IDs are formatted as "Customer 12345" for display.

    Returns JSON:
        labels — formatted customer labels, e.g. ["Customer 14646", ...]
        data   — total revenue per customer (rounded to 2 decimals)
    """
    # Group by customer, sum revenue, keep top 10
    top_spenders = (
        df.groupby("Customer ID")["TotalRevenue"]
        .sum()
        .nlargest(10)
        .reset_index()
    )

    # Format IDs: 14646.0 → "14646" → "Customer 14646"
    customer_ids = top_spenders["Customer ID"].astype(int).astype(str)
    customer_labels = ["Customer " + cid for cid in customer_ids]

    return jsonify({
        "labels": customer_labels,
        "data":   top_spenders["TotalRevenue"].round(2).tolist(),
    })


# =============================================================================
# API Endpoint: Monthly Order Volume
# =============================================================================

@app.route("/api/monthly-orders")
def monthly_orders():
    """
    Count the number of unique orders placed each month.

    Returns JSON:
        labels — year-month strings, e.g. ["2009-12", "2010-01", ...]
        data   — count of unique invoices per month
    """
    # Count unique invoices per month
    orders_per_month = (
        df.groupby("YearMonth")["Invoice"]
        .nunique()
        .reset_index()
        .rename(columns={"Invoice": "Orders"})
    )

    # Sort chronologically
    orders_per_month.sort_values("YearMonth", inplace=True)

    return jsonify({
        "labels": orders_per_month["YearMonth"].tolist(),
        "data":   orders_per_month["Orders"].tolist(),
    })


@app.route("/api/dataset-info")
def dataset_info():
    """
    Return basic metadata about the cleaned dataset.

    This gives a quick overview of what data is loaded in memory —
    useful for display in an "About this dataset" card on the dashboard.

    Returns JSON:
        total_rows    — number of rows after cleaning
        total_columns — number of columns in the cleaned DataFrame
        date_from     — earliest transaction date (YYYY-MM-DD)
        date_to       — latest transaction date (YYYY-MM-DD)
        total_countries — number of unique countries in the data
    """
    # Count rows and columns
    total_rows    = len(df)
    total_columns = len(df.columns)

    # Find the earliest and latest dates in the dataset
    date_from = df["InvoiceDate"].min().strftime("%Y-%m-%d")
    date_to   = df["InvoiceDate"].max().strftime("%Y-%m-%d")

    # Count how many unique countries appear
    total_countries = int(df["Country"].nunique())

    return jsonify({
        "total_rows":      total_rows,
        "total_columns":   total_columns,
        "date_from":       date_from,
        "date_to":         date_to,
        "total_countries": total_countries,
    })


# =============================================================================
# Start the development server
# =============================================================================

if __name__ == "__main__":
    debug = os.getenv("FLASK_DEBUG", "True").lower() in ("true", "1", "yes")
    port  = int(os.getenv("FLASK_PORT", "5000"))
    app.run(debug=debug, port=port)
