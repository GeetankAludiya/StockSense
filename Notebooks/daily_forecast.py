"""Forecast each recorded date from daily demand available at the month opening."""

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler


DAYS = [f"day_{d:02d}" for d in range(1, 29)]
# Scale the penalty with the sample size so shrinkage is comparable at each fit.
PENALTY = 0.25


def daily_features(observed, origin):
    """Return one row per training and forecast date, plus the historical daily target.

    The response is a day's fractional departure from its completed month's mean.
    That mean is part of the training label. All predictors use older months only,
    including for training rows near the end of a month.
    """
    past = observed.loc[observed.index < origin].dropna()
    expected = pd.date_range(past.index.min().replace(day=1), origin, inclusive="left")
    if not origin.is_month_start or not past.index.equals(expected[expected.day <= 28]):
        raise ValueError("Expected complete days 1–28 before the forecast month.")
    averages = past.groupby(past.index.to_period("M")).transform("mean")
    if (averages <= 0).any() or (past < 0).any() or not np.isfinite(past).all():
        raise ValueError("Daily regression requires positive monthly demand.")
    target = past / averages - 1
    dates = past.index.append(pd.date_range(origin, periods=28))
    starts = dates.to_period("M").to_timestamp()

    def prior(index):
        # Any unavailable date stays missing. In particular, a lag for day 20
        # must never read day 13 of the month being forecast.
        values = target.reindex(index).to_numpy(copy=True)
        values[index >= starts] = np.nan
        return values

    x = pd.DataFrame(index=dates)
    for days in (7, 14, 28):
        x[f"lag_{days}"] = prior(dates - pd.Timedelta(days=days))
    for months in (1, 12):
        x[f"month_{months}"] = prior(dates - pd.DateOffset(months=months))
    x["mean_3_months"] = np.mean(
        [prior(dates - pd.DateOffset(months=k)) for k in (1, 2, 3)], axis=0
    )

    # Most recent four occurrences of each forecast weekday before the cutoff.
    distance = (starts.day_of_week - dates.day_of_week - 1) % 7 + 1
    last = starts - pd.to_timedelta(distance, unit="D")
    weeks = pd.DataFrame({k: prior(last - pd.Timedelta(weeks=k)) for k in range(4)}, index=dates)
    x["weekday_mean"] = weeks.mean(axis=1)
    x["weekday_std"] = weeks.std(axis=1)

    # Zero is neutral *relative deviation*. Never insert zero sales at month ends.
    x = x.fillna(0.0)
    x -= x.groupby(dates.to_period("M")).transform("mean")
    return x, target


def fit_days(observed, origin):
    """Fit on daily observations and predict all 28 dates in one pass."""
    x, y = daily_features(observed, origin)
    scale = StandardScaler()
    train = scale.fit_transform(x.loc[y.index])
    model = Ridge(alpha=len(y) * PENALTY, fit_intercept=False).fit(train, y)
    test = x.iloc[-28:]
    relative = model.predict(scale.transform(test))
    factors = np.maximum(1 + relative, 0.0)
    params = {"features": list(x.columns), "rows": len(y), "alpha": model.alpha,
              "mean": scale.mean_.tolist(), "scale": scale.scale_.tolist(),
              "coefficients": model.coef_.tolist()}
    return pd.Series(factors / factors.sum(), index=test.index), params


def daily_profiles(panel, origin, category_totals):
    """Fit business and category regressions, keeping both sets of totals intact."""
    business, fitted = fit_days(panel["All products"], origin)
    parameters = {"All products": fitted}
    profiles = pd.DataFrame(index=business.index)
    for category in category_totals.index:
        profiles[category], parameters[category] = fit_days(panel[category], origin)

    # Iterative proportional fitting matches the business prediction on every
    # day and the growth forecast for each category over its full window.
    values = profiles.mul(category_totals, axis=1)
    daily = business * category_totals.sum()
    for _ in range(30):
        values = values.mul(daily / values.sum(axis=1), axis=0)
        values = values.mul(category_totals / values.sum(axis=0), axis=1)
        if np.allclose(values.sum(axis=1), daily, rtol=1e-10):
            break
    else:
        raise ValueError("Could not reconcile daily business and category predictions.")
    weights = values.div(category_totals, axis=1)
    weights["All products"] = business
    return weights, parameters


def predict_dates(weights, totals, groups):
    """Sparse products share their category's learned timing, with their own volume."""
    labels = groups.reindex(totals.index)
    if labels.isna().any() or not labels.isin(weights.columns).all():
        raise ValueError("Missing daily model for one or more series.")
    values = weights.loc[:, labels.tolist()].to_numpy() * totals.to_numpy()
    if not np.isfinite(values).all() or (values < 0).any() or not np.allclose(values.sum(axis=0), totals):
        raise ValueError("Daily forecast values must be nonnegative and reconcile to their totals.")
    return pd.DataFrame(values, index=weights.index, columns=totals.index)
