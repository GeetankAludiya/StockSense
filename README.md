# StockSense

**End-to-end retail demand forecasting, revenue scenario planning, and inventory risk analysis** built with Python, SQL Server, scikit-learn, statsmodels, XGBoost, and Streamlit.

![Python 3.13](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![Streamlit 1.69](https://img.shields.io/badge/Streamlit-1.69-FF4B4B?logo=streamlit&logoColor=white)
![scikit-learn 1.10](https://img.shields.io/badge/scikit--learn-1.10-F7931E?logo=scikitlearn&logoColor=white)
![Git LFS](https://img.shields.io/badge/Storage-Git%20LFS-blue?logo=git&logoColor=white)
![Tests](https://img.shields.io/badge/Unit%20Tests-25%20passing-2EA043)

StockSense forecasts recorded sales for **January 1–28, 2026** from two years of historical data (**January 2024 – December 2025**, 672 observed dates) across three granularities: **Business**, **16 categories**, and **8,000 products**. The local Streamlit dashboard lets you adjust selling price, available stock, and safety stock to evaluate shortage exposure, stock cover, and suggested order quantities—without modifying the underlying database.

![StockSense seven-day business forecast and monthly sales comparison](Plot/StockSense_app.png)

## Table of Contents

- [Key Features](#key-features)
- [Architecture & Pipeline](#architecture--pipeline)
- [Quick Start](#quick-start)
- [Using the Dashboard](#using-the-dashboard)
- [Forecasting Methodology](#forecasting-methodology)
- [Evaluation & Benchmark Results](#evaluation--benchmark-results)
- [Planning & Scenario Assumptions](#planning--scenario-assumptions)
- [Project Structure](#project-structure)
- [Rebuild, Reproduce & Verify](#rebuild-reproduce--verify)
- [Limitations & Scope](#limitations--scope)

## Key Features

- **Multi-level forecasting** — Daily and 28-day forecasts for the whole business, 16 product categories (reconciled to business totals), and 8,000 individual products.
- **Interactive scenario planning** — Adjust selling price (INR), available stock, and safety stock in real time to inspect *potential revenue*, *revenue with current stock*, *revenue at risk*, *stock cover*, and *suggested order* quantities.
- **Three-page Streamlit dashboard** — Dedicated **Forecast**, **Sales history**, and **Model performance** views with Units/Revenue toggles, compact Indian numbering (`K`, `L`, `Cr`), and tooltips.
- **Offline-ready startup** — Prebuilt artifacts in [`model_results/app/`](model_results/app/) launch the dashboard without requiring a live SQL Server instance (and rebuild automatically if missing).
- **SQL data-quality suite** — 11 SQL Server scripts in [`SQL Querys/`](SQL%20Querys/) covering primary/foreign keys, cardinality, data types, nulls/duplicates, ranges, granularity, categorical checks, and analytical views.
- **Transparent benchmarking & automated tests** — Out-of-sample expanding-window validation across baseline, smoothing, statistical, and ML models, backed by 25 passing unit tests in [`tests/`](tests/).

## Architecture & Pipeline

```mermaid
flowchart LR
    A["Raw CSV Data\n(Dataset/)"] --> B["SQL Server\nValidation & Views\n(SQL Querys/)"]
    B --> C["Prepared Panels\n(Notebooks/processed_data/)"]
    C --> D["Research & Evaluation\n(Notebooks 1–9)"]
    D --> E["Artifact Builder\n(prepare_app.py)"]
    A -->|"inventory.csv\nwarehouse context"| E
    E --> F["Prebuilt Artifacts\n(model_results/app/)"]
    F --> G["Streamlit Dashboard\n(app.py)"]
```

## Quick Start

### Option 1: Fresh checkout (PowerShell, Python 3.13)

Because CSV datasets are stored with **Git LFS**, pull LFS objects before running the app:

```powershell
git clone https://github.com/GeetankAludiya/StockSense.git
cd StockSense
git lfs pull

py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -B -m streamlit run app.py
```

Open [http://127.0.0.1:8501](http://127.0.0.1:8501) in your browser if it does not open automatically. The server listens on localhost (`127.0.0.1`).

### Option 2: Windows launcher (existing environment)

Double-click [`Start StockSense.cmd`](Start%20StockSense.cmd) (or open [http://127.0.0.1:8501](http://127.0.0.1:8501) if already running). Keep the terminal window open while using the app; press `Ctrl+C` there to stop it.

> [!NOTE]
> The prebuilt files in [`model_results/app/`](model_results/app/) let the app start without a running SQL Server. On first run, missing artifacts are rebuilt automatically.

## Using the Dashboard

| Page | What it does |
|---|---|
| **Forecast** | Select **Business**, **Category**, or **Product** (searchable by name or ID). Choose **7**, **14**, **28**, or a custom **1–28 days** and click **Run forecast**. Toggle between **Units** and **Revenue**, inspect the **Daily forecast** table below, and compare recorded **Monthly sales** (defaults to Oct–Dec 2025; selectable across Jan 2024–Dec 2025 with combined totals). Changing months does not alter the forecast, and changing scenario price does not alter recorded revenue. |
| **Sales history** | Filter by date range and series to inspect historical quantities, post-discount revenue, weighted selling price, and daily records with Units/Revenue toggles on both charts. |
| **Model performance** | Compare horizon-level errors across the three October–December 2025 monthly forecasts and inspect the original validation vs. holdout test table. MAE measures the average miss size; positive bias indicates overforecasting. Score units vary across levels. |
| **Export CSV** | Downloads the active page's data. On **Forecast**, exports daily records for selected months plus separate forecast rows (clear the month selection to export only the forecast). Scenario totals appear once on the first forecast row to prevent double counting. Browser edits never write back to the database or create purchase orders. |

## Forecasting Methodology

All 24 observed months contain only **days 1–28** (672 observed dates total). Month-end calendar gaps are preserved rather than imputed, and products with no sales on an observed date record zero units. Charts and monthly totals format values as **K** (thousands), **L** (lakhs), and **Cr** (crores) — e.g., `9,323` units displays as `9.3K` and `₹4,34,000` displays as `₹4.34L` — while tooltips retain full precision.

### Daily model (`Notebooks/daily_forecast.py`)

For each historical day, the training target is the percentage above or below that completed month's daily mean, removing scale differences between quiet and peak months. Every predictor uses **earlier months only** (no future leakage):

- Available 7-, 14-, and 28-calendar-day lags
- Same date one month and one year earlier
- Three-month rolling average for that calendar day-of-month
- Recent same-weekday averages and variability

Unavailable lag effects default to neutral, and missing month-end days are never treated as zero sales. Predictors are standardized and fitted with **Ridge regression** (penalty = `0.25 × training row count`, selected on July–September 2025 using mean daily error across 7-, 14-, and 28-day horizons). Daily relative estimates are scaled to the established 28-day volume to preserve monthly seasonality, and each horizon sums its first `N` days.

For example, the Business **January 1–7, 2026** forecast totals **7,652.20 units** (daily range: **1,085.78** to **1,099.57**), and those exact seven values open the 14-day and 28-day forecasts.

### Forecasting levels

| Level | Method |
|---|---|
| **Business** (`1` series) | Daily Ridge pattern scaled with seasonal growth: January 2025 (`27,393` units) × Q4 YoY growth (`131,971 / 118,309` = `1.1155`) = **`30,556.27`** expected units for January 1–28, 2026. |
| **Category** (`16` series) | Category-specific daily Ridge regressions with proportional adjustments so daily category sums reconcile to total business demand while preserving each category's 28-day forecast. |
| **Product** (`8,000` series) | Global Poisson regression predicting each item's 28-day volume from lagged sales, recent 3-month mean, active-month fraction, trend, and month indicators. Individual products inherit their category's daily profile due to sparse daily counts; independent product forecasts may sum to a different total. |

## Evaluation & Benchmark Results

### 1. Daily app backtest (October–December 2025, 84 test days)

For each monthly opening in October–December 2025, models were refitted using prior history only. See [`business_daily_check.csv`](model_results/app/business_daily_check.csv) and [`horizons.csv`](model_results/app/horizons.csv).

| Business error measure (units) | Daily model | Flat forecast |
|---|---:|---:|
| MAE per day, days 1–7 | 38.45 | 38.68 |
| MAE of 7-day total | 73.22 | 71.09 |
| MAE per day, days 1–28 | 41.56 | 40.86 |

Daily variation is modest and accuracy vs. a flat seasonal-growth baseline is mixed—small day-to-day differences lie well within historical forecast error, so estimates should **not** be used to pinpoint exact peak days.

### 2. Business validation leaders by model family (July–September 2025)

| Model family | Top validation model | MAE (units/day) | RMSE | WAPE (%) | Bias | Source |
|---|---|---:|---:|---:|---:|---|
| Baseline | `Seasonal_Mean_Growth` | 35.22 | 44.61 | 3.43 | +10.04 | [`baseline_results.csv`](model_results/baseline_results.csv) |
| Exponential Smoothing | `Holt_Winters` | 35.97 | 45.22 | 3.50 | +13.49 | [`smoothing_results.csv`](model_results/smoothing_results.csv) |
| Statistical (ARIMA/SARIMAX) | `SARIMAX` | 32.77 | 43.96 | 3.19 | −11.81 | [`statistical_results.csv`](model_results/statistical_results.csv) |
| Machine Learning | `Ridge_tuned` | 32.05 | 42.11 | 3.12 | −3.12 | [`ml_results.csv`](model_results/ml_results.csv) |

### 3. Validation winners vs. holdout test reference (October–December 2025)

| Level and score unit | Validation winner | Val MAE | Test MAE | Reference Test MAE |
|---|---|---:|---:|---:|
| Business (units/day) | `Ridge_tuned` | 32.05 | 66.18 | **40.86** (`Seasonal_Mean_Growth`) |
| Category (units/category/day) | `Lasso_fixed` | 1.30 | 3.22 | **2.56** (`Seasonal_Mean_Growth`) |
| Product (units/product/28 days) | `Global_Poisson` | 1.6882 | 2.0787 | **2.0778** (`Growth_equal`) |

Source files: [`selection.json`](model_results/evaluation/selection.json), [`validation_scores.csv`](model_results/evaluation/validation_scores.csv), [`test_scores.csv`](model_results/evaluation/test_scores.csv), and [`selected_vs_reference.csv`](model_results/evaluation/selected_vs_reference.csv). Because the seasonal-growth reference outperformed Ridge and Lasso on the October–December holdout, the production app incorporates that comparison in its forecasting strategy. New future months are needed for an independent forward accuracy estimate.

## Planning & Scenario Assumptions

- **Selling price & INR revenue** — Defaults to October–December 2025 net sales divided by units for the selected series (e.g., `₹4,295.75` at the business level). Returned sales remain in the order month. Changes affect the scenario revenue only; future refunds, discount shifts, expenses, and price elasticity are excluded.
- **Revenue metrics** — `Potential revenue = forecast demand × price`, `Revenue with current stock = min(demand, available stock) × price`, and `Revenue at risk = potential − with current stock`. Calculations use unrounded demand; UI labels display rounded values.
- **Available stock & safety stock** — Pre-populated with illustrative defaults (~14 days and ~7 days of cover). Replace with verified inventory figures. Where unambiguous, the latest warehouse snapshot reading is shown separately under the chart; a single warehouse reading does not establish total network inventory.
- **Stock cover & risk flags** — Tracks cumulative daily demand (estimating fractional final-day coverage on stockout, or displaying a lower bound when fully covered). **High** flags demand exceeding stock; **Buffer low** flags stock covering demand but falling below safety stock afterward. Neither is a calibrated probability.
- **Suggested order** — `max(0, ceil(forecast demand + safety stock − available stock))`. Assumes zero open purchase orders, no backorders, and zero lead time. Business and category totals pool distinct SKUs—verify SKU and warehouse location before acting.

## Project Structure

```text
StockSense/
├── app.py                        # Three-page Streamlit dashboard
├── planning.py                   # Revenue, stock cover, risk flag & order logic
├── prepare_app.py                # Reconciles data, fits models & builds app artifacts
├── styles.css                    # Custom dark-theme styling for Streamlit
├── Start StockSense.cmd          # Windows one-click launcher
├── requirements.txt              # Pinned Python 3.13 dependencies
├── .streamlit/config.toml        # Streamlit local server & dark theme settings
├── Dataset/                      # Raw source CSVs (orders, order_items, inventory, etc. via LFS)
├── SQL Querys/                   # 11 SQL Server validation scripts & views (1–11)
├── Notebooks/
│   ├── 1_Check_Connectivity.ipynb
│   ├── 2_Exploratory_Data_Analysis.ipynb
│   ├── 3_Time_Series_Preparation.ipynb
│   ├── 4_Statistical_Analysis.ipynb
│   ├── 5_Baseline_Forecasting.ipynb
│   ├── 6_Exponential_Smoothing.ipynb
│   ├── 7_ARIMA_and_SARIMA.ipynb
│   ├── 8_ML_Forecasting.ipynb
│   ├── 9_Model_Evaluation.ipynb
│   ├── Daily_Quantity_by_Month_2024_2025.ipynb
│   ├── stocksense.py             # Shared SQL connection, data loaders & metrics
│   ├── forecast_models.py        # Core statistical & ML forecasting functions
│   ├── daily_forecast.py         # Daily Ridge profile model
│   └── processed_data/           # Prepared daily, category & product CSV panels
├── model_results/
│   ├── app/                      # Prebuilt dashboard artifacts (CSV, JSON, Parquet)
│   ├── evaluation/               # Validation/test scorecards & selection.json
│   └── *.csv                     # Model-family predictions & metrics
├── Plot/                         # EDA, diagnostic, model comparison & app screenshots
└── tests/
    ├── test_app.py               # Dashboard, scenario, export & reconciliation tests
    ├── test_evaluation.py        # Expanding-window evaluation & selection tests
    └── test_validation.py        # Metric, alignment & model validation tests
```

## Rebuild, Reproduce & Verify

### Rebuild dashboard artifacts & run automated tests

```powershell
.\.venv\Scripts\python.exe -B prepare_app.py
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
```

Latest verification: **25 unit tests passing** across `test_app.py`, `test_evaluation.py`, and `test_validation.py`.

[`prepare_app.py`](prepare_app.py) consumes four local exports built from [`SQL Querys/10. Views.sql`](SQL%20Querys/10.%20Views.sql) (joining `orders`, `order_items`, and `products` for delivered, shipped, and returned orders) plus `Dataset/inventory.csv` for dated warehouse context, reconciles counts against Notebook 3, fits final models via [`forecast_models.py`](Notebooks/forecast_models.py), and writes outputs to [`model_results/app/`](model_results/app/).

### Reproduce notebook research

1. **Full pipeline from SQL Server** — Configure your local SQL Server details in [`Notebooks/stocksense.py`](Notebooks/stocksense.py) (uses Windows Authentication via `ODBC Driver 18 for SQL Server`), then run Notebooks **1–3**.
2. **From prepared CSVs** — With [`Notebooks/processed_data/`](Notebooks/processed_data/) already present, start at Notebook **4** or **5**, run **5–8** in order, and finish with [`9_Model_Evaluation.ipynb`](Notebooks/9_Model_Evaluation.ipynb) (preserving [`model_results/evaluation/selection.json`](model_results/evaluation/selection.json)).
3. Run `prepare_app.py` and the unit test command above.

## Limitations & Scope

- **Static dataset window** — Targets the supplied 2024–2025 dataset (forecasting January 2026). Extending to a new month requires updating the calendar, prepared exports, and evaluation windows together.
- **28-day month coverage** — Days 29–31 are absent from the source data and intentionally left as calendar gaps.
- **Daily granularity precision** — Historical day-to-day noise exceeds typical daily model swings; use forecasts for short-horizon volume planning rather than predicting exact peak days.
- **Scenario simplifications** — No lead time, incoming purchase orders, backorders, future discount schedules, cost of goods sold, or price elasticity modeling.

---

**Repository:** [GeetankAludiya/StockSense](https://github.com/GeetankAludiya/StockSense)
