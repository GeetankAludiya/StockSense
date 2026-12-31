"""Shared setup and evaluation for the StockSense notebooks."""

from pathlib import Path

import numpy as np
import pandas as pd

NOTEBOOKS = Path(__file__).resolve().parent
PROCESSED_DIR = NOTEBOOKS / "processed_data"
RESULTS_DIR = NOTEBOOKS.parent / "model_results"

SERVER = "GEETANK_ALUDIYA"
DATABASE = "StockSence"
DRIVER = "ODBC Driver 18 for SQL Server"

TRAIN_END = pd.Timestamp("2025-06-30")
TEST_START = pd.Timestamp("2025-10-01")
VALIDATION_MONTHS = pd.date_range(
    TRAIN_END + pd.Timedelta(days=1), TEST_START, freq="MS", inclusive="left"
)
TEST_MONTHS = pd.date_range(TEST_START, periods=3, freq="MS")


def connect_database(server=SERVER, database=DATABASE, driver=DRIVER):
    """Use Windows authentication. Only notebooks reading SQL need the driver."""
    from sqlalchemy import create_engine, text
    from sqlalchemy.engine import URL

    connection = (
        f"DRIVER={{{driver}}};SERVER={server};DATABASE={database};"
        "Trusted_Connection=yes;Encrypt=yes;TrustServerCertificate=yes;"
    )
    url = URL.create("mssql+pyodbc", query={"odbc_connect": connection})
    engine = create_engine(url)
    with engine.connect() as conn:
        name, host = conn.execute(text("SELECT DB_NAME(), @@SERVERNAME")).one()
    print(f"Connected to {name} on {host}")
    return engine


def forecast_dates(month):
    """The source covers days 1 to 28. Determine dates before seeing actuals."""
    start = pd.Timestamp(month)
    if not start.is_month_start:
        raise ValueError("A forecast must start on the first of the month.")
    return pd.date_range(start, periods=28, freq="D")


def load_daily(*, include_test=False):
    """Keep calendar gaps. Only the final evaluation requests the last three months."""
    end = forecast_dates(TEST_MONTHS[-1])[-1] if include_test else TEST_START - pd.Timedelta(days=1)
    calendar = pd.date_range("2024-01-01", end)
    daily = pd.read_csv(
        PROCESSED_DIR / "daily_demand.csv", index_col="order_date", parse_dates=True,
        nrows=len(calendar),
    ).asfreq("D")
    if not daily.index.equals(calendar) or not np.array_equal(
        daily["total_quantity"].notna(), calendar.day <= 28
    ):
        raise ValueError("Daily coverage changed. Review the dates and forecasting horizon.")
    return daily


def load_categories(daily):
    """Validate the category rows and return each month's mean over its 28 recorded days."""
    categories = pd.read_csv(
        PROCESSED_DIR / "category_demand.csv", index_col="order_date",
        parse_dates=True, nrows=len(daily),
    )
    observed = daily["total_quantity"].notna()
    if (not categories.index.equals(daily.index) or categories.shape[1] != 16
            or not categories.notna().eq(observed, axis="index").all().all()
            or not categories.sum(axis=1, min_count=1).equals(daily["total_quantity"])
            or not categories.resample("MS").count().eq(28).all().all()):
        raise ValueError("Category coverage or daily totals differ from recorded demand.")
    return categories.resample("MS").mean().rename_axis(index="Month", columns="Category")


def read_product_panel(filename, expected_months):
    """Read only the requested monthly prefix and verify count data."""
    panel = pd.read_csv(
        PROCESSED_DIR / filename, index_col=0, parse_dates=True, nrows=len(expected_months)
    )
    values = panel.to_numpy(dtype=float)
    if (not panel.index.equals(expected_months) or not panel.columns.is_unique
            or not np.isfinite(values).all() or (values < 0).any() or (values % 1 != 0).any()):
        raise ValueError(f"Unexpected product dates, keys or counts in {filename}.")
    return panel.rename_axis(index="Month", columns="Product")


def evaluate_forecast(actual, predicted):
    """Score aligned series. Positive bias means an overforecast in the target's units."""
    if not actual.index.equals(predicted.index) or not actual.index.is_unique:
        raise ValueError("Actual and predicted dates must match and be unique.")
    y = actual.to_numpy(dtype=float)
    y_hat = predicted.to_numpy(dtype=float)
    if not len(y) or not np.isfinite(y).all() or not np.isfinite(y_hat).all():
        raise ValueError("Each date needs a finite actual and a finite forecast.")

    errors = y_hat - y
    absolute = np.abs(errors)
    mse = np.mean(errors ** 2)
    nonzero = y != 0
    volume = np.abs(y).sum()
    return {
        "MAE": absolute.mean(),
        "MSE": mse,
        "RMSE": np.sqrt(mse),
        "MAPE (%)": 100 * np.mean(absolute[nonzero] / np.abs(y[nonzero])) if nonzero.any() else np.nan,
        "WAPE (%)": 100 * absolute.sum() / volume if volume else np.nan,
        "Bias": errors.mean(),
    }


def score_models(predictions):
    """Score all model columns against the same Actual column."""
    if not predictions.columns.is_unique or len(predictions.columns) < 2:
        raise ValueError("Supply Actual and at least one uniquely named forecast.")
    rows = {
        model: evaluate_forecast(predictions["Actual"], predictions[model])
        for model in predictions.columns.drop("Actual")
    }
    return pd.DataFrame.from_dict(rows, orient="index").rename_axis("Model").sort_values("MAE")


def check_validation(predictions, daily):
    """Reject partial months, out-of-order rows and different actuals."""
    dates = pd.DatetimeIndex([d for m in VALIDATION_MONTHS for d in forecast_dates(m)])
    if not predictions.index.equals(dates):
        raise ValueError("Expected all 84 validation dates in chronological order.")
    if not np.array_equal(predictions["Actual"], daily.loc[dates, "total_quantity"]):
        raise ValueError("Validation actuals differ from daily demand.")


def save_validation(family, predictions, daily):
    """Save full precision for later comparisons. Round only the displayed table."""
    check_validation(predictions, daily)
    scores = score_models(predictions)
    RESULTS_DIR.mkdir(exist_ok=True)
    predictions.to_csv(RESULTS_DIR / f"{family}_predictions.csv", index_label="order_date")
    scores.to_csv(RESULTS_DIR / f"{family}_results.csv")
    return scores


def best_baseline(daily):
    """Re-score Notebook 5 predictions to get the lowest MAE on matching dates."""
    path = RESULTS_DIR / "baseline_predictions.csv"
    if not path.is_file():
        raise FileNotFoundError("Run Notebook 5 first to export the baseline predictions.")
    predictions = pd.read_csv(path, index_col="order_date", parse_dates=True)
    check_validation(predictions, daily)
    return score_models(predictions).iloc[0]
