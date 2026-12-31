"""Forecast display, sales history and editable inventory scenarios for StockSense."""

from dataclasses import dataclass
from datetime import date
from math import ceil, isfinite

import numpy as np
import pandas as pd

from prepare_app import DAYS, EVAL, ORIGIN, OUT


@dataclass(frozen=True)
class Selection:
    level: str = "Product"
    item: str = "P004041"
    start: date = date(2025, 12, 1)
    end: date = date(2025, 12, 28)
    days: int = 28


def load_data():
    sales = pd.read_parquet(OUT / "sales.parquet")
    series = pd.read_csv(OUT / "forecast.csv", parse_dates=["snapshot_date"])
    if series.key.duplicated().any() or sales.date.max() >= ORIGIN:
        raise ValueError("Duplicate series or invalid forecast boundary. Rebuild the app data.")
    if not set(DAYS).issubset(series.columns):
        raise ValueError("The daily forecasts are missing. Run prepare_app.py.")
    values = series[DAYS].to_numpy()
    if (not np.isfinite(values).all() or (values < 0).any()
            or not np.allclose(values.sum(axis=1), series.units_28)):
        raise ValueError("Daily forecasts disagree with the 28-day totals.")
    return sales, series.set_index("key"), pd.read_csv(OUT / "horizons.csv")


def history(sales, selection, *, all_months=False):
    """Count absent items as zero only on a date observed somewhere in the business."""
    rows = sales
    if not all_months:
        rows = rows[rows.date.between(pd.Timestamp(selection.start), pd.Timestamp(selection.end))]
    dates = pd.DatetimeIndex(rows.date.unique(), name="date").sort_values()
    if dates.empty:
        raise ValueError("Select a range with recorded sales. Only days 1–28 are covered.")
    if selection.level != "Business":
        rows = rows[rows[selection.level.lower()] == selection.item]
    daily = rows.groupby("date")[["units", "paise"]].sum().reindex(dates, fill_value=0)
    daily["revenue"] = daily.pop("paise") / 100
    return daily


def monthly_sales(daily, months):
    """Return selected recorded days for export and their totals in date order."""
    selected = daily.loc[daily.index.strftime("%b %Y").isin(months)]
    totals = selected.groupby(selected.index.to_period("M"))[["units", "revenue"]].sum()
    totals["revenue"] = totals.revenue.round(2)
    totals.index = totals.index.strftime("%b %Y").rename("Month")
    return selected, totals


def scenario(daily_units, days, price, stock, safety):
    """Use the first N predicted dates for every demand, stock and revenue calculation."""
    if not 1 <= days <= 28 or int(days) != days:
        raise ValueError("Choose a forecast period from 1 through 28 days.")
    if not all(isfinite(v) and v >= 0 for v in (price, stock, safety)):
        raise ValueError("Scenario values must be finite and nonnegative.")
    if int(stock) != stock or int(safety) != safety:
        raise ValueError("Stock inputs must be whole units.")
    values = np.asarray(daily_units, dtype=float)
    if values.shape != (28,) or not np.isfinite(values).all() or (values < 0).any():
        raise ValueError("Expected 28 nonnegative daily forecasts.")
    units = values[:int(days)].copy()
    cumulative = units.cumsum().round(10)
    demand = float(cumulative[-1])
    shortage = max(0.0, demand - stock)
    # Interpolate within the first day on which sales exceed starting stock.
    covered_days = int(np.searchsorted(cumulative, stock, side="right"))
    cover = float(covered_days)
    if covered_days < days:
        used = cumulative[covered_days - 1] if covered_days else 0.0
        cover += float((stock - used) / units[covered_days])
    total = round(demand * price, 2)
    covered = round(min(stock, demand) * price, 2)
    return dict(days=days, units=units, demand=demand, daily=demand / days, stock=stock,
                safety=safety, price=price, cover=cover if demand else None, shortage=shortage,
                order=max(0, ceil(demand) + safety - stock), potential=total, covered=covered,
                at_risk=round(total - covered, 2), share=1 - shortage / demand if demand else 1)


def forecast_days(result):
    dates = pd.date_range(ORIGIN, periods=result["days"], name="date")
    return pd.DataFrame({"units": result["units"], "revenue": result["units"] * result["price"]},
                        index=dates)


def forecast_csv(selection, row, result, actual):
    values = pd.concat([actual.assign(period="Recorded"), forecast_days(result).assign(period="Forecast")])
    values = values.rename(columns={"revenue": "sales_value_inr"})
    values = values.assign(level=selection.level, series=selection.item, name=row["name"], model=row.model)
    # Put one-time assumptions and totals on the first forecast line only.
    for field in ("price", "stock", "safety", "order", "potential", "covered", "at_risk"):
        values.loc[ORIGIN, "scenario_" + field] = result[field]
    return values.to_csv(float_format="%.14g").encode("utf-8-sig")


def errors(checks, selection):
    window = checks[(checks.level == selection.level) & (checks.days == selection.days)].copy()
    if len(window) != 3:
        raise ValueError("Expected three monthly historical checks.")
    return window


def model_scores(level, period):
    frame = pd.read_csv(EVAL / f"{period.lower()}_scores.csv")
    table = frame.loc[frame.Level == level, ["Model", "MAE", "RMSE", "Bias", "Unit"]].copy()
    table["Model"] = table.Model.str.replace("_", " ")
    return table.sort_values("MAE").reset_index(drop=True)


def money(value):
    """Indian digit grouping with paise only when needed."""
    whole, fraction = f"{value:.2f}".split(".")
    groups = [whole[-3:]]
    leading = whole[:-3]
    while leading:
        groups.insert(0, leading[-2:])
        leading = leading[:-2]
    return "₹" + ",".join(groups) + ("." + fraction if fraction != "00" else "")


def qty(value):
    return f"{value:,.2f}".rstrip("0").rstrip(".")


def compact(value, currency=False, *, detailed=False):
    """Short Indian chart labels. Retain precision for nearly level daily series."""
    number = abs(value)
    for scale, suffix, places in [(1e7, "Cr", 2), (1e5, "L", 2), (1e3, "K", 1), (1, "", 2)]:
        if number >= scale or scale == 1:
            break
    if number < 1 and not currency:
        places = 4
    if detailed and suffix == "K":
        places = 3
    digits = f"{number / scale:.{places}f}".rstrip("0").rstrip(".")
    return ("−" if value < 0 else "") + ("₹" if currency else "") + digits + suffix


def _axis(values, currency):
    """Leave headroom for labels and keep tick labels distinct on a tight scale."""
    lo, hi = values.min(), values.max()
    span = hi - lo or max(hi * .25, .01 if currency else .001)
    lower, upper = max(0, lo - .23 * span), hi + .23 * span
    raw_step = (upper - lower) / 5
    magnitude = 10 ** np.floor(np.log10(raw_step))
    step = next(n * magnitude for n in (1, 2, 2.5, 5, 10) if n * magnitude >= raw_step)
    ticks = np.arange(np.ceil(lower / step), np.floor(upper / step) + 1) * step
    labels = [compact(v, currency, detailed=True) for v in ticks]
    if len(set(labels)) < len(labels):
        labels = [("₹" if currency else "") + f"{v:,.5f}".rstrip("0").rstrip(".") for v in ticks]
    return dict(range=[lower, upper], tickmode="array", tickvals=ticks, ticktext=labels)


def sales_chart(frame, metric, *, forecast):
    """Plot a single series. Every observed point retains a full, precise tooltip."""
    import plotly.graph_objects as go

    currency = metric == "Revenue"
    series = frame["revenue" if currency else "units"]
    y = series if forecast else series.asfreq("D")
    color = "#63efad" if forecast else "#83acff"
    # Add digits only when a normal K label would mask changes between days.
    detailed = series.max() - series.min() < 100 and series.nunique() > 1

    def label(value):
        return compact(value, currency, detailed=detailed)

    def tooltip(value):
        if pd.isna(value):
            return ""
        full = money(value) if currency else f"{value:,.4f}".rstrip("0").rstrip(".")
        text = label(value)
        suffix = "" if currency else " units"
        return f"<b>{text}{suffix}</b>" + (f"<br>{full}{suffix}" if text != full else "")

    fig = go.Figure(go.Scatter(
        x=y.index, y=y, name="Forecast" if forecast else "Recorded sales", connectgaps=False,
        mode="lines+markers" if forecast or len(y) <= 100 else "lines",
        line=dict(color=color, width=2.7, dash="dash" if forecast else "solid"),
        marker=dict(size=8 if forecast else 5, color=color, line=dict(color="#172623", width=1)),
        customdata=[tooltip(value) for value in y],
        hovertemplate="%{x|%a, %d %b %Y}<br>%{customdata}<extra></extra>"))
    # Anchor labels at individual points. Thin only the permanent labels on long lines.
    total = len(series)
    for i in np.linspace(0, total - 1, min(total, 9)).round().astype(int):
        value = series.iloc[i]
        neighbors = series.iloc[max(0, i - 1):i + 2]
        below = value < neighbors.mean() and value > .2 * series.max()
        fig.add_annotation(x=series.index[i], y=value, text=f"<b>{label(value)}</b>",
                           showarrow=False, yshift=-10 if below else 10,
                           yanchor="top" if below else "bottom",
                           xanchor="center",
                           font=dict(size=13, color=color), bgcolor="rgba(19,29,31,0.92)",
                           borderpad=2, captureevents=False)

    fig.update_layout(
        height=322, margin=dict(l=6, r=16, t=14, b=10), showlegend=False,
        hovermode="closest", hoverdistance=60,
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#142723" if forecast else "#161d26",
        font=dict(color="#cbd2dc", size=13, family="Arial"),
        hoverlabel=dict(bgcolor="#212830", bordercolor=color, font_color="#f6f8fb", font_size=14),
        xaxis=dict(type="date", showgrid=False, nticks=7, fixedrange=True, automargin=True,
                   tickformat="%b %d" if len(y) < 80 else "%b %Y"),
        yaxis=dict(gridcolor="#373c44", zerolinecolor="#49515c", fixedrange=True, automargin=True,
                   **_axis(series, currency)))
    if len(y) <= 7:
        fig.update_xaxes(tickmode="array", tickangle=0, tickvals=y.index, ticktext=y.index.strftime("%a<br>%b %d"))
    return fig
