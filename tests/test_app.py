"""Check the application independently of the notebook's original ranking tests."""

from datetime import date
from io import BytesIO
import json
import unittest

import numpy as np
import pandas as pd

from planning import (Selection, compact, forecast_csv, forecast_days, history, load_data, money,
                      monthly_sales, sales_chart, scenario)
from prepare_app import EVAL, OUT, ORIGIN, ss
from Notebooks.daily_forecast import DAYS, daily_features, fit_days


class AppTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sales, cls.series, cls.checks = load_data()

    def test_all_catalogue_forecasts_and_growth(self):
        f = self.series
        self.assertEqual(f.level.value_counts().to_dict(), {"Product": 8000, "Category": 16, "Business": 1})
        self.assertTrue(f.price.gt(0).all())
        self.assertTrue(f.units_28.gt(0).all())
        self.assertEqual(self.sales.date.nunique(), 672)
        self.assertEqual(self.sales.units.sum(), 716532)
        self.assertAlmostEqual(f.loc["All products", "units_28"], 27393 * 131971 / 118309)
        self.assertAlmostEqual(f.loc[f.level.eq("Category"), "units_28"].sum(), f.loc["All products", "units_28"])
        q4 = self.sales.loc[self.sales.date >= "2025-10-01"]
        self.assertEqual(f.loc["All products", "price"], round(q4.paise.sum() / q4.units.sum() / 100, 2))

    def test_saved_poisson_parameters_reproduce_every_product(self):
        params = json.loads((OUT / "parameters.json").read_text(encoding="utf-8"))
        self.assertEqual(params["training_months"], 24)
        monthly = ss.read_product_panel("product_monthly_demand.csv",
                                        pd.date_range("2024-01-01", periods=24, freq="MS"))
        recent = monthly.iloc[-3:]
        inputs = pd.DataFrame({"last": recent.iloc[-1], "mean_3": recent.mean(),
                               "active_fraction": recent.gt(0).mean(), "trend": 24, "month_1": 1})
        x = inputs.reindex(columns=params["features"], fill_value=0).to_numpy()
        predicted = np.exp(((x - params["mean"]) / params["scale"]) @ params["coefficients"]
                           + params["intercept"])
        ids = "P" + monthly.columns.str.zfill(6)
        np.testing.assert_allclose(predicted, self.series.loc[ids, "units_28"])

    def test_every_horizon_across_all_levels(self):
        checks = self.checks
        self.assertEqual(len(checks), 28 * 3 * 3)
        self.assertEqual(checks.groupby(["level", "month"]).days.nunique().min(), 28)
        actual = pd.read_csv(EVAL / "test_business_predictions.csv", parse_dates=["order_date"])
        panel = ss.load_daily(include_test=True).total_quantity.dropna()
        for month, rows in actual.groupby(actual.order_date.dt.month):
            saved = checks[(checks.level == "Business") & (checks.month == f"2025-{month}-01")]
            origin = rows.order_date.iloc[0]
            weights, _ = fit_days(panel.loc[panel.index < origin], origin)
            actuals = rows.Actual.to_numpy()
            diff = weights.to_numpy() * rows.Seasonal_Mean_Growth.sum() - actuals
            flat = rows.Seasonal_Mean_Growth.to_numpy() - actuals
            np.testing.assert_allclose(saved.mae, abs(diff.cumsum()))
            np.testing.assert_allclose(saved.bias, diff.cumsum())
            np.testing.assert_allclose(saved.daily_mae, abs(diff).cumsum() / np.arange(1, 29))
            np.testing.assert_allclose(saved.flat_daily_mae, abs(flat).cumsum() / np.arange(1, 29))
            np.testing.assert_allclose(saved.flat_mae, abs(flat.cumsum()))
        scores = pd.read_csv(EVAL / "test_scores.csv")
        for level, model, scale in [("Category", "Seasonal_Mean_Growth", 28), ("Product", "Global_Poisson", 1)]:
            error = scores.loc[(scores.Level == level) & (scores.Model == model), "MAE"].item()
            self.assertAlmostEqual(checks[(checks.level == level) & (checks.days == 28)].mae.mean(),
                                   error * scale)

    def test_daily_values_reconcile_and_depend_only_on_previous_months(self):
        panel = ss.load_daily(include_test=True).total_quantity
        data = self.series[DAYS]
        np.testing.assert_allclose(data.sum(axis=1), self.series.units_28)
        np.testing.assert_allclose(data[self.series.level == "Category"].sum(), data.loc["All products"])
        self.assertTrue(data.ge(0).all().all())
        self.assertTrue((data.iloc[:, :7].nunique(axis=1) > 1).all())
        weights, parameters = fit_days(panel, ORIGIN)
        self.assertEqual(parameters["rows"], 672)
        business = data.loc["All products"]
        np.testing.assert_allclose(weights * business.sum(), business)
        # Changing October onward cannot affect the features used to predict October.
        cutoff = pd.Timestamp("2025-10-01")
        expected, _ = daily_features(panel, cutoff)
        changed = panel.copy()
        changed.loc[(changed.index >= cutoff) & changed.notna()] = 1e6
        after, _ = daily_features(changed, ORIGIN)
        pd.testing.assert_frame_equal(expected, after.loc[expected.index])
        pd.testing.assert_series_equal(fit_days(panel, cutoff)[0], fit_days(changed, cutoff)[0])
        changed.loc["2025-10-30"] = 0
        with self.assertRaisesRegex(ValueError, "complete days"):
            daily_features(changed, ORIGIN)

    def test_horizon_slices_and_first_shortage(self):
        path = np.array([4., 10., 1.] + [2.] * 25)
        short = scenario(path, 2, 100, 9, 1)
        self.assertEqual(short["cover"], 1.5)
        self.assertEqual(short["order"], 6)
        self.assertEqual(short["at_risk"], 500)
        np.testing.assert_allclose(forecast_days(short).units, path[:2])
        full = self.series.loc["All products", DAYS].to_numpy(dtype=float)
        for days in range(1, 29):
            result = scenario(full, days, 5, 0, 1)
            self.assertAlmostEqual(result["demand"], full[:days].sum())
            self.assertAlmostEqual(result["daily"], full[:days].mean())
            np.testing.assert_allclose(forecast_days(result).revenue, full[:days] * 5)

    def test_missing_calendar_dates_and_actual_zeros(self):
        selection = Selection(item="P000001", start=date(2024, 1, 1))
        actual = history(self.sales, selection)
        self.assertEqual(len(actual), 672)
        self.assertLessEqual(actual.index.day.max(), 28)
        self.assertTrue(actual.units.eq(0).any())
        with self.assertRaises(ValueError):
            history(self.sales, Selection(start=date(2025, 1, 29), end=date(2025, 1, 31)))

    def test_monthly_sales_use_observations_for_the_selected_series(self):
        for level, item in (("Business", "All products"), ("Category", self.sales.category.iloc[0]),
                            ("Product", "P004041")):
            pick = Selection(level=level, item=item)
            daily = history(self.sales, pick, all_months=True)
            selected, totals = monthly_sales(daily, ["Dec 2025", "Jan 2024"])
            self.assertEqual(totals.index.tolist(), ["Jan 2024", "Dec 2025"])
            self.assertEqual(len(selected), 56)
            self.assertLessEqual(selected.index.day.max(), 28)
            rows = self.sales if level == "Business" else self.sales[self.sales[level.lower()] == item]
            for date_key, label in [("2024-01", "Jan 2024"), ("2025-12", "Dec 2025")]:
                raw = rows[rows.date.dt.to_period("M") == date_key]
                self.assertEqual(totals.loc[label, "units"], raw.units.sum())
                self.assertAlmostEqual(totals.loc[label, "revenue"], raw.paise.sum() / 100)
            single, one = monthly_sales(daily, ["Jan 2024"])
            self.assertEqual(len(single), 28)
            pd.testing.assert_frame_equal(one, totals.iloc[:1])
            self.assertTrue(all(part.empty for part in monthly_sales(daily, [])))
            all_days, months = monthly_sales(daily, daily.index.strftime("%b %Y").unique())
            self.assertEqual(len(months), 24)
            pd.testing.assert_frame_equal(all_days, daily)

    def test_forecast_chart_and_labels(self):
        self.assertEqual(compact(9323), "9.3K")
        self.assertEqual(compact(434000, True), "₹4.34L")
        self.assertEqual(compact(10000000), "1Cr")
        self.assertEqual(compact(0), "0")
        self.assertEqual(compact(0.1432), "0.1432")
        path = self.series.loc["All products", DAYS]
        for days in (1, 7, 14, 28):
            frame = forecast_days(scenario(path, days, 4295.75, 100, 15))
            for metric in ("Units", "Revenue"):
                fig = sales_chart(frame, metric, forecast=True)
                self.assertEqual(len(fig.data), 1)
                line = fig.data[0]
                self.assertEqual(line.name, "Forecast")
                self.assertTrue(pd.DatetimeIndex(line.x).equals(frame.index))
                np.testing.assert_allclose(line.y, frame[metric.lower()])
                self.assertEqual(len(fig.layout.annotations), min(days, 9))
                for value, hover in zip(line.y, line.customdata):
                    full = money(value) if metric == "Revenue" else f"{value:,.4f}".rstrip("0").rstrip(".")
                    self.assertIn(full, hover)
        actual = history(self.sales, Selection(start=date(2025, 11, 27), end=date(2025, 12, 1)))
        recorded = sales_chart(actual, "Units", forecast=False).data[0]
        self.assertFalse(recorded.connectgaps)
        self.assertEqual(np.isnan(recorded.y).sum(), 2)

    def test_screenshot_scenario_and_boundaries(self):
        demo = scenario(np.full(28, 1800 / 28), 7, 900, 320, 70)
        self.assertEqual((demo["demand"], demo["order"], demo["shortage"]), (450, 200, 130))
        self.assertEqual((demo["potential"], demo["covered"], demo["at_risk"]), (405000, 288000, 117000))
        self.assertEqual(money(demo["potential"]), "₹4,05,000")
        self.assertIsNone(scenario(np.zeros(28), 1, 900, 2, 0)["cover"])
        self.assertEqual(scenario(np.full(28, 1800 / 28), 7, 900, 450, 0)["order"], 0)
        self.assertEqual(scenario(np.full(28, 3.1 / 28), 28, 4, 3, 1)["order"], 2)
        self.assertEqual(scenario(np.full(28, 12 / 28), 28, 0, 40, 0)["order"], 0)
        for bad in (0, 29, 2.5):
            with self.assertRaises(ValueError):
                scenario(100, bad, 100, 4, 0)
        with self.assertRaises(ValueError):
            scenario(100, 28, -10, 2, 3)

    def test_streamlit_settings_and_page_switch(self):
        from streamlit.testing.v1 import AppTest

        app = AppTest.from_file(str(OUT.parents[1] / "app.py"), default_timeout=40).run()
        self.assertFalse(app.exception)
        self.assertFalse(app.date_input)
        self.assertFalse(app.toggle)
        picker = app.multiselect(key="sales_months")
        self.assertEqual(len(picker.options), 24)
        self.assertEqual(picker.value, ["Oct 2025", "Nov 2025", "Dec 2025"])
        picker.set_value(["Jan 2024"]).run()
        self.assertEqual(app.session_state["month_selection"], ["Jan 2024"])
        app.multiselect(key="sales_months").set_value([]).run()
        self.assertFalse(app.exception)
        self.assertIn("Select one or more months", app.info[0].value)
        months = ["Jan 2024", "Apr 2025"]
        app.multiselect(key="sales_months").set_value(months).run()
        app.segmented_control(key="period").set_value("7 days").run()
        app.button[0].click().run()
        selected = app.session_state["selection"]
        self.assertEqual(selected.days, 7)
        self.assertFalse(app.exception)
        app.number_input[0].set_value(900.0).run()
        self.assertEqual(app.session_state["scenarios"][selected.item][0], 900.0)
        app.segmented_control(key="nav").set_value("Sales history").run()
        self.assertFalse(app.exception)
        dates = (date(2025, 2, 1), date(2025, 2, 6))
        app.date_input[0].set_value(dates).run()
        app.button[0].click().run()
        selected = app.session_state["selection"]
        self.assertEqual((selected.start, selected.end), dates)
        app.segmented_control(key="nav").set_value("Forecast").run()
        self.assertEqual(app.multiselect(key="sales_months").value, months)
        app.segmented_control(key="nav").set_value("Model performance").run()
        self.assertFalse(app.exception)
        self.assertEqual(len(app.dataframe), 2)

    def test_export_uses_current_inputs_without_rounding_model(self):
        pick = Selection(days=11)
        actual = history(self.sales, pick)
        row = self.series.loc[pick.item]
        result = scenario(row[DAYS], pick.days, 123.45, 1, 2)
        exported = pd.read_csv(BytesIO(forecast_csv(pick, row, result, actual)), parse_dates=["date"])
        forecast = exported[exported.period == "Forecast"]
        self.assertEqual(len(forecast), 11)
        self.assertEqual(forecast.date.min(), ORIGIN)
        np.testing.assert_allclose(forecast.units, row[DAYS[:11]].to_numpy(dtype=float))
        self.assertEqual(forecast.scenario_price.dropna().tolist(), [123.45])
        self.assertAlmostEqual(forecast.units.sum(), forecast_days(result).units.sum())
        self.assertAlmostEqual(forecast.sales_value_inr.sum(), result["potential"], places=2)
        self.assertAlmostEqual(result["covered"] + result["at_risk"], result["potential"])
        self.assertAlmostEqual(exported[exported.period == "Recorded"].sales_value_inr.sum(),
                               actual.revenue.sum())


if __name__ == "__main__":
    unittest.main()
