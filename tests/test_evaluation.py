"""Independent checks for Notebook 9's selection, monthly reports and final test."""

import json
import unittest

import numpy as np
import pandas as pd

from Notebooks import forecast_models as fm, stocksense as ss


OUT = ss.RESULTS_DIR / "evaluation"


def predictions(level, period):
    if period == "test":
        path = OUT / f"test_{level.lower()}_predictions.csv"
    elif level == "Business":
        path = OUT / "validation_business_predictions.csv"
    else:
        name = "ml_category" if level == "Category" else "product"
        path = ss.RESULTS_DIR / f"{name}_predictions.csv"
    keys = ["order_date"] if level == "Business" else ["Month", level]
    types = {"Product": str} if level == "Product" else None
    return pd.read_csv(path, parse_dates=[keys[0]], dtype=types).set_index(keys)


class EvaluationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.selection = json.loads((OUT / "selection.json").read_text(encoding="utf-8"))
        cls.plan = cls.selection["levels"]
        cls.test = {level: predictions(level, "test") for level in cls.plan}

    def test_validation_selection_and_ensemble(self):
        ranks = pd.read_csv(OUT / "validation_scores.csv", index_col=["Level", "Model"])
        self.assertEqual(self.selection["validation_months"], ["2025-07", "2025-08", "2025-09"])
        self.assertEqual(self.selection["test_months"], ["2025-10", "2025-11", "2025-12"])
        self.assertEqual({k: (v["model"], v["alpha"]) for k, v in self.plan.items()}, {
            "Business": ("Ridge_tuned", 10), "Category": ("Lasso_fixed", 0.01),
            "Product": ("Global_Poisson", 0.1),
        })
        for level, count in [("Business", 30), ("Category", 10), ("Product", 7)]:
            self.assertEqual(len(ranks.loc[level]), count)
            self.assertEqual(ranks.loc[level, "MAE"].idxmin(), self.plan[level]["model"])
        business = predictions("Business", "validation")
        ss.check_validation(business, ss.load_daily())
        for family in ["baseline", "smoothing", "statistical", "ml"]:
            original = pd.read_csv(ss.RESULTS_DIR / f"{family}_predictions.csv",
                                   index_col="order_date", parse_dates=True)
            pd.testing.assert_frame_equal(business[original.columns], original)
        expected = (business["Seasonal_Mean_Growth"] + business["SARIMAX"]) / 2
        np.testing.assert_allclose(business["Growth_SARIMAX_50_50"], expected)

    def test_expanding_history_matches_test_exports(self):
        daily = ss.load_daily(include_test=True)
        rates = ss.load_categories(daily)
        units = ss.read_product_panel("product_monthly_demand.csv", rates.index)
        np.testing.assert_array_equal(units.sum(axis=1), daily.total_quantity.resample("MS").sum())
        actuals = {
            "Business": daily.total_quantity.loc[ss.TEST_START:].dropna(),
            "Category": rates.loc[ss.TEST_MONTHS].stack(),
            "Product": units.loc[ss.TEST_MONTHS].stack(),
        }
        for level, actual in actuals.items():
            table = self.test[level]
            self.assertEqual(list(table), ["Actual", self.plan[level]["model"], self.plan[level]["reference"]])
            pd.testing.assert_index_equal(table.index, actual.index)
            np.testing.assert_allclose(table["Actual"], actual)
            self.assertTrue(np.isfinite(table).all().all() and table.ge(0).all().all())
        for month in ss.TEST_MONTHS:
            previous = rates.loc[rates.index < month]
            past = units.loc[units.index < month]
            business = self.test["Business"].loc[ss.forecast_dates(month)]
            categories = self.test["Category"].loc[month]
            products = self.test["Product"].loc[month]
            # Derive the growth reference from product totals independently.
            totals = past.sum(axis=1)
            ratio = totals.tail(3).sum() / totals.iloc[-15:-12].sum()
            expected = totals.iloc[-12] * ratio
            np.testing.assert_allclose(business["Seasonal_Mean_Growth"], expected / 28)
            np.testing.assert_allclose(categories["Seasonal_Mean_Growth"], previous.iloc[-12] * ratio)
            np.testing.assert_allclose(products["Growth_equal"], expected / len(products))
            X, y, future = fm.prepare_month(previous, month)
            ridge = fm.regularized_model("Ridge", 10).fit(X, y)
            lasso = fm.regularized_model("Lasso", 0.01).fit(X, y)
            np.testing.assert_allclose(business["Ridge_tuned"], ridge.predict(future).sum())
            np.testing.assert_allclose(categories["Lasso_fixed"], lasso.predict(future))
            np.testing.assert_allclose(products["Global_Poisson"], fm.global_forecast(past, month))

    def check_scores(self, table, report):
        actual = table["Actual"].to_numpy()
        self.assertEqual(set(report.index), set(table) - {"Actual"})
        for name, row in report.iterrows():
            prediction = table[name].to_numpy()
            error = prediction - actual
            absolute = np.abs(error)
            nz = actual > 0
            expected = {
                "Rows": len(actual), "Actual_mean": actual.mean(), "Forecast_mean": prediction.mean(),
                "MAE": absolute.mean(), "Bias": error.mean(), "MSE": (error ** 2).mean(),
                "RMSE": np.sqrt((error ** 2).mean()), "P95_abs": np.percentile(absolute, 95),
                "Max_abs": absolute.max(), "MAPE (%)": 100 * (absolute[nz] / actual[nz]).mean(),
                "WAPE (%)": 100 * absolute.sum() / actual.sum(),
            }
            for key, value in expected.items():
                self.assertAlmostEqual(row[key], value, msg=f"{name} {key}")

    def test_monthly_and_overall_errors(self):
        for period, months in [("validation", ss.VALIDATION_MONTHS), ("test", ss.TEST_MONTHS)]:
            scores = pd.read_csv(OUT / f"{period}_scores.csv", index_col=["Level", "Model"])
            monthly = pd.read_csv(OUT / f"{period}_monthly.csv", parse_dates=["Month"],
                                  index_col=["Level", "Month", "Model"])
            self.assertEqual(len(monthly), 3 * len(scores))
            for level in self.plan:
                rows = predictions(level, period)
                self.check_scores(rows, scores.loc[level])
                dates = rows.index.get_level_values(0)
                for month in months:
                    block = rows.loc[dates.to_period("M") == month.to_period("M")]
                    self.check_scores(block, monthly.loc[level].loc[month])
