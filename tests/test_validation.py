"""Run from the repository root with python -m unittest discover -s tests."""

import unittest

import numpy as np
import pandas as pd

from Notebooks import stocksense as ss


class ForecastTests(unittest.TestCase):
    def test_zero_actual_and_bias_direction(self):
        # Absolute errors 2 and 1. Only the second day has a defined percentage.
        scores = ss.evaluate_forecast(pd.Series([0, 10]), pd.Series([2, 9]))
        self.assertEqual(scores["MAE"], 1.5)
        self.assertEqual(scores["MSE"], 2.5)
        self.assertAlmostEqual(scores["RMSE"], 2.5 ** 0.5)
        self.assertEqual(scores["MAPE (%)"], 10)
        self.assertEqual(scores["WAPE (%)"], 30)
        self.assertEqual(scores["Bias"], 0.5)

    def test_all_zero_demand(self):
        scores = ss.evaluate_forecast(pd.Series([0, 0]), pd.Series([0, 4]))
        self.assertEqual(scores["MAE"], 2)
        self.assertTrue(np.isnan(scores["MAPE (%)"]))
        self.assertTrue(np.isnan(scores["WAPE (%)"]))

    def test_invalid_forecasts(self):
        actual = pd.Series([1.0, 2.0])
        for bad in [actual[::-1], actual.iloc[:1], pd.Series([1, np.inf]), pd.Series([1, np.nan])]:
            with self.assertRaises(ValueError):
                ss.evaluate_forecast(actual, bad)

    def test_validation_dates_and_actuals(self):
        daily = ss.load_daily()
        self.assertEqual(daily.index.max(), pd.Timestamp("2025-09-30"))
        self.assertTrue(daily.loc["2025-06-29":"2025-06-30"].isna().all().all())
        actual = daily.loc["2025-07":, "total_quantity"].dropna()
        self.assertEqual(len(actual), 84)
        good = pd.DataFrame({"Actual": actual, "Model": actual})
        ss.check_validation(good, daily)
        for bad in [good.iloc[1:], good[::-1], good.assign(Actual=actual + 1)]:
            with self.assertRaises(ValueError):
                ss.check_validation(bad, daily)

    def test_ml_category_forecasts_reconcile(self):
        category = pd.read_csv(
            ss.RESULTS_DIR / "ml_category_predictions.csv", parse_dates=["Month"]
        ).set_index(["Month", "Category"])
        source = pd.read_csv(
            ss.PROCESSED_DIR / "category_demand.csv", index_col="order_date", parse_dates=True
        ).loc["2025-07":"2025-09"]
        expected = source.resample("MS").mean().stack()
        self.assertTrue(category.index.equals(expected.index))
        np.testing.assert_allclose(category["Actual"], expected)
        self.assertTrue(np.isfinite(category).all().all())
        self.assertTrue(category.ge(0).all().all())

        daily = pd.read_csv(ss.RESULTS_DIR / "ml_predictions.csv", index_col=0, parse_dates=True)
        baseline = pd.read_csv(ss.RESULTS_DIR / "baseline_predictions.csv", index_col=0, parse_dates=True)
        daily["Seasonal_Mean_Growth"] = baseline["Seasonal_Mean_Growth"]
        self.assertEqual(set(category), set(daily))
        for model in daily.columns.drop("Actual"):
            totals = category[model].groupby(level="Month").sum()
            np.testing.assert_allclose(daily[model], totals.to_numpy().repeat(28))
        scores = pd.read_csv(ss.RESULTS_DIR / "ml_category_results.csv", index_col="Model")
        pd.testing.assert_frame_equal(scores, ss.score_models(category))

    def test_product_history_and_forecasts_align(self):
        data = pd.read_csv(
            ss.PROCESSED_DIR / "product_monthly_demand.csv",
            index_col=0, parse_dates=True, nrows=21,
        )
        daily = ss.load_daily()
        recorded = daily["total_quantity"].resample("MS").sum(min_count=28)
        self.assertTrue(data.index.equals(recorded.index))
        np.testing.assert_array_equal(data.sum(axis=1), recorded)
        training = data.loc[:ss.TRAIN_END]
        self.assertTrue(training.gt(0).any().all())
        self.assertEqual(training.shape, (18, 8000))
        self.assertEqual(training.eq(0).to_numpy().sum(), 7709)

        forecasts = pd.read_csv(
            ss.RESULTS_DIR / "product_predictions.csv", parse_dates=["Month"], dtype={"Product": str}
        ).set_index(["Month", "Product"])
        expected = data.loc[ss.VALIDATION_MONTHS].stack()
        self.assertTrue(forecasts.index.is_unique and forecasts.index.equals(expected.index))
        np.testing.assert_array_equal(forecasts["Actual"], expected)
        self.assertTrue(np.isfinite(forecasts).all().all() and forecasts.ge(0).all().all())
        growth = pd.read_csv(
            ss.RESULTS_DIR / "baseline_predictions.csv", index_col=0, parse_dates=True
        )["Seasonal_Mean_Growth"].resample("MS").sum()
        for month in ss.VALIDATION_MONTHS:
            past = data.loc[data.index < month]
            rows = forecasts.loc[month]
            np.testing.assert_array_equal(rows["Last_month"], past.iloc[-1])
            np.testing.assert_array_equal(rows["Last_year"], past.iloc[-12])
            np.testing.assert_allclose(rows["Mean_3"], past.tail(3).mean())
            np.testing.assert_allclose(rows["History_mean"], past.mean())
            np.testing.assert_allclose(rows["Growth_equal"], growth.loc[month] / len(rows))
            # Recreate the two smoothing updates on a single product with gaps.
            history = past["57"]
            probability, size = 2 / 3, 4.0  # First three observations are 3, 0, 5.
            for units in history.iloc[3:]:
                probability = 0.8 * probability + 0.2 * (units > 0)
                if units > 0:
                    size = 0.8 * size + 0.2 * units
            self.assertAlmostEqual(rows.loc["57", "TSB"], probability * size)

    def test_product_scores_include_zero_months(self):
        predictions = pd.read_csv(ss.RESULTS_DIR / "product_predictions.csv", index_col=[0, 1])
        scores = pd.read_csv(ss.RESULTS_DIR / "product_results.csv", index_col="Model")
        self.assertEqual(set(scores.index), {
            "Last_month", "Last_year", "Mean_3", "History_mean", "Growth_equal", "TSB", "Global_Poisson"
        })
        self.assertEqual(set(predictions), set(scores.index) | {"Actual"})
        actual = predictions["Actual"]
        self.assertEqual(actual.eq(0).sum(), 1078)
        errors = predictions[scores.index].sub(actual, axis=0)
        np.testing.assert_allclose(scores["MAE"], errors.abs().mean())
        np.testing.assert_allclose(scores["Bias"], errors.mean())
        np.testing.assert_allclose(scores["MSE"], errors.pow(2).mean())
        np.testing.assert_allclose(scores["RMSE"], np.sqrt(errors.pow(2).mean()))
        np.testing.assert_allclose(scores["WAPE (%)"], 100 * errors.abs().sum() / actual.sum())
        positive = actual.gt(0)
        pct = errors.loc[positive].abs().div(actual.loc[positive], axis=0)
        np.testing.assert_allclose(scores["MAPE (%)"], 100 * pct.mean())

    def test_regularization_trials_use_earlier_months(self):
        trials = pd.read_csv(ss.RESULTS_DIR / "ml_alpha_trials.csv", parse_dates=["Month"])
        self.assertEqual(set(trials["Model"]), {"Ridge", "Lasso"})
        self.assertEqual(len(trials), 18)
        self.assertTrue(trials["Month"].lt(ss.VALIDATION_MONTHS[0]).all())
        for model, candidates in {"Ridge": [0.1, 1, 10], "Lasso": [0.001, 0.01, 0.1]}.items():
            grid = trials.loc[trials["Model"] == model].pivot(
                index="Alpha", columns="Month", values="MAE"
            )
            np.testing.assert_allclose(grid.index, candidates)
            self.assertTrue(grid.columns.equals(pd.date_range("2025-04-01", periods=3, freq="MS")))
            self.assertTrue(np.isfinite(grid).all().all() and grid.ge(0).all().all())

    def test_tree_tuning_selects_lowest_practice_mae(self):
        trials = pd.read_csv(ss.RESULTS_DIR / "ml_tree_trials.csv")
        months = ["2025-04", "2025-05", "2025-06"]
        self.assertEqual(list(trials.filter(regex=r"^\d{4}-\d{2}$")), months)
        self.assertTrue(np.isfinite(trials[months]).all().all() and trials[months].ge(0).all().all())
        np.testing.assert_allclose(trials["Mean_MAE"], trials[months].mean(axis=1))
        self.assertEqual(set(trials["Model"]), {"Random_Forest", "XGBoost"})
        for name, grid in trials.groupby("Model"):
            param = "min_samples_leaf" if name == "Random_Forest" else "learning_rate"
            self.assertEqual(len(grid), 6)
            self.assertTrue(grid[["max_depth", param]].notna().all().all())
            self.assertFalse(grid.duplicated(["max_depth", param]).any())
            selected = grid.loc[grid["Selected"], "Mean_MAE"]
            self.assertEqual(len(selected), 1)
            self.assertAlmostEqual(selected.item(), grid["Mean_MAE"].min())

    def test_tree_importance_and_permutation_errors(self):
        splits = pd.read_csv(ss.RESULTS_DIR / "ml_tree_importance.csv", index_col="Feature")
        self.assertTrue(splits.index.is_unique and len(splits) == 29)
        self.assertTrue(np.isfinite(splits).all().all() and splits.ge(0).all().all())
        self.assertAlmostEqual(splits["Forest MDI (%)"].sum(), 100)
        self.assertTrue(splits.loc[splits["XGB splits"] == 0, "XGB mean gain"].eq(0).all())

        changes = pd.read_csv(ss.RESULTS_DIR / "ml_permutation_importance.csv", parse_dates=["Month"])
        forecasts = pd.read_csv(ss.RESULTS_DIR / "ml_category_predictions.csv", parse_dates=["Month"])
        groups = ["Previous month", "Three-month mean", "Both demand features", "Category indicators"]
        expected = pd.MultiIndex.from_product([ss.VALIDATION_MONTHS, ["Random_Forest", "XGBoost"], groups])
        keys = changes.set_index(["Month", "Model", "Group"]).index
        self.assertTrue(keys.is_unique and keys.sort_values().equals(expected.sort_values()))
        for name, rows in changes.groupby("Model"):
            errors = (forecasts[name] - forecasts["Actual"]).abs().groupby(forecasts["Month"]).mean()
            np.testing.assert_allclose(rows["Original_MAE"], rows["Month"].map(errors))
        self.assertTrue(np.isfinite(changes["Shuffled_MAE"]).all() and changes["Shuffled_MAE"].ge(0).all())
        np.testing.assert_allclose(changes["MAE_change"], changes["Shuffled_MAE"] - changes["Original_MAE"])

    def test_saved_results_agree_with_predictions(self):
        daily = ss.load_daily()
        for family, count in [("baseline", 6), ("smoothing", 3), ("statistical", 11), ("ml", 9)]:
            with self.subTest(family=family):
                forecasts = pd.read_csv(
                    ss.RESULTS_DIR / f"{family}_predictions.csv",
                    index_col="order_date", parse_dates=True,
                )
                ss.check_validation(forecasts, daily)
                scores = pd.read_csv(ss.RESULTS_DIR / f"{family}_results.csv", index_col="Model")
                self.assertEqual(len(scores), count)
                errors = forecasts.drop(columns="Actual").sub(forecasts["Actual"], axis=0)
                self.assertEqual(set(errors), set(scores.index))
                self.assertTrue(np.isfinite(errors).all().all())
                errors = errors[scores.index]
                np.testing.assert_allclose(scores["MAE"], errors.abs().mean())
                np.testing.assert_allclose(scores["Bias"], errors.mean(), atol=1e-10)
                np.testing.assert_allclose(scores["RMSE"], (errors ** 2).mean() ** 0.5)
                np.testing.assert_allclose(scores["MSE"], (errors ** 2).mean())
                pct = errors.abs().div(forecasts["Actual"].replace(0, np.nan).abs(), axis=0)
                np.testing.assert_allclose(scores["MAPE (%)"], pct.mean() * 100)
                wape = errors.abs().sum() * 100 / forecasts["Actual"].abs().sum()
                np.testing.assert_allclose(scores["WAPE (%)"], wape)
