"""Fit the final StockSense models and publish read-only inputs for the local app."""

import json
from pathlib import Path

import numpy as np
import pandas as pd

from Notebooks import forecast_models as fm, stocksense as ss
from Notebooks.daily_forecast import DAYS, daily_profiles, predict_dates

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "Dataset"
OUT = ss.RESULTS_DIR / "app"
EVAL = ss.RESULTS_DIR / "evaluation"
ORIGIN = pd.Timestamp("2026-01-01")
LEVELS = {"Business": "All products", "Category": "Category", "Product": "Product"}
METHODS = {"Business": "Daily Ridge + seasonal growth", "Category": "Daily Ridge + seasonal growth",
           "Product": "Global Poisson + category daily Ridge"}


def read_source():
    """Reproduce the three SQL views without requiring a running SQL Server."""
    catalog = pd.read_csv(DATA / "products.csv", usecols=["product_id", "product_name", "category_name"])
    catalog = catalog.set_index("product_id").sort_index()
    orders = pd.read_csv(DATA / "orders.csv", usecols=["order_id", "order_date", "order_status"],
                         parse_dates=["order_date"])
    orders = orders.loc[orders.order_status.isin(["Delivered", "Shipped", "Returned"])]
    items = pd.read_csv(DATA / "order_items.csv", usecols=["order_id", "product_id", "quantity", "net_sales"])
    rows = items.merge(orders[["order_id", "order_date"]], on="order_id", validate="many_to_one")
    if (not catalog.index.is_unique or not rows.product_id.isin(catalog.index).all()
            or rows.isna().any().any() or rows.order_date.ge(ORIGIN).any()
            or rows.order_date.dt.day.gt(28).any()):
        raise ValueError("Check catalogue, line items and observed dates before refreshing the app.")
    rows["paise"] = (rows.net_sales * 100).round().astype("int64")
    sales = rows.groupby(["order_date", "product_id"], as_index=False)[["quantity", "paise"]].sum()
    sales = sales.rename(columns={"order_date": "date", "quantity": "units", "product_id": "product"})
    sales["category"] = sales["product"].map(catalog.category_name)
    return catalog, sales


def last_readings():
    """Only offer uniquely identified, dated observations as context for a product."""
    fields = ["product_id", "warehouse_id", "snapshot_date", "available_stock", "safety_stock"]
    stock = pd.read_csv(DATA / "inventory.csv", usecols=fields, parse_dates=["snapshot_date"])
    stock = stock[stock.snapshot_date < ORIGIN]
    last = stock[stock.snapshot_date == stock.groupby("product_id").snapshot_date.transform("max")]
    return last.drop_duplicates("product_id", keep=False).set_index("product_id")


def verify_history(sales):
    daily = ss.load_daily(include_test=True)
    rates = ss.load_categories(daily)
    units = ss.read_product_panel("product_monthly_demand.csv", rates.index)
    ids = pd.Index(["P" + key.zfill(6) for key in units.columns])
    by_month = sales.groupby([sales.date.dt.to_period("M"), "product"]).units.sum().unstack(fill_value=0)
    by_category = sales.groupby(["date", "category"]).units.sum().unstack(fill_value=0)
    observed = daily.total_quantity.dropna()
    if (not observed.index.equals(by_category.index)
            or not np.array_equal(observed, by_category.sum(axis=1))
            or not np.array_equal(by_category.resample("MS").sum()[rates.columns], (28 * rates).round())
            or not by_month.index.equals(units.index.to_period("M"))
            or not np.array_equal(by_month[ids], units)):
        raise ValueError("CSV sales and Notebook 3 disagree. Refresh the prepared data first.")
    return rates, units


def totals(sales, level):
    if level == "Business":
        return pd.DataFrame([sales[["units", "paise"]].sum()], index=["All products"])
    return sales.groupby(level.lower())[["units", "paise"]].sum()


def forecast_rows(catalog, sales, rates, units):
    """Annual seasonal level times business growth, plus one shared product regression."""
    growth = float(fm.growth_factor(rates))
    category = rates.loc[ORIGIN - pd.DateOffset(years=1)] * 28 * growth
    model, features = fm.fit_global(units, ORIGIN)
    scaler, reg = model.steps[0][1], model.steps[1][1]
    params = dict(origin=str(ORIGIN.date()), growth_factor=growth,
                  training_months=len(units), features=features.columns.tolist(),
                  mean=scaler.mean_.tolist(), scale=scaler.scale_.tolist(),
                  intercept=float(reg.intercept_), coefficients=reg.coef_.tolist(), alpha=reg.alpha)
    predicted = pd.Series(model.predict(features), index="P" + features.index.str.zfill(6))
    recent = sales[sales.date >= ORIGIN - pd.DateOffset(months=3)]
    results = []
    for level, volume in [("Business", pd.Series({"All products": category.sum()})),
                          ("Category", category), ("Product", predicted)]:
        prices = totals(recent, level)
        result = volume.rename("units_28").to_frame()
        result["price"] = (prices.paise / prices.units / 100).round(2)
        result["model"] = METHODS[level]
        result["level"] = level
        result["name"] = result.index
        if level == "Product":
            result["name"] = catalog.product_name
            result = result.join(last_readings())
        results.append(result.rename_axis("key").reset_index())
    frame = pd.concat(results, ignore_index=True)
    if (frame[["price", "units_28", "name"]].isna().any().any()
            or not np.isfinite(frame[["price", "units_28"]]).all().all()
            or frame.units_28.lt(0).any() or frame.price.le(0).any()):
        raise ValueError("Missing prices or invalid model outputs. Review the catalogue.")
    return frame, params


def horizon_checks(sales, panel, rates, groups):
    """Fit before each opening. Score each day and the sum through the chosen day."""
    products = pd.read_csv(EVAL / "test_product_predictions.csv", dtype={"Product": str})
    results, business_checks = [], []
    for month in ss.VALIDATION_MONTHS.append(ss.TEST_MONTHS):
        earlier = rates.loc[rates.index < month]
        category = earlier.iloc[-12] * 28 * fm.growth_factor(earlier)
        weights, _ = daily_profiles(panel.loc[panel.index < month], month, category)
        business = category.sum()
        business_checks.append(pd.DataFrame({
            "date": weights.index, "actual": panel.loc[weights.index, "All products"].to_numpy(),
            "daily": weights["All products"].to_numpy() * business, "flat": business / 28,
        }))
        if month not in ss.TEST_MONTHS:
            continue
        rows = products.loc[products.Month == str(month.date())].set_index("Product")
        product = rows.Global_Poisson.copy()
        product.index = "P" + product.index.str.zfill(6)
        targets = {"Business": pd.Series({"All products": business}),
                   "Category": category, "Product": product}
        sold = sales[sales.date.isin(weights.index)]
        for level, volumes in targets.items():
            daily = predict_dates(weights, volumes, groups)
            if level == "Product":
                observed = sold.groupby(["date", "product"]).units.sum().unstack(fill_value=0)
                observed = observed.reindex(index=weights.index, columns=product.index, fill_value=0)
            else:
                observed = panel.loc[weights.index, volumes.index]
            difference = daily.to_numpy() - observed.to_numpy()
            old = volumes.to_numpy() / 28 - observed.to_numpy()
            cumulative = difference.cumsum(axis=0)
            flat_cumulative = old.cumsum(axis=0)
            daily_error = np.abs(difference).mean(axis=1).cumsum()
            flat_error = np.abs(old).mean(axis=1).cumsum()
            for i, row in enumerate(cumulative):
                days = i + 1
                results.append((level, month.date(), days, len(row), np.abs(row).mean(), row.mean(),
                                daily_error[i] / days, flat_error[i] / days,
                                np.abs(flat_cumulative[i]).mean()))
    metrics = pd.DataFrame(results, columns=["level", "month", "days", "series", "mae", "bias",
                                            "daily_mae", "flat_daily_mae", "flat_mae"])
    return metrics, pd.concat(business_checks, ignore_index=True)


def prepare():
    catalog, sales = read_source()
    rates, units = verify_history(sales)
    forecasts, params = forecast_rows(catalog, sales, rates, units)
    # Use the prepared vw_daily_demand series as the business training target.
    panel = sales.groupby(["date", "category"]).units.sum().unstack(fill_value=0)
    panel["All products"] = ss.load_daily(include_test=True).total_quantity.loc[panel.index]
    totals_by_key = forecasts.set_index("key").units_28
    groups = pd.Series(totals_by_key.index, index=totals_by_key.index)
    groups.loc[catalog.index] = catalog.category_name
    weights, params["daily_models"] = daily_profiles(panel, ORIGIN, totals_by_key.loc[rates.columns])
    daily = predict_dates(weights, totals_by_key, groups)
    forecasts[DAYS] = daily.to_numpy().T
    checks, business = horizon_checks(sales, panel, rates, groups)
    OUT.mkdir(exist_ok=True)
    sales.to_parquet(OUT / "sales.parquet", index=False)
    forecasts.to_csv(OUT / "forecast.csv", index=False)
    checks.to_csv(OUT / "horizons.csv", index=False)
    (OUT / "parameters.json").write_text(json.dumps(params, indent=2) + "\n", encoding="utf-8")
    business.to_csv(OUT / "business_daily_check.csv", index=False)
    print(f"Built {len(forecasts):,} daily series for {ORIGIN:%B %Y} from {sales.units.sum():,} units.")
    print(daily["All products"].head(7).round(2))
    print(checks[checks.days.isin([7, 14, 28])].groupby(["level", "days"])[
        ["daily_mae", "flat_daily_mae", "mae", "flat_mae"]].mean().round(4))


if __name__ == "__main__":
    prepare()
