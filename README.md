# E-Commerce Intelligence — Sales Analytics Dashboard

A full-stack web analytics dashboard built on the **Online Retail II (UCI)** dataset. It combines a Python/Flask data processing backend with an interactive, dark-themed frontend to deliver real-time sales insights through eight interactive charts and four live KPI metrics. An **AI-powered RAG chatbot** enables natural-language Q&A over the analyzed data.

---

## Table of Contents

- [Overview](#overview)
- [Project Structure](#project-structure)
- [Technology Stack](#technology-stack)
- [Dataset](#dataset)
- [Data Pipeline](#data-pipeline)
- [API Reference](#api-reference)
- [Frontend Features](#frontend-features)
- [AI Chatbot (RAG)](#ai-chatbot-rag)
- [Installation & Setup](#installation--setup)
- [Running the Dashboard](#running-the-dashboard)
- [Screenshots](#screenshots)

---

## Overview

The dashboard answers key business questions about an online retail operation:

- What is the overall revenue, order volume, and customer base?
- How does revenue trend month over month?
- Which products generate the most sales and revenue?
- Which countries (outside the UK) are the largest international markets?
- When do customers shop — which days of the week and hours of the day peak?
- Who are the top high-value customers?

All data is processed server-side by Flask and served to the frontend as JSON via a REST API.

An **AI Analytics Assistant** (RAG chatbot) lets users ask natural-language questions about the analyzed data and receive accurate, data-driven answers powered by DeepSeek LLM and Google Gemini embeddings.

---

## Project Structure

```
big data/
│
├── data/
│   └── online_retail_II.csv        # Raw dataset (~95 MB, 1M+ rows)
│
├── chatbot/                         # 🤖 AI RAG Chatbot Module (separate package)
│   ├── __init__.py                 # Package init
│   ├── data_collector.py           # Fetches & formats all dashboard API data
│   ├── rag_engine.py               # Core RAG engine (embeddings, FAISS, LLM)
│   ├── routes.py                   # Flask Blueprint with chatbot API endpoints
│   └── faiss_index/                # Persisted FAISS vector database (auto-created)
│
├── templates/
│   └── index.html                  # Main HTML template (markup only)
│
├── static/
│   ├── css/
│   │   ├── styles.css              # Dashboard styles: variables, layout, animations
│   │   └── chatbot.css             # Chatbot UI styles (glassmorphism theme)
│   └── js/
│       ├── app.js                  # Dashboard logic: charts, clock, particles, etc.
│       └── chatbot.js              # Chatbot frontend: UI injection, messaging, API calls
│
├── app.py                          # Flask backend — data cleaning + API endpoints
├── requirements.txt                # Python dependencies
└── README.md
```

---

## Technology Stack

### Backend
| Technology | Purpose |
|---|---|
| **Python 3.13** | Runtime |
| **Flask 3.x** | Web framework and REST API server |
| **Pandas** | Data loading, cleaning, and aggregation |
| **NumPy** | Numerical computation |
| **openpyxl** | Excel file support (included for compatibility) |

### Frontend
| Technology | Purpose |
|---|---|
| **HTML5** | Semantic markup |
| **Vanilla CSS** | Layout, animations, dark/light theme |
| **Vanilla JavaScript (ES6+)** | All interactivity, no frameworks |
| **Chart.js 4.4** | Interactive chart rendering |
| **Google Fonts — Inter** | Typography |

### AI Chatbot (RAG Pipeline)
| Technology | Purpose |
|---|---|
| **LangChain** | RAG orchestration framework |
| **FAISS (faiss-cpu)** | Vector database for similarity search |
| **Google Gemini Embeddings** | Text embedding model (`embedding-001`) |
| **DeepSeek v4 Flash** | LLM for generating answers (via OpenAI-compatible API) |
| **LangChain Text Splitters** | Document chunking for optimal retrieval |

### Architecture
The frontend communicates with the backend entirely through `fetch()` calls to `/api/*` endpoints that return JSON. Flask also uses `render_template` to serve the single HTML page, which then loads external CSS and JS via Flask's `url_for` static file routing. The chatbot module is a separate Flask Blueprint registered on `/api/chatbot/*`.

---

## Dataset

**Online Retail II** — UCI Machine Learning Repository  
([Kaggle mirror](https://www.kaggle.com/datasets/mashlyn/online-retail-ii-uci))

| Column | Description |
|---|---|
| `Invoice` | Unique transaction identifier (prefixed with `C` for cancellations) |
| `StockCode` | Product code |
| `Description` | Product name |
| `Quantity` | Units purchased per transaction line |
| `InvoiceDate` | Transaction timestamp |
| `Price` | Unit price in GBP (£) |
| `Customer ID` | Unique customer identifier |
| `Country` | Customer's country |

**Raw size:** ~1,067,371 rows · **Post-cleaning:** ~779,425 rows

---

## Data Pipeline

All cleaning and feature engineering runs once on server startup.

**Steps applied in order:**

1. Load CSV with `parse_dates=["InvoiceDate"]`
2. Drop exact duplicate rows
3. Remove rows where `Customer ID` is null
4. Filter out cancellations (Invoice starts with `'C'`)
5. Remove rows where `Quantity ≤ 0` or `Price ≤ 0`
6. Compute derived columns:

| Derived Column | Formula / Source |
|---|---|
| `TotalRevenue` | `Quantity × Price` |
| `Month` | `InvoiceDate.dt.month` |
| `Year` | `InvoiceDate.dt.year` |
| `YearMonth` | Period string e.g. `"2010-12"` |
| `DayOfWeek` | Day name e.g. `"Monday"` |
| `Hour` | Hour of day `0–23` |

---

## API Reference

All endpoints return `Content-Type: application/json`.

### Dashboard Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/` | Serves the dashboard HTML page |
| `GET` | `/api/kpis` | Total Revenue, Orders, Customers, Avg Order Value |
| `GET` | `/api/monthly-revenue` | Revenue grouped by year-month |
| `GET` | `/api/top-products` | Top 10 products by total quantity sold |
| `GET` | `/api/top-products-revenue` | Top 10 products by total revenue |
| `GET` | `/api/revenue-by-country` | Top 10 countries by revenue (UK excluded) |
| `GET` | `/api/sales-by-weekday` | Revenue per day of the week (Mon → Sun) |
| `GET` | `/api/sales-by-hour` | Revenue per hour of the day |
| `GET` | `/api/top-customers` | Top 10 customers by total revenue |
| `GET` | `/api/monthly-orders` | Unique order count per month |

### Chatbot Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/chatbot/status` | Check if data has been ingested into the vector store |
| `POST` | `/api/chatbot/ingest` | Trigger data ingestion (fetches all dashboard data, embeds, stores in FAISS) |
| `POST` | `/api/chatbot/ask` | Send a question and get an AI-powered answer with sources |

### Example Response — `/api/kpis`
```json
{
  "total_revenue": 17374804.27,
  "total_orders": 36969,
  "total_customers": 5878,
  "avg_order_value": 469.98
}
```

### Example Response — `/api/chatbot/ask`
```json
{
  "answer": "The total revenue is £17,374,804.27 across 36,969 orders from 5,878 unique customers.",
  "sources": ["Key Performance Indicators (KPIs)", "Dashboard Overview"]
}
```

---

## Frontend Features

### Design System
- **Dark theme by default** — background `#0a0a0f`, cards `#12121f`, panels `#1a1a2e`
- **Light/Dark toggle** — one-click switch with smooth CSS variable transitions
- **Typography** — Inter (Google Fonts) across all weights
- **CSS custom properties** — all colours, spacing, and borders driven by `:root` variables

### Loading Screen
A full-screen overlay with a spinning indicator and animated progress bar is shown while all 9 API calls run in parallel. It fades out once every request resolves.

### Hero Section
- Gradient title (blue → purple → pink) using `-webkit-background-clip`
- Pulsing radial glow animation behind the title
- Floating particle canvas drawn with the HTML5 Canvas API (60 animated dots)
- Live clock updating every second

### KPI Cards
- 4-column responsive grid (collapses to 2-col on tablet, 1-col on mobile)
- Numbers count up from 0 to their final value with an ease-out cubic animation on load
- Hover effect: `translateY(-5px)` lift with brightened box shadow
- Colour-coded left border per card

### Charts (Chart.js)
| Chart | Type | Colour Scheme |
|---|---|---|
| Monthly Revenue Trend | Line with gradient fill | Blue |
| Top 10 Products by Quantity | Horizontal bar | Purple → Pink gradient |
| Top 10 Products by Revenue | Horizontal bar | Orange → Yellow gradient |
| Revenue by Country | Vertical bar | Teal |
| Sales by Day of Week | Vertical bar | Per-day colour palette |
| Sales by Hour of Day | Area line | Yellow |
| Top Customers by Revenue | Horizontal bar | Pink → Purple gradient |
| Monthly Order Volume | Dashed line with markers | Indigo |

All charts:
- Animate in on scroll via **IntersectionObserver** (fade + slide up)
- Use dark-mode grid lines (`rgba(255,255,255,0.06)`) and white axis labels
- Have custom-styled tooltips matching each chart's accent colour

### Navigation
- Fixed left sidebar with icon links that highlight the active section on scroll
- On screens ≤ 768 px: sidebar collapses to a bottom navigation bar

---

## AI Chatbot (RAG)

### Overview
The AI Analytics Assistant is a **Retrieval-Augmented Generation (RAG)** chatbot that lets users ask natural-language questions about the dashboard's analyzed data.

### How It Works
1. **Ingest** — Click the "⚡ Ingest Data" button in the chat window. The system fetches data from all 9 dashboard API endpoints, converts them to human-readable text, splits them into chunks, embeds them using Google Gemini, and stores them in a FAISS vector database.
2. **Ask** — Type a question. The system retrieves the most relevant data chunks via similarity search, builds a context-aware prompt, and sends it to the DeepSeek LLM for a data-driven answer.
3. **Sources** — Each answer includes source tags showing which data categories were used.

### Architecture
```
User Question
      │
      ▼
┌──────────────┐     ┌────────────────────┐
│  Frontend JS │────▶│ Flask Blueprint    │
│  (chatbot.js)│◀────│ /api/chatbot/*     │
└──────────────┘     └────────┬───────────┘
                              │
                    ┌─────────▼──────────┐
                    │   RAG Engine       │
                    │  (rag_engine.py)   │
                    ├────────────────────┤
                    │ 1. FAISS Retrieval │
                    │ 2. Context Build   │
                    │ 3. DeepSeek LLM    │
                    └─────────┬──────────┘
                              │
              ┌───────────────┼───────────────┐
              ▼               ▼               ▼
        ┌──────────┐   ┌───────────┐   ┌──────────┐
        │  FAISS   │   │  Gemini   │   │ DeepSeek │
        │ Vector DB│   │ Embedding │   │   LLM    │
        └──────────┘   └───────────┘   └──────────┘
```

### Modularity
The chatbot is fully separated from the main dashboard code:
- **`chatbot/__init__.py`** — Package init
- **`chatbot/data_collector.py`** — Data collection and formatting
- **`chatbot/rag_engine.py`** — Core RAG logic (embeddings, FAISS, LLM)
- **`chatbot/routes.py`** — Flask Blueprint with API endpoints
- **`static/js/chatbot.js`** — Frontend chat UI and API integration
- **`static/css/chatbot.css`** — Chat window styles

### Example Questions
- "What is the total revenue?"
- "Which product generates the most revenue?"
- "What are the peak shopping hours?"
- "Which country outside the UK has the highest sales?"
- "How many unique customers are there?"

---

## Installation & Setup

### Prerequisites
- Python 3.10 or higher
- The dataset file placed at `data/online_retail_II.csv`

### 1. Clone or download the project

```bash
cd "/path/to/big data"
```

### 2. Create a virtual environment

```bash
python3 -m venv venv
```

### 3. Activate the virtual environment

```bash
# Linux / macOS
source venv/bin/activate

# Windows
venv\Scripts\activate
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

`requirements.txt` contains:
```
flask
pandas
numpy
openpyxl
langchain
langchain-community
langchain-openai
langchain-google-genai
langchain-text-splitters
faiss-cpu
requests
```

---

## Running the Dashboard

```bash
python app.py
```

Open your browser at:

```
http://localhost:5000
```

The terminal will print progress as the data pipeline runs:

```
🚀 Starting data pipeline...
📦 Loading dataset...
   Raw rows: 1,067,371
   Cleaned rows: 779,425
✅ Data ready!

 * Running on http://127.0.0.1:5000
```

Once the server is ready, the dashboard loads the hero section immediately and fetches all chart data in parallel. The loading screen disappears automatically once all requests complete.

### Using the AI Chatbot
1. Click the **🤖** floating button in the bottom-right corner
2. Click **⚡ Ingest Data** to load all dashboard data into the AI knowledge base
3. Wait for the success confirmation
4. Ask any question about your e-commerce data!

> **Note:** The first request may take a few seconds depending on your machine, as ~95 MB of CSV data is loaded and cleaned into memory. Subsequent page loads are instant.

---

## Screenshots

> Hero section with gradient title, KPI cards, and monthly revenue trend.

The dashboard defaults to dark mode. The light/dark toggle button (🌙 / ☀️) is fixed in the top-right corner and switches themes instantly. The AI chatbot (🤖) button pulses in the bottom-right corner.
