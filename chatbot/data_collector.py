# =============================================================================
# chatbot/data_collector.py — Dashboard Data Collector
# =============================================================================
# This module fetches the analyzed data from every dashboard API endpoint
# and converts the raw JSON responses into human-readable text documents.
#
# These text documents are later embedded and stored in the FAISS vector
# database so the AI chatbot can search them when answering questions.
# =============================================================================

import requests


# The base URL of the Flask server (talks to itself internally)
BASE_URL = "http://127.0.0.1:5000"

# Each key is an API endpoint path, and each value is a human-readable
# description used as the "source" label in the vector store metadata.
API_ENDPOINTS = {
    "/api/kpis":                "Key Performance Indicators (KPIs)",
    "/api/monthly-revenue":     "Monthly Revenue Trend",
    "/api/top-products":        "Top 10 Products by Quantity Sold",
    "/api/top-products-revenue":"Top 10 Products by Revenue",
    "/api/revenue-by-country":  "Revenue by Country (excluding UK)",
    "/api/sales-by-weekday":    "Sales Revenue by Day of Week",
    "/api/sales-by-hour":       "Sales Revenue by Hour of Day",
    "/api/top-customers":       "Top 10 Customers by Revenue",
    "/api/monthly-orders":      "Monthly Order Volume",
}

# A paragraph that gives the AI general context about the dataset,
# so it can answer high-level questions even without a specific data match.
DATASET_OVERVIEW = (
    "This is an E-Commerce Sales Analytics Dashboard analyzing the "
    "Online Retail II dataset from UCI. The dataset contains transactions "
    "from a UK-based online retailer between December 2009 and December 2011. "
    "The data has been cleaned to remove cancellations, missing customer IDs, "
    "and invalid quantities/prices. Key analyses include: revenue trends, "
    "top products by quantity and revenue, geographic revenue distribution, "
    "temporal sales patterns (by weekday and hour), top customer analysis, "
    "and monthly order volume tracking. All monetary values are in GBP (£)."
)

# Maps each endpoint to a human-readable title used as the header
# when converting its data to text. This avoids repeating long strings
# inside the collect_all_data() function.
ENDPOINT_TITLES = {
    "/api/monthly-revenue":     "Monthly Revenue Trend (by Year-Month)",
    "/api/top-products":        "Top 10 Products by Quantity Sold",
    "/api/top-products-revenue":"Top 10 Products by Total Revenue",
    "/api/revenue-by-country":  "Top 10 Countries by Revenue (excluding United Kingdom)",
    "/api/sales-by-weekday":    "Sales Revenue by Day of Week",
    "/api/sales-by-hour":       "Sales Revenue by Hour of Day",
    "/api/top-customers":       "Top 10 Customers by Total Revenue",
    "/api/monthly-orders":      "Monthly Order Volume (unique orders per month)",
}

# Maps each endpoint to the formatting options for _format_labels_data().
# Keys: suffix (text after each value), is_currency (add £ and 2 decimals)
ENDPOINT_FORMAT_OPTIONS = {
    "/api/monthly-revenue":     {"is_currency": True},
    "/api/top-products":        {"suffix": " units"},
    "/api/top-products-revenue":{"is_currency": True},
    "/api/revenue-by-country":  {"is_currency": True},
    "/api/sales-by-weekday":    {"is_currency": True},
    "/api/sales-by-hour":       {"is_currency": True},
    "/api/top-customers":       {"is_currency": True},
    "/api/monthly-orders":      {"suffix": " orders"},
}


# =============================================================================
# Formatting Functions
# =============================================================================

def _format_kpis(data):
    """
    Format the KPI JSON response into a human-readable text summary.

    Example output:
        Key Performance Indicators (KPIs) Summary:
        - Total Revenue: £17,374,804.27
        - Total Orders: 36,969
        - Total Unique Customers: 5,878
        - Average Order Value: £469.98

    Args:
        data (dict): The JSON response from /api/kpis.

    Returns:
        str: A formatted multi-line text summary.
    """
    total_revenue   = data["total_revenue"]
    total_orders    = data["total_orders"]
    total_customers = data["total_customers"]
    avg_order_value = data["avg_order_value"]

    summary = (
        f"Key Performance Indicators (KPIs) Summary:\n"
        f"- Total Revenue: £{total_revenue:,.2f}\n"
        f"- Total Orders: {total_orders:,}\n"
        f"- Total Unique Customers: {total_customers:,}\n"
        f"- Average Order Value: £{avg_order_value:,.2f}\n"
    )

    return summary


def _format_labels_data(title, data, prefix="", suffix="", is_currency=False):
    """
    Format a labels/data JSON response into a numbered ranked list.

    Example output (is_currency=True):
        Top 10 Products by Revenue:
          1. REGENCY CAKESTAND 3 TIER: £277,656.25
          2. WHITE HANGING HEART T-LIGHT HOLDER: £184,231.10

    Example output (suffix=" units"):
        Top 10 Products by Quantity:
          1. WORLD WAR 2 GLIDERS ASSTD DESIGNS: 53,847 units

    Args:
        title       (str):  The heading text for this section.
        data        (dict): Must have "labels" (list) and "data" (list).
        prefix      (str):  Text to prepend before each value (default: "").
        suffix      (str):  Text to append after each value (default: "").
        is_currency (bool): If True, format values as £X,XXX.XX.

    Returns:
        str: A formatted multi-line ranked list.
    """
    lines = [f"{title}:\n"]

    # Pair each label with its corresponding value
    label_value_pairs = zip(data["labels"], data["data"])

    for rank, (label, value) in enumerate(label_value_pairs, start=1):
        # Choose the right number format based on the value type
        if is_currency:
            formatted_value = f"£{value:,.2f}"
        elif isinstance(value, float):
            formatted_value = f"{value:,.2f}"
        else:
            formatted_value = f"{value:,}"

        # Build the line: "  1. Product Name: £1,234.56"
        line = f"  {rank}. {label}: {prefix}{formatted_value}{suffix}\n"
        lines.append(line)

    return "".join(lines)


# =============================================================================
# Main Data Collection Function
# =============================================================================

def collect_all_data():
    """
    Fetch data from every dashboard API endpoint and convert each
    response into a plain-text document suitable for AI embedding.

    The function:
      1. Loops through all endpoints defined in API_ENDPOINTS
      2. Makes an HTTP GET request to each one
      3. Converts the JSON response to human-readable text
      4. Prepends a general dataset overview document
      5. Returns all documents as a list

    Returns:
        list[dict]: Each dict has two keys:
            - "text"   (str): The formatted text content
            - "source" (str): A human-readable label for this data source
    """
    documents = []

    for endpoint, description in API_ENDPOINTS.items():

        # --- Fetch the data from the endpoint ---
        try:
            response = requests.get(f"{BASE_URL}{endpoint}", timeout=15)
            response.raise_for_status()
            data = response.json()
        except requests.RequestException as error:
            print(f"⚠️  Failed to fetch {endpoint}: {error}")
            continue  # Skip this endpoint and move to the next one

        # --- Convert JSON to human-readable text ---
        if endpoint == "/api/kpis":
            # KPIs have a unique format, use the dedicated formatter
            text = _format_kpis(data)
        elif endpoint in ENDPOINT_TITLES:
            # All other endpoints use the generic labels/data formatter
            title   = ENDPOINT_TITLES[endpoint]
            options = ENDPOINT_FORMAT_OPTIONS.get(endpoint, {})
            text    = _format_labels_data(title, data, **options)
        else:
            # Fallback for any unexpected endpoint
            text = f"{description}:\n{data}\n"

        # Add the formatted text as a document
        documents.append({"text": text, "source": description})

    # --- Prepend the dataset overview for general context ---
    if documents:
        overview_doc = {"text": DATASET_OVERVIEW, "source": "Dashboard Overview"}
        documents.insert(0, overview_doc)

    return documents
