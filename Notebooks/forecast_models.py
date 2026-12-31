"""One-month-ahead models used by StockSense notebooks 8 and 9."""

import numpy as np
import pandas as pd
from sklearn.linear_model import Lasso, PoissonRegressor, Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


def prepare_month(history, month):
    """Build training rows and a blank target month from completed months only."""
    if history.index[-1] + pd.offsets.MonthBegin() != month:
        raise ValueError("History must end immediately before the forecast month.")

    # Add the future month without its target so we can compute the same lags.
    calendar = history.index.append(pd.DatetimeIndex([month], name="Month"))
    values = history.reindex(calendar)
    prior = values.shift(1)
    rows = pd.DataFrame({
        "lag_1": prior.stack(),
        "mean_3": prior.rolling(3).mean().stack(),
        "target": values.stack(),
    }).dropna(subset=["lag_1", "mean_3"])

    dates = rows.index.get_level_values("Month")
    features = rows.drop(columns="target").copy()
    features["trend"] = (dates.year - calendar[0].year) * 12 + dates.month - calendar[0].month
    features["month"] = dates.month
    features["category"] = rows.index.get_level_values("Category")
    X = pd.get_dummies(features, columns=["month", "category"], drop_first=True, dtype=float)

    past = dates < month
    future = X.loc[~past].droplevel("Month")
    assert future.index.equals(history.columns) and rows.loc[~past, "target"].isna().all()
    return X.loc[past], rows.loc[past, "target"], future


def regularized_model(method, alpha):
    if method == "Ridge":
        estimator = Ridge(alpha=alpha)
    elif method == "Lasso":
        estimator = Lasso(alpha=alpha, max_iter=20_000, tol=1e-7)
    else:
        raise ValueError(method)
    return make_pipeline(StandardScaler(), estimator)


def growth_factor(history):
    """Compare the most recent three months with the same period one year earlier."""
    return history.iloc[-3:].to_numpy().sum() / history.iloc[-15:-12].to_numpy().sum()


def product_features(past):
    recent = past.iloc[-3:].to_numpy()
    return pd.DataFrame({
        "last": recent[-1],
        "mean_3": recent.mean(axis=0),
        "active_fraction": (recent > 0).mean(axis=0),
        "trend": len(past),
    }, index=past.columns)


def global_forecast(history, month, alpha=0.1):
    """Fit a single Poisson model across all products in completed months."""
    model, future = fit_global(history, month, alpha)
    return pd.Series(model.predict(future), index=future.index)


def fit_global(history, month, alpha=0.1):
    """Share the same fitted pipeline with the application and historical evaluation."""
    if history.index[-1] + pd.offsets.MonthBegin() != month:
        raise ValueError("History must end immediately before the forecast month.")
    # Each target gets features computed before its first day.
    targets = history.index[3:].append(pd.DatetimeIndex([month], name="Month"))
    rows = [product_features(history.iloc[:i]) for i in range(3, len(history) + 1)]
    features = pd.concat(rows, keys=targets, names=["Month", "Product"])
    features["month"] = features.index.get_level_values("Month").month
    features = pd.get_dummies(features, columns=["month"], dtype=float)
    y_fit = history.iloc[3:].stack()
    X_fit = features.loc[features.index.get_level_values("Month") < month]
    assert X_fit.index.equals(y_fit.index)

    model = make_pipeline(StandardScaler(), PoissonRegressor(alpha=alpha, solver="newton-cholesky"))
    model.fit(X_fit, y_fit)
    return model, features.loc[month]
