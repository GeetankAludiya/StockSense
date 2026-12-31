"""Run with python -m streamlit run app.py from the project directory."""

from datetime import date
from base64 import b64encode
from html import escape
from math import ceil
from pathlib import Path

import pandas as pd
import streamlit as st

from planning import (Selection, compact, errors, forecast_csv, forecast_days, history, load_data,
                      model_scores, money, monthly_sales, qty, sales_chart, scenario)
from prepare_app import DAYS, LEVELS, METHODS, ORIGIN, OUT, prepare

st.set_page_config(page_title="StockSense · Forecast", page_icon="📈", layout="wide",
                   initial_sidebar_state="collapsed")
st.html(Path(__file__).with_name("styles.css"))
state = st.session_state


@st.cache_resource(show_spinner="Loading StockSense…")
def resources(version):
    if not version:
        prepare()
    return load_data()


files = [OUT / name for name in ("sales.parquet", "forecast.csv", "horizons.csv", "parameters.json",
                                 "business_daily_check.csv")]
version = tuple(path.stat().st_mtime_ns for path in files) if all(p.exists() for p in files) else ()
sales, series, checks = resources(version)
state.setdefault("selection", Selection())
state.setdefault("scenarios", {})
state.setdefault("metric", "Units")


def switch(label, options, default, key):
    return st.segmented_control(label, options, default=default, key=key, required=True,
                                label_visibility="collapsed", width="stretch")


def header():
    with st.container(key="header"):
        brand, navigation, badge, export = st.columns([1.12, 2.45, .78, .81], vertical_alignment="center")
        with brand:
            st.html('<div class="brand"><span class="brandmark"><i></i><i></i><i></i></span>StockSense</div>')
        with navigation:
            page = switch("Page", ["Forecast", "Sales history", "Model performance"], "Forecast", "nav")
        with badge:
            st.html('<div class="badge"><b></b>Scenario stock</div>')
        return page, export.empty()


def pick_filters(active, page):
    performance = page == "Model performance"
    history_only = page == "Sales history"
    with st.container(key="heading"):
        title, scope = st.columns([2.4, 1.3], vertical_alignment="center")
        title.html(f"<h1>{'Demand &amp; revenue forecast' if page == 'Forecast' else page}</h1>")
        with scope:
            level = switch("Forecast level", list(LEVELS), active.level,
                           "score_level" if performance else "level")
    with st.container(key="filters"):
        if not performance:
            choices = series[series.level == level].sort_values("name")
            keys = list(choices.index)
            labels = (choices["name"] + " · " + choices.index if level == "Product" else choices["name"])
            current = active.item if level == active.level else Selection().item
        period_key = "score_period" if performance else "period"
        default_period = f"{active.days} days" if active.days in (7, 14, 28) else "Custom"
        custom = state.get(period_key, default_period) == "Custom"
        sizes = [] if performance else [1.52]
        if history_only:
            sizes.append(1.25)
        if not history_only:
            sizes += [1.57] + ([.66] if custom else [])
        if not performance:
            sizes.append(.87)
        cells = iter(st.columns(sizes, vertical_alignment="bottom", gap="small"))
        if not performance:
            with next(cells):
                item = st.selectbox("Select " + level.lower(), keys,
                                    index=keys.index(current) if current in keys else 0,
                                    format_func=labels.to_dict().__getitem__, key="pick_" + level,
                                    disabled=level == "Business", icon=":material/search:")
        period = (active.start, active.end)
        if history_only:
            with next(cells):
                period = st.date_input("Sales history", (active.start, active.end), key="dates",
                                       min_value=date(2024, 1, 1), max_value=date(2025, 12, 28),
                                       format="DD/MM/YYYY")
        days = active.days
        if not history_only:
            with next(cells):
                selected = st.segmented_control("Forecast period", ["7 days", "14 days", "28 days", "Custom"],
                                                required=True, key=period_key, default=default_period,
                                                width="stretch")
            if selected == "Custom":
                with next(cells):
                    days = st.number_input("Days", 1, 28, active.days if default_period == "Custom" else 10,
                                           key=period_key + "_days")
            else:
                days = int(selected.split()[0])
        if performance:
            return Selection(level, level, days=days)
        action = "Apply filters" if history_only else "Run forecast"
        with next(cells):
            run = st.button(action, type="primary", icon=":material/play_arrow:", width="stretch")
    if len(period) != 2 or not item:
        st.info("Choose a series and both dates for the history window.")
        st.stop()
    candidate = Selection(level, item, *period, days)
    if run:
        if history_only and not sales.date.between(pd.Timestamp(period[0]), pd.Timestamp(period[1])).any():
            st.warning("No sales dates are recorded in this range. Include at least one day from 1 to 28.")
            st.stop()
        state.selection = candidate
    elif candidate != active:
        current_period = (f"{active.start:%d %b %Y} – {active.end:%d %b %Y}" if history_only
                          else f"{active.days} days")
        st.info(f"Select **{action}** to update the results. Showing the last selection for "
                f"**{series.loc[active.item, 'name']}** · {current_period}.")
    return state.selection


def cards(items):
    symbols = {
        "Forecasted demand": "M5 20v-6m7 6V8m7 12V3",
        "Daily average": "M5 5h14a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2M3 10h18M8 3v4m8-4v4",
        "Stock cover": "M2 7l10-5 10 5-10 5zM2 12l10 5 10-5M2 17l10 5 10-5",
        "Stockout risk": "M12 3L2 21h20L12 3zM12 10v4m0 3v.2",
    }
    def icon(name, tone):
        if name not in symbols:
            return ""
        color = "#ff928c" if tone == "coral" else "#edf3f7"
        svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
               f'stroke="{color}" stroke-linecap="round" stroke-linejoin="round" stroke-width="2">'
               f'<path d="{symbols[name]}"/></svg>')
        encoded = b64encode(svg.encode()).decode()
        return f'<img width="20" height="20" alt="" src="data:image/svg+xml;base64,{encoded}">'

    cells = "".join(f'<section><div class="cardtitle">{icon(name, tone)}{name}</div>'
                    f'<strong class="{tone}">{value}</strong><small>{note}</small></section>'
                    for name, value, note, tone in items)
    st.html(f'<div class="summary">{cells}</div>')


def summary(s):
    short = s["shortage"]
    cover = "—" if s["cover"] is None else (f"{s['cover']:,.1f} days" if short else f"≥ {s['days']} days")
    risk = "High" if short else ("Buffer low" if s["order"] else "Covered")
    note = f"{qty(short)} units short" if short else ("Below safety stock" if s["order"] else "Within scenario")
    end = ORIGIN + pd.Timedelta(days=s["days"] - 1)
    cards([("Forecasted demand", f"{qty(s['demand'])} units", f"Jan 1–{end.day}, 2026", ""),
           ("Daily average", f"{qty(s['daily'])} units", f"Over {s['days']} days", ""),
           ("Stock cover", cover, f"{s['stock']:,} units on hand", ""),
           ("Stockout risk", risk, note, "coral" if short else "mint")])
    columns = ""
    for title, value, amount, tone in [
        ("Potential revenue", s["potential"], s["demand"], "mint"),
        ("Revenue with current stock", s["covered"], min(s["stock"], s["demand"]), ""),
        ("Revenue at risk", s["at_risk"], short, "coral")]:
        about = "≈ " if round(amount, 2) != amount else ""
        columns += (f'<div><span>{title}</span><strong class="{tone}">{money(value)}</strong>'
                    f'<small>{about}{qty(amount)} units × {money(s["price"])}</small></div>')
    st.html(f'<div class="revenue"><div class="moneyrow">{columns}</div>'
            f'<div class="rail" title="{s["share"]:.1%} of demand covered"><div '
            f'style="width:{100*s["share"]:.5f}%"></div></div></div>')


def inputs(active, row):
    # A visible planning example avoids treating stale observations as today's balance.
    daily = row[DAYS].to_numpy(dtype=float)
    defaults = (float(row.price), round(daily[:14].sum()), ceil(daily[:7].sum()))
    price, stock, safety = state.scenarios.get(active.item, defaults)
    keys = [f"{field}_{active.item}" for field in ("price", "stock", "safety")]
    st.html("<h2>Price &amp; stock scenario</h2>")
    for i, (label, value, step) in enumerate([("Selling price (₹)", price, 1.0),
                                             ("Available stock", stock, 1), ("Safety stock", safety, 1)]):
        col, number = st.columns([1.03, 1], vertical_alignment="center", gap="small")
        col.html(f'<span class="fieldlabel">{label}</span>')
        number.number_input(label, min_value=0.0 if i == 0 else 0, max_value=1e9 if i == 0 else 10**9,
                            value=value, step=step, key=keys[i], label_visibility="collapsed")
    values = tuple(state[k] for k in keys)
    state.scenarios[active.item] = values
    result = scenario(daily, active.days, *values)
    st.html(f'<div class="order"><span>Suggested order</span><strong>{result["order"]:,} units</strong>'
            f'<small>Demand + safety stock − available stock, rounded up</small></div>')

    def reset():
        state.scenarios.pop(active.item, None)
        for key in keys:
            state.pop(key, None)

    with st.container(key="resetrow"):
        reset_col, note = st.columns([1, 1.65], vertical_alignment="center")
        reset_col.button("Reset scenario", on_click=reset, key="reset", type="tertiary")
        note.html('<div class="stocknote">Stock inputs are estimates</div>')
    return result


def chart(frame, *, forecast):
    title, toggle = st.columns([2, 1], vertical_alignment="center")
    with toggle:
        metric = switch("Chart metric", ["Units", "Revenue"], state.metric, "chart_metric")
        state.metric = metric
    heading = "Daily forecast" if forecast else "Recorded sales"
    title.html(f"<h2>{heading}</h2>")
    st.plotly_chart(sales_chart(frame, metric, forecast=forecast), theme=None, width="stretch",
                    config={"displayModeBar": False, "scrollZoom": False}, key="trend")
    if forecast:
        st.caption("Hover over a point for its date and full estimate. K = thousand · L = lakh · Cr = crore.")
    else:
        st.caption("Hover for daily values. Days 29–31 are unobserved.")


def monthly_section(daily, row):
    """Show actual sales for independent, possibly nonconsecutive months."""
    months = daily.index.strftime("%b %Y").unique().tolist()
    state.setdefault("month_selection", months[-3:])
    with st.container(key="monthly", border=True):
        title, picker = st.columns([1, 1.6], vertical_alignment="center")
        title.html(f'<h2>Monthly sales</h2><div class="month-scope">{escape(row["name"])} · Days 1–28</div>')
        chosen = picker.multiselect("Compare months", months[::-1], default=state.month_selection,
                                    key="sales_months", select_all=True, placeholder="Select one or more months")
        state.month_selection = chosen
        selected, totals = monthly_sales(daily, chosen)
        if totals.empty:
            st.info("Select one or more months to see recorded units and revenue.")
            return selected

        def amount(value, maximum, currency):
            exact = money(value) if currency else f"{value:,} units"
            short = compact(value, currency)
            percent = min(value / maximum * 100, 100) if maximum else 0
            return (f'<td><div class="month-cell"><span class="month-track" aria-hidden="true">'
                    f'<i style="width:{percent:.4f}%"></i></span>'
                    f'<span class="month-value" tabindex="0" aria-label="{exact}" data-exact="{exact}">'
                    f'{short}</span></div></td>')

        max_units, max_revenue = totals.units.max(), totals.revenue.max()
        rows = "".join(
            f'<tr><th scope="row">{record.Index}</th>{amount(record.units, max_units, False)}'
            f'{amount(record.revenue, max_revenue, True)}</tr>' for record in totals.itertuples())
        if len(totals) > 1:
            rows += (f'<tr class="month-total"><th scope="row">Total</th>'
                     f'{amount(totals.units.sum(), max_units, False)}'
                     f'{amount(totals.revenue.sum(), max_revenue, True)}</tr>')
        st.html('<table class="month-table" aria-label="Recorded sales by month">'
                '<thead><tr><th scope="col">Month</th><th scope="col">Units sold</th>'
                f'<th scope="col">Revenue</th></tr></thead><tbody>{rows}</tbody></table>')
        st.caption("Recorded sales after discounts. Hover or focus a value for the full amount.")
        return selected


def forecast_page(active, row, actual):
    display = st.container(key="results")
    graph, controls = st.columns([1.9, 1], gap="medium")
    with controls.container(key="scenario", border=True):
        result = inputs(active, row)
    with display:
        summary(result)
    forecast = forecast_days(result)
    with graph.container(key="chart", border=True):
        chart(forecast, forecast=True)
    selected = monthly_section(actual, row)
    with st.expander(f"Daily forecast · Jan 1–{active.days}, 2026"):
        table = forecast.copy()
        table["Cumulative units"] = table.units.cumsum()
        table["Stock left"] = (result["stock"] - table["Cumulative units"]).clip(lower=0)
        table.index = table.index.strftime("%a, %d %b")
        st.dataframe(table.rename(columns={"units": "Expected units", "revenue": "Potential sales (₹)"}).round(
            {"Expected units": 4, "Potential sales (₹)": 2, "Cumulative units": 4, "Stock left": 4}),
            width="stretch", height="auto")
        window = errors(checks, active)
        st.caption(f"Historical daily MAE at the {active.level.lower()} level for this horizon "
                   f"was {window.daily_mae.mean():.4f} units in October–December 2025. "
                   "Small day-to-day changes can be smaller than the forecast error.")
    with st.expander("Forecast method, stock assumptions and data coverage"):
        st.write(f"**{row['name']}** · {row.model} · January 1–{active.days}, 2026")
        st.write("The model uses January 2024 through December 2025. The month selector changes "
                 "the recorded sales comparison and CSV only. The forecast always starts on January 1, 2026. "
                 "Daily Ridge regression learns changes from prior sales, same-weekday history and "
                 "earlier months. The dates add up to the 28-day volume forecast. Shorter periods sum "
                 "only the selected dates. Fractional units represent expected sales.")
        if active.level == "Product":
            st.write("Individual products sell infrequently. Each item uses its own Poisson volume "
                     "forecast and the daily pattern learned from its category.")
        st.write("The default price is October–December net sales divided by recorded units. Returned orders "
                 "count at purchase time. Changing price affects revenue only. Revenue assumes no further "
                 "discounts or refunds. It excludes costs and is not a profit forecast.")
        st.write("Initial stock and safety stock illustrate the first 14 and 7 days of demand, rounded to the "
                 "nearest unit and up respectively. Cover follows cumulative daily sales through the selected "
                 "period. Replace example balances with verified amounts. This scenario assumes no "
                 "incoming orders or backorders. High risk means demand exceeds available stock. "
                 "Aggregate scenarios treat different products as interchangeable.")
        if active.level == "Product":
            if pd.notna(row.snapshot_date):
                st.write(f"Last local observation for context · **{row.warehouse_id}** on "
                         f"**{row.snapshot_date:%d %b %Y}** · {int(row.available_stock)} available · "
                         f"{int(row.safety_stock)} safety stock. It covers one warehouse only.")
            else:
                st.write("No unambiguous latest product reading is available.")
    return forecast_csv(active, row, result, selected)


def sales_page(active, row, actual):
    st.html(f"<h2>{escape(row['name'])} · {active.start:%d %b %Y} – {active.end:%d %b %Y}</h2>")
    n = actual.units.sum()
    total = actual.revenue.sum()
    cards([("Recorded sales", f"{n:,} units", "Selected dates", ""),
           ("Sales value", money(total), "After recorded discounts", "mint"),
           ("Average unit price", money(total / n) if n else "—", "Weighted by units", ""),
           ("Recorded days", len(actual), "Days 1–28 per month", "")])
    with st.container(border=True, key="actualchart"):
        chart(actual, forecast=False)
    st.dataframe(actual.sort_index(ascending=False).rename(columns={"units": "Units", "revenue": "Sales (₹)"}),
                 width="stretch", height=285)
    return actual.assign(series=active.item, name=row["name"]).to_csv().encode("utf-8-sig")


def performance_page(active):
    st.html(f"<h2>{active.level} · {METHODS[active.level]}</h2>")
    window = errors(checks, active)
    population = {"Business": "the entire business", "Category": "16 categories", "Product": "8,000 products"}
    st.write(f"**First {active.days} days** · Average errors for {population[active.level]} in "
             "October–December 2025. Each forecast used only earlier months.")
    cards([("Daily MAE", f"{window.daily_mae.mean():.4f}", "Units per day · daily model", "mint"),
           ("Previous daily MAE", f"{window.flat_daily_mae.mean():.4f}", "Units per day · flat forecast", ""),
           ("Total MAE", f"{window.mae.mean():.4f}", "Units per period · daily model", ""),
           ("Previous total MAE", f"{window.flat_mae.mean():.4f}", "Units per period · flat forecast", "")])
    st.caption("Lower is better. Daily MAE measures individual dates. Total MAE measures the sum over the "
               "chosen days. Both methods retain the same 28-day total.")
    st.dataframe(window[["month", "daily_mae", "flat_daily_mae", "mae", "flat_mae", "bias"]].round(4).rename(
        columns={"month": "Forecast start", "mae": "Total MAE", "bias": "Total bias",
                 "daily_mae": "Daily MAE", "flat_daily_mae": "Flat daily MAE", "flat_mae": "Flat total MAE"}),
        hide_index=True, width="stretch")
    with st.container(border=True):
        left, right = st.columns([2, 1])
        left.html("<h2>Original model comparison · 28 days</h2>")
        with right:
            period = switch("Evaluation period", ["Test", "Validation"], "Test", "comparison")
        table = model_scores(active.level, period)
        label = "July–September" if period == "Validation" else "October–December"
        st.caption(f"{label} 2025 · Lower MAE is better. Read the units column before comparing scores.")
        st.dataframe(table.round(4), width="stretch", hide_index=True)
        st.write("The growth baseline beat Ridge and Lasso on later dates. Product-level Poisson and "
                 "equal allocation were nearly tied. The app uses Poisson for item-specific estimates. "
                 "The later months informed these choices. New months are needed for independent testing.")
    return pd.concat([window.assign(section="Horizon checks"),
                      table.assign(section=f"28 days · {period}")], ignore_index=True).to_csv(
                          index=False).encode("utf-8-sig")


page, download = header()
active = pick_filters(state.selection, page)
if page == "Model performance":
    payload = performance_page(active)
else:
    row = series.loc[active.item]
    actual = history(sales, active, all_months=page == "Forecast")
    payload = sales_page(active, row, actual) if page == "Sales history" else forecast_page(active, row, actual)
download.download_button("Export CSV", payload, file_name=f"StockSense_{page}_{active.item}.csv",
                         mime="text/csv", icon=":material/download:", width="stretch", on_click="ignore")
