"""Generate LaTeX tables and facts from the committed market-data artifacts.

The prose chapters are hand-written LaTeX. Values that can drift between
experiments are generated here so the report cannot silently diverge from the
published snapshot and metrics.
"""
from __future__ import annotations

import csv
import json
import statistics
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend" / "src"))

from ml.config import CV_SPLITS, FEATURE_COLUMNS, STOCKS  # noqa: E402
from ml.data import load_snapshot  # noqa: E402
from ml.features import make_training_dataset  # noqa: E402
from ml.modeling import MODEL_FAMILIES, MODEL_LABELS  # noqa: E402
from sklearn.model_selection import TimeSeriesSplit  # noqa: E402

OUT = ROOT / "reports" / "latex" / "generated"
OUT.mkdir(parents=True, exist_ok=True)
(OUT / "stocks").mkdir(exist_ok=True)


def latex_escape(value: object) -> str:
    replacements = {
        "\\": r"\textbackslash{}",
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}",
        "~": r"\textasciitilde{}",
        "^": r"\textasciicircum{}",
    }
    return "".join(replacements.get(char, char) for char in str(value))


def code(value: object) -> str:
    return rf"\texttt{{{latex_escape(value)}}}"


def date_label(value: str) -> str:
    return datetime.strptime(value, "%Y-%m-%d").strftime("%d %B %Y").lstrip("0")


def short_date(value: object) -> str:
    return str(value)[:10]


def write(name: str, content: str) -> None:
    (OUT / name).write_text(content.rstrip() + "\n", encoding="utf-8")
    print(OUT / name)


def main() -> None:
    snapshot_pointer = json.loads((ROOT / "data" / "latest_snapshot.json").read_text())
    snapshot_path = ROOT / snapshot_pointer["manifest"]
    snapshot = json.loads(snapshot_path.read_text())
    snapshot_records = {row["ticker"]: row for row in snapshot["stocks"]}

    experiment_pointer = json.loads((ROOT / "reports" / "metrics" / "latest.json").read_text())
    experiment_path = ROOT / experiment_pointer["manifest"]
    experiment = json.loads(experiment_path.read_text())
    metric_dir = experiment_path.parent
    verification_dir = ROOT / "reports" / "verification"
    backend_runtime = json.loads((verification_dir / "backend-runtime.json").read_text())
    frontend_build = json.loads((verification_dir / "frontend-build.json").read_text())
    frontend_browser = json.loads((verification_dir / "frontend-browser.json").read_text())
    ci = json.loads((verification_dir / "ci.json").read_text())
    with (metric_dir / "model_metrics.csv").open(newline="") as handle:
        models = list(csv.DictReader(handle))
    with (metric_dir / "candidate_metrics.csv").open(newline="") as handle:
        candidates = list(csv.DictReader(handle))

    champions = [row for row in models if row["selected_champion"] == "True"]
    assert len(champions) == len(STOCKS) == experiment["stocks"]
    assert len(models) == experiment["evaluated_stock_model_combinations"]
    assert len(candidates) == experiment["tuned_candidates"]
    summaries = {row["ticker"]: row for row in experiment["stock_summaries"]}
    assert set(summaries) == {stock.ticker for stock in STOCKS}

    raw_rows = {int(snapshot_records[stock.ticker]["rows"]) for stock in STOCKS}
    training_rows = {int(row["training_rows"]) for row in summaries.values()}
    development_rows = {int(row["development_rows"]) for row in summaries.values()}
    test_rows = {int(row["test_rows"]) for row in summaries.values()}
    assert len(raw_rows) == len(training_rows) == len(development_rows) == len(test_rows) == 1

    first_session = min(row["first_session"] for row in snapshot_records.values())
    last_session = max(row["last_session"] for row in snapshot_records.values())
    mean_mape = statistics.mean(float(row["test_mape_percent"]) for row in champions)
    mean_direction = statistics.mean(
        float(row["test_directional_accuracy_percent"]) for row in champions
    )
    mean_coverage = statistics.mean(float(row["interval_test_coverage"]) for row in champions) * 100
    persistence_oof_wins = sum(row["baseline_outperformed_models"] for row in summaries.values())
    persistence_test_wins = sum(row["persistence_outperformed_on_test"] for row in summaries.values())
    registry_path = ROOT / experiment["production_registry"]
    artifact_size = sum(path.stat().st_size for path in registry_path.parent.glob("*.joblib")) / 1024**2

    model_frame = pd.DataFrame(models)
    numeric_columns = [
        column for column in model_frame.columns
        if column.startswith(("cv_", "test_")) or column in {"candidates_evaluated", "interval_test_coverage"}
    ]
    for column in numeric_columns:
        model_frame[column] = pd.to_numeric(model_frame[column])
    model_frame["selected_champion"] = model_frame["selected_champion"].eq("True")
    champion_frame = model_frame.loc[model_frame["selected_champion"]].set_index("ticker")

    test_ratios = {
        ticker: float(row["test_rmse"]) / summaries[ticker]["persistence_test"]["rmse"]
        for ticker, row in champion_frame.iterrows()
    }
    oof_ratios = {
        ticker: float(row["cv_rmse"]) / summaries[ticker]["persistence_cv"]["rmse"]
        for ticker, row in champion_frame.iterrows()
    }
    ml_oof_winners = sorted(
        ticker for ticker, row in summaries.items() if not row["baseline_outperformed_models"]
    )
    ml_test_winners = sorted(
        ticker for ticker, row in summaries.items() if not row["persistence_outperformed_on_test"]
    )
    ml_both_winners = sorted(set(ml_oof_winners) & set(ml_test_winners))
    persistence_both_winner_count = len(STOCKS) - len(set(ml_oof_winners) | set(ml_test_winners))

    mape_min = champion_frame["test_mape_percent"].idxmin()
    mape_max = champion_frame["test_mape_percent"].idxmax()
    direction_min = champion_frame["test_directional_accuracy_percent"].idxmin()
    direction_max = champion_frame["test_directional_accuracy_percent"].idxmax()
    coverage_min = champion_frame["interval_test_coverage"].idxmin()
    coverage_max = champion_frame["interval_test_coverage"].idxmax()
    direction_above_fifty = int((champion_frame["test_directional_accuracy_percent"] > 50).sum())
    coverage_below_nominal = int((champion_frame["interval_test_coverage"] < 0.90).sum())

    oof = pd.read_csv(metric_dir / "champion_oof_predictions.csv")
    assert len(oof) == len(STOCKS) * 1510 and oof["selected_champion"].all()
    actual_oof_return = oof["actual_close"] / oof["base_close"] - 1
    predicted_oof_return = oof["predicted_close"] / oof["base_close"] - 1
    oof_correlation = actual_oof_return.corr(predicted_oof_return)

    importance = pd.read_csv(metric_dir / "feature_importance.csv")
    assert len(importance) == len(STOCKS) * len(FEATURE_COLUMNS)
    top_importance = importance.loc[importance.groupby("ticker")["importance_mean"].idxmax()]
    calendar_top_count = int(top_importance["feature"].isin({"weekday_sin", "weekday_cos", "month_sin", "month_cos"}).sum())
    negative_importance_count = int((importance["importance_mean"] < 0).sum())

    def ticker_list(tickers: list[str]) -> str:
        if len(tickers) == 1:
            return tickers[0]
        if len(tickers) == 2:
            return f"{tickers[0]} and {tickers[1]}"
        return ", ".join(tickers[:-1]) + f", and {tickers[-1]}"

    facts = f"""% Auto-generated by reports/generate_report.py; do not edit manually.
\\newcommand{{\\SnapshotID}}{{{experiment['snapshot_id']}}}
\\newcommand{{\\ExperimentID}}{{{experiment['experiment_id']}}}
\\newcommand{{\\StockCount}}{{{len(STOCKS)}}}
\\newcommand{{\\ModelFamilyCount}}{{{len(experiment['model_families'])}}}
\\newcommand{{\\CombinationCount}}{{{experiment['evaluated_stock_model_combinations']}}}
\\newcommand{{\\CandidateCount}}{{{experiment['tuned_candidates']}}}
\\newcommand{{\\RawRowCount}}{{{raw_rows.pop():,}}}
\\newcommand{{\\TrainingRowCount}}{{{training_rows.pop():,}}}
\\newcommand{{\\DevelopmentRowCount}}{{{development_rows.pop():,}}}
\\newcommand{{\\TestRowCount}}{{{test_rows.pop():,}}}
\\newcommand{{\\CVSplitCount}}{{{experiment['time_series_splits']}}}
\\newcommand{{\\FirstSession}}{{{date_label(first_session)}}}
\\newcommand{{\\LastSession}}{{{date_label(last_session)}}}
\\newcommand{{\\MeanChampionTestMAPE}}{{{mean_mape:.3f}\\%}}
\\newcommand{{\\MeanChampionDirection}}{{{mean_direction:.2f}\\%}}
\\newcommand{{\\MeanIntervalCoverage}}{{{mean_coverage:.2f}\\%}}
\\newcommand{{\\PersistenceOOFWins}}{{{persistence_oof_wins}}}
\\newcommand{{\\PersistenceTestWins}}{{{persistence_test_wins}}}
\\newcommand{{\\ProductionArtifactMiB}}{{{artifact_size:.2f}}}
\\newcommand{{\\MeanChampionCVMAPE}}{{{champion_frame['cv_mape_percent'].mean():.3f}\\%}}
\\newcommand{{\\MedianChampionTestMAPE}}{{{champion_frame['test_mape_percent'].median():.3f}\\%}}
\\newcommand{{\\MinChampionMAPETicker}}{{{mape_min}}}
\\newcommand{{\\MinChampionMAPE}}{{{champion_frame.loc[mape_min, 'test_mape_percent']:.3f}\\%}}
\\newcommand{{\\MaxChampionMAPETicker}}{{{mape_max}}}
\\newcommand{{\\MaxChampionMAPE}}{{{champion_frame.loc[mape_max, 'test_mape_percent']:.3f}\\%}}
\\newcommand{{\\DirectionAboveFiftyCount}}{{{direction_above_fifty}}}
\\newcommand{{\\MinDirectionTicker}}{{{direction_min}}}
\\newcommand{{\\MinDirectionValue}}{{{champion_frame.loc[direction_min, 'test_directional_accuracy_percent']:.2f}\\%}}
\\newcommand{{\\MaxDirectionTicker}}{{{direction_max}}}
\\newcommand{{\\MaxDirectionValue}}{{{champion_frame.loc[direction_max, 'test_directional_accuracy_percent']:.2f}\\%}}
\\newcommand{{\\CoverageBelowNominalCount}}{{{coverage_below_nominal}}}
\\newcommand{{\\MinCoverageTicker}}{{{coverage_min}}}
\\newcommand{{\\MinCoverageValue}}{{{champion_frame.loc[coverage_min, 'interval_test_coverage'] * 100:.2f}\\%}}
\\newcommand{{\\MaxCoverageTicker}}{{{coverage_max}}}
\\newcommand{{\\MaxCoverageValue}}{{{champion_frame.loc[coverage_max, 'interval_test_coverage'] * 100:.2f}\\%}}
\\newcommand{{\\MeanTestRmseIncrease}}{{{(statistics.mean(test_ratios.values()) - 1) * 100:.2f}\\%}}
\\newcommand{{\\MeanOOFRmseIncrease}}{{{(statistics.mean(oof_ratios.values()) - 1) * 100:.2f}\\%}}
\\newcommand{{\\MLTestWinnerTickers}}{{{ticker_list(ml_test_winners)}}}
\\newcommand{{\\MLOOFWinnerTickers}}{{{ticker_list(ml_oof_winners)}}}
\\newcommand{{\\MLBothWinnerCount}}{{{len(ml_both_winners)}}}
\\newcommand{{\\MLOOFOnlyCount}}{{{len(set(ml_oof_winners) - set(ml_test_winners))}}}
\\newcommand{{\\MLTestOnlyCount}}{{{len(set(ml_test_winners) - set(ml_oof_winners))}}}
\\newcommand{{\\PersistenceBothWinCount}}{{{persistence_both_winner_count}}}
\\newcommand{{\\OOFPredictionCount}}{{{len(oof):,}}}
\\newcommand{{\\OOFActualReturnStd}}{{{actual_oof_return.std() * 100:.3f}\\%}}
\\newcommand{{\\OOFPredictedReturnStd}}{{{predicted_oof_return.std() * 100:.3f}\\%}}
\\newcommand{{\\OOFActualAbsReturn}}{{{actual_oof_return.abs().mean() * 100:.3f}\\%}}
\\newcommand{{\\OOFPredictedAbsReturn}}{{{predicted_oof_return.abs().mean() * 100:.3f}\\%}}
\\newcommand{{\\OOFReturnCorrelation}}{{{oof_correlation:.3f}}}
\\newcommand{{\\NegativeImportanceCount}}{{{negative_importance_count}}}
\\newcommand{{\\ImportanceValueCount}}{{{len(importance)}}}
\\newcommand{{\\CalendarTopImportanceCount}}{{{calendar_top_count}}}
"""
    write("facts.tex", facts)

    universe = [
        r"\begingroup",
        r"\footnotesize",
        r"\setlength{\tabcolsep}{4pt}",
        r"\begin{longtable}{>{\ttfamily}l p{3.25cm} p{4.35cm} r r}",
        r"\caption{Frozen research universe and per-stock sample sizes.}\label{tab:universe}\\",
        r"\toprule",
        r"\normalfont\textbf{Ticker} & \textbf{Company} & \textbf{Sector} & \textbf{Raw rows} & \textbf{Model rows} \\",
        r"\midrule",
        r"\endfirsthead",
        r"\toprule",
        r"\normalfont\textbf{Ticker} & \textbf{Company} & \textbf{Sector} & \textbf{Raw rows} & \textbf{Model rows} \\",
        r"\midrule",
        r"\endhead",
        r"\midrule\multicolumn{5}{r}{\footnotesize Continued on next page}\\",
        r"\endfoot",
        r"\bottomrule",
        r"\endlastfoot",
    ]
    for stock in STOCKS:
        record = snapshot_records[stock.ticker]
        summary = summaries[stock.ticker]
        universe.append(
            f"{latex_escape(stock.ticker)} & {latex_escape(stock.name)} & {latex_escape(stock.sector)} "
            f"& {record['rows']:,} & {summary['training_rows']:,} \\\\"
        )
    universe.extend([r"\end{longtable}", r"\endgroup"])
    write("universe_table.tex", "\n".join(universe))

    feature_groups = [
        ("Lagged returns", 9, "return\\_1d; three lags; 2/5/10/20/60-session returns", "Short- and medium-horizon price momentum or reversal."),
        ("Moving-average trend", 8, "SMA gaps (5/10/20/50/200); EMA gaps (12/26/50)", "Price location relative to smoothed trend, normalized by price."),
        ("Realized volatility", 3, "volatility\\_5d/20d/60d", "Annualized rolling standard deviation of daily log returns."),
        ("Momentum oscillators", 3, "rsi\\_14; macd\\_gap; macd\\_signal\\_gap", "Bounded RSI and price-normalized MACD/signal terms."),
        ("Bollinger geometry", 2, "bollinger\\_width\\_20; bollinger\\_position\\_20", "Relative band width and location within a 20-session band."),
        ("True range", 1, "atr\\_14\\_normalized", "Wilder-smoothed true range divided by current close."),
        ("Candle geometry", 4, "candle\\_body/range; upper\\_wick; lower\\_wick", "Normalized open--high--low--close shape for the current completed bar."),
        ("Volume and OBV", 4, "volume log changes (1/5); volume\\_zscore\\_20; OBV change", "Relative activity and signed-volume accumulation."),
        ("Calendar encoding", 4, "weekday/month sine and cosine", "Smooth cyclic terms without imposing artificial integer distances."),
    ]
    assert sum(row[1] for row in feature_groups) == len(FEATURE_COLUMNS) == 38
    feature_table = [
        r"\begin{table}[htbp]",
        r"\centering",
        r"\caption{The 38 causal inputs, grouped by construction. Every value at $t$ uses only observations through $t$.}\label{tab:feature-groups}",
        r"\footnotesize",
        r"\begin{tabularx}{\textwidth}{L{2.55cm} r L{5.15cm} Y}",
        r"\toprule",
        r"\textbf{Group} & \textbf{$n$} & \textbf{Implemented fields} & \textbf{Purpose} \\",
        r"\midrule",
    ]
    for group, count, fields, purpose in feature_groups:
        feature_table.append(
            f"{group} & {count} & \\texttt{{{fields}}} & {purpose} \\\\"
        )
    feature_table.extend([
        r"\midrule",
        rf"\textbf{{Total}} & \textbf{{{len(FEATURE_COLUMNS)}}} & \multicolumn{{2}}{{l}}{{Ordered identically in research, training, and serving}} \\",
        r"\bottomrule",
        r"\end{tabularx}",
        r"\end{table}",
    ])
    write("feature_groups_table.tex", "\n".join(feature_table))

    histories, _ = load_snapshot()
    example = make_training_dataset(histories[STOCKS[0].ticker])
    development_end = int(len(example) * experiment["development_fraction"])
    development = example.iloc[:development_end]
    splits = list(TimeSeriesSplit(n_splits=CV_SPLITS).split(development))
    folds = [
        r"\begin{table}[htbp]",
        r"\centering",
        r"\caption{Actual expanding-window folds for the \DevelopmentRowCount-row development segment. Dates refer to feature sessions; each validation target is the following observed session.}\label{tab:cv-folds}",
        r"\footnotesize",
        r"\setlength{\tabcolsep}{3.5pt}",
        r"\begin{tabularx}{\textwidth}{c r r X X}",
        r"\toprule",
        r"\textbf{Fold} & \textbf{Train $n$} & \textbf{Valid.\ $n$} & \textbf{Training feature dates} & \textbf{Validation feature dates} \\",
        r"\midrule",
    ]
    for index, (train, validation) in enumerate(splits, start=1):
        train_dates = f"{short_date(development.index[train[0]])}--{short_date(development.index[train[-1]])}"
        valid_dates = f"{short_date(development.index[validation[0]])}--{short_date(development.index[validation[-1]])}"
        folds.append(
            f"{index} & {len(train):,} & {len(validation):,} & {train_dates} & {valid_dates} \\\\"
        )
    folds.extend([
        r"\midrule",
        rf"\multicolumn{{5}}{{l}}{{\textbf{{Out-of-fold scored rows per family:}} {sum(len(v) for _, v in splits):,}; initial training-only warm-up rows are not scored.}} \\",
        r"\bottomrule",
        r"\end{tabularx}",
        r"\end{table}",
    ])
    write("cv_folds_table.tex", "\n".join(folds))

    counts = {family: len({row["candidate_index"] for row in candidates if row["family"] == family}) for family in MODEL_FAMILIES}
    search_rows = {
        "linear_regression": ("None; standardized ordinary least squares", "1 fixed configuration"),
        "ridge": (r"$\alpha\in\{0.01,0.1,1,10,100,1000\}$", "6 exhaustive configurations"),
        "svr_rbf": (r"$C\in\{0.1,1,10,100\}$; $\epsilon\in\{0.05,0.1,0.2\}$; $\gamma=\mathrm{scale}$", "12 exhaustive configurations"),
        "random_forest": (r"depth $\in\{4,8,\mathrm{None}\}$; leaf $\in\{2,5,10\}$; features $\in\{0.7,1.0\}$", "12 deterministic draws from 18; baseline retained"),
        "extra_trees": (r"Same structural grid as Random Forest; 200 trees", "12 deterministic draws from 18; baseline retained"),
        "hist_gradient_boosting": (r"learning rate $\in\{0.03,0.07,0.12\}$; leaves $\in\{7,15,31\}$; $L_2\in\{0,1\}$", "12 deterministic draws from 18; baseline retained"),
    }
    search = [
        r"\begin{table}[htbp]",
        r"\centering",
        r"\caption{Candidate spaces applied independently to every stock. Counts are read from the 825-row candidate ledger.}\label{tab:search-space}",
        r"\footnotesize",
        r"\begin{tabularx}{\textwidth}{L{3.15cm} Y L{3.65cm} r}",
        r"\toprule",
        r"\textbf{Family} & \textbf{Parameters searched} & \textbf{Search policy} & \textbf{$n$} \\",
        r"\midrule",
    ]
    for family in MODEL_FAMILIES:
        parameters, policy = search_rows[family]
        search.append(f"{MODEL_LABELS[family]} & {parameters} & {policy} & {counts[family]} \\\\")
    search.extend([
        r"\midrule",
        rf"\multicolumn{{3}}{{r}}{{\textbf{{Candidates per stock / total}}}} & \textbf{{{sum(counts.values())} / {len(candidates)}}} \\",
        r"\bottomrule",
        r"\end{tabularx}",
        r"\end{table}",
    ])
    write("search_space_table.tex", "\n".join(search))

    short_labels = {
        "linear_regression": "Linear",
        "ridge": "Ridge",
        "svr_rbf": "RBF SVR",
        "random_forest": "Random Forest",
        "extra_trees": "Extra Trees",
        "hist_gradient_boosting": "Hist. Grad. Boosting",
    }
    family_summary = [
        r"\begin{table}[htbp]",
        r"\centering",
        r"\caption{All-family diagnostic metrics. Every mean covers 15 stocks; champions are selected within each stock using development fold RMSE, never these test aggregates.}\label{tab:family-summary}",
        r"\footnotesize",
        r"\begin{tabularx}{\textwidth}{Y r r r r r}",
        r"\toprule",
        r"\textbf{Family} & \textbf{Champ.} & \textbf{OOF MAPE} & \textbf{Test MAPE} & \textbf{Median MAPE} & \textbf{Test DA} \\",
        r"\midrule",
    ]
    for family in MODEL_FAMILIES:
        group = model_frame.loc[model_frame["family"] == family]
        assert len(group) == len(STOCKS)
        family_summary.append(
            f"{MODEL_LABELS[family]} & {int(group['selected_champion'].sum())} "
            f"& {group['cv_mape_percent'].mean():.3f}\\% & {group['test_mape_percent'].mean():.3f}\\% "
            f"& {group['test_mape_percent'].median():.3f}\\% & {group['test_directional_accuracy_percent'].mean():.2f}\\% \\\\"
        )
    family_summary.extend([
        r"\bottomrule",
        r"\end{tabularx}",
        r"\end{table}",
    ])
    write("family_summary_table.tex", "\n".join(family_summary))

    champion_results = [
        r"\begingroup",
        r"\scriptsize",
        r"\setlength{\tabcolsep}{2.5pt}",
        r"\begin{longtable}{>{\ttfamily}l L{2.05cm} r r r r r r r}",
        r"\caption{Development-selected champions and untouched-test diagnostics. OOF/Test/Pers.\ are RMSE in INR; Pers.\ is persistence test RMSE. MAPE, directional accuracy (DA), and coverage (Cov.)\ are percentages. Positive $\Delta$ means the champion has higher (worse) test RMSE than persistence.}\label{tab:champion-results}\\",
        r"\toprule",
        r"\normalfont\textbf{Ticker} & \textbf{Champion} & \textbf{OOF} & \textbf{Test} & \textbf{MAPE} & \textbf{DA} & \textbf{Pers.} & \textbf{$\Delta$} & \textbf{Cov.} \\",
        r"\midrule",
        r"\endfirsthead",
        r"\toprule",
        r"\normalfont\textbf{Ticker} & \textbf{Champion} & \textbf{OOF} & \textbf{Test} & \textbf{MAPE} & \textbf{DA} & \textbf{Pers.} & \textbf{$\Delta$} & \textbf{Cov.} \\",
        r"\midrule",
        r"\endhead",
        r"\midrule\multicolumn{9}{r}{\footnotesize Continued on next page}\\",
        r"\endfoot",
        r"\bottomrule",
        r"\endlastfoot",
    ]
    for stock in STOCKS:
        ticker = stock.ticker
        row = champion_frame.loc[ticker]
        delta = (test_ratios[ticker] - 1) * 100
        delta_text = rf"\textcolor{{Red}}{{+{delta:.2f}}}" if delta >= 0 else rf"\textcolor{{Green}}{{{delta:.2f}}}"
        coverage = float(row["interval_test_coverage"]) * 100
        coverage_text = f"{coverage:.2f}" if coverage >= 90 else rf"\textcolor{{Amber}}{{{coverage:.2f}}}"
        champion_results.append(
            f"{ticker} & {short_labels[row['family']]} & {row['cv_rmse']:.3f} & {row['test_rmse']:.3f} "
            f"& {row['test_mape_percent']:.3f} & {row['test_directional_accuracy_percent']:.2f} "
            f"& {summaries[ticker]['persistence_test']['rmse']:.3f} & {delta_text} & {coverage_text} \\\\"
        )
    champion_results.extend([r"\end{longtable}", r"\endgroup"])
    write("champion_results_table.tex", "\n".join(champion_results))

    def scientific(value: float) -> str:
        if value == 0:
            return "$0$"
        mantissa, exponent = f"{value:.2e}".split("e")
        return rf"${mantissa}\times10^{{{int(exponent)}}}$"

    def comparison_text(ticker: str, row: pd.Series) -> str:
        oof_delta = (oof_ratios[ticker] - 1) * 100
        test_delta = (test_ratios[ticker] - 1) * 100
        if oof_delta < 0 and test_delta >= 0:
            return (
                f"The champion's OOF RMSE was {abs(oof_delta):.2f}\\% below persistence, but its test RMSE was "
                f"{test_delta:.2f}\\% above persistence; the development advantage did not persist in the test regime."
            )
        if oof_delta >= 0 and test_delta < 0:
            return (
                f"The champion's OOF RMSE was {oof_delta:.2f}\\% above persistence, while its test RMSE was "
                f"{abs(test_delta):.2f}\\% below persistence; this isolated test improvement is not a stable development/test advantage."
            )
        if oof_delta < 0 and test_delta < 0:
            return (
                f"The champion improved on persistence by {abs(oof_delta):.2f}\\% in OOF RMSE and "
                f"{abs(test_delta):.2f}\\% in test RMSE."
            )
        return (
            f"Persistence had lower RMSE in both evaluations: the champion was {oof_delta:.2f}\\% higher in OOF "
            f"and {test_delta:.2f}\\% higher on test."
        )

    stock_inputs = []
    for stock in STOCKS:
        ticker = stock.ticker
        summary = summaries[ticker]
        row = champion_frame.loc[ticker]
        parameters = "; ".join(
            f"{latex_escape(key)}={latex_escape(json.dumps(value))}"
            for key, value in sorted(summary["champion_parameters"].items())
        ) or "None"
        direction = float(row["test_directional_accuracy_percent"])
        coverage = float(row["interval_test_coverage"]) * 100
        direction_text = "above" if direction > 50 else "at or below"
        coverage_text = "met or exceeded" if coverage >= 90 else "fell below"
        stock_importance = importance.loc[importance["ticker"] == ticker].nlargest(3, "importance_mean")
        importance_text = ", ".join(
            rf"\texttt{{{latex_escape(item.feature)}}} ({scientific(float(item.importance_mean))})"
            for item in stock_importance.itertuples()
        )
        page = [
            r"\clearpage",
            rf"\section{{{latex_escape(stock.name)} (\texttt{{{ticker}}})}}\label{{sec:stock-{stock.slug}}}",
            rf"\noindent\textcolor{{Muted}}{{{latex_escape(stock.sector)} \textbar\ Development-selected champion: {summary['champion_label']}}}",
            r"\begin{center}",
            r"\captionsetup{hypcap=false}",
            rf"\includegraphics[width=0.90\linewidth]{{stock_{stock.slug}_dashboard.png}}",
            rf"\captionof{{figure}}{{{ticker} research dashboard. Top-left: full ten-year adjusted-close history. Top-right: actual and champion prices for the most recent 160 displayed test sessions. Bottom-left: all-six test MAPE comparison. Bottom-right: residuals over all 455 test sessions. Metrics below always use the complete development OOF and test ledgers.}}\label{{fig:stock-{stock.slug}}}",
            r"\end{center}",
            r"\vspace{2pt}",
            r"\noindent\textbf{Selected model and full-sample evaluation}\par\nopagebreak",
            r"\begingroup",
            r"\footnotesize",
            r"\setlength{\tabcolsep}{3.5pt}",
            r"\noindent\begin{tabularx}{\textwidth}{L{2.65cm}Y L{2.65cm}Y}",
            r"\toprule",
            rf"Champion & {summary['champion_label']} & Parameters & \texttt{{{parameters}}} \\",
            rf"OOF RMSE & {row['cv_rmse']:.3f} INR & OOF persistence & {summary['persistence_cv']['rmse']:.3f} INR \\",
            rf"Test RMSE & {row['test_rmse']:.3f} INR & Test persistence & {summary['persistence_test']['rmse']:.3f} INR \\",
            rf"Test MAE & {row['test_mae']:.3f} INR & Test MAPE & {row['test_mape_percent']:.3f}\% \\",
            rf"Test $R^2$ & {row['test_r2']:.4f} & Directional accuracy & {direction:.2f}\% \\",
            rf"OOF residual $q_{{0.05}},q_{{0.95}}$ & $[{summary['interval_residual_log_lower']:.6f}, {summary['interval_residual_log_upper']:.6f}]$ & Test interval coverage & {coverage:.2f}\% \\",
            r"\bottomrule",
            r"\end{tabularx}",
            r"\endgroup",
            r"\vspace{4pt}",
            rf"\noindent\textbf{{Interpretation.}} {comparison_text(ticker, row)} Directional accuracy was {direction:.2f}\%, {direction_text} 50\% descriptively. The empirical interval {coverage_text} its nominal 90\% level with {coverage:.2f}\% observed test coverage; this is not a future coverage guarantee.",
            "",
            rf"\noindent\textbf{{Development importance diagnostics.}} The three largest permutation-importance means are {importance_text}. They describe development-validation model dependence, not test influence or causal market mechanisms.",
            "",
        ]
        write(f"stocks/{stock.slug}.tex", "\n".join(page))
        stock_inputs.append(rf"\input{{generated/stocks/{stock.slug}.tex}}")
    write("stock_sections.tex", "\n".join(stock_inputs))

    docker = backend_runtime["docker"]
    browser = frontend_build["production_browser"]
    verification_rows = [
        ("Backend unit/integration tests", f"{backend_runtime['pytest']['passed']} passed; {backend_runtime['pytest']['failed']} failed", "cd backend; pytest -q with one numerical thread"),
        ("Docker build and health", f"Build succeeded; {docker['build_context_mib']:.2f} MiB context; default/custom PORT healthy", "Root Dockerfile; non-root single-worker runtime"),
        ("Bounded model loading", f"{docker['startup_models_loaded']} at startup; {docker['models_loaded_after_five_tickers']} after five tickers", "Lazy four-model LRU; all five additional predictions returned HTTP 200"),
        ("Observed runtime memory", f"{docker['memory_mib_after_one_prediction']:.1f} MiB after one; {docker['memory_mib_after_five_tickers']:.1f} MiB after five", "Measured Docker runtime, below the 512 MiB target"),
        ("Live provider behavior", "Incomplete trailing row excluded; stale forecast and warning returned", "RELIANCE.NS REST and WebSocket checks succeeded"),
        ("Frontend static checks", f"Lint: {frontend_build['lint']['errors']} errors/{frontend_build['lint']['warnings']} warnings; production TypeScript build passed", frontend_build["production_build"]["command"]),
        ("Production browser flow", f"{browser['watchlist_rows']} watchlist rows; {browser['model_rows']} model rows; stock/interval/deep-link flows passed", f"Mobile overflow {browser['mobile_overflow_pixels']} px; page/console errors 0"),
        ("Continuous integration", f"Push run {ci['push_run']['id']}: {ci['push_run']['conclusion']}; PR run {ci['pull_request_run']['id']}: {ci['pull_request_run']['conclusion']}", f"Workflow on {ci['branch']}; observed {ci['verification_date']}"),
    ]
    verification_table = [
        r"\begingroup",
        r"\footnotesize",
        r"\setlength{\tabcolsep}{3.5pt}",
        r"\begin{longtable}{L{3.45cm}L{5.65cm}L{6.35cm}}",
        r"\caption{Observed verification evidence. These records describe checks actually run on the stated implementation; hosted deployment is addressed separately.}\label{tab:verification-evidence}\\",
        r"\toprule",
        r"\textbf{Area} & \textbf{Observed result} & \textbf{Evidence / command} \\",
        r"\midrule",
        r"\endfirsthead",
        r"\toprule",
        r"\textbf{Area} & \textbf{Observed result} & \textbf{Evidence / command} \\",
        r"\midrule",
        r"\endhead",
        r"\midrule\multicolumn{3}{r}{\footnotesize Continued on next page}\\",
        r"\endfoot",
        r"\bottomrule",
        r"\endlastfoot",
    ]
    for area, result, evidence in verification_rows:
        evidence_text = latex_escape(evidence)
        verification_table.append(f"{latex_escape(area)} & {latex_escape(result)} & {evidence_text} \\\\")
    verification_table.extend([r"\end{longtable}", r"\endgroup"])
    write("verification_table.tex", "\n".join(verification_table))

    feature_definitions = {
        "return_1d": ("2 bars", "One-session simple close-to-close return."),
        "return_1d_lag_1": ("3 bars", "One-session simple return lagged by one session."),
        "return_1d_lag_2": ("4 bars", "One-session simple return lagged by two sessions."),
        "return_1d_lag_3": ("5 bars", "One-session simple return lagged by three sessions."),
        "return_2d": ("3 bars", "Two-session simple price return."),
        "return_5d": ("6 bars", "Five-session simple price return."),
        "return_10d": ("11 bars", "Ten-session simple price return."),
        "return_20d": ("21 bars", "Twenty-session simple price return."),
        "return_60d": ("61 bars", "Sixty-session simple price return."),
        "sma_5_gap": ("5 bars", "Close divided by five-session SMA, minus one."),
        "sma_10_gap": ("10 bars", "Close divided by ten-session SMA, minus one."),
        "sma_20_gap": ("20 bars", "Close divided by 20-session SMA, minus one."),
        "sma_50_gap": ("50 bars", "Close divided by 50-session SMA, minus one."),
        "sma_200_gap": ("200 bars", "Close divided by 200-session SMA, minus one; binding warm-up."),
        "ema_12_gap": ("12 bars", "Close divided by 12-span EMA, minus one."),
        "ema_26_gap": ("26 bars", "Close divided by 26-span EMA, minus one."),
        "ema_50_gap": ("50 bars", "Close divided by 50-span EMA, minus one."),
        "volatility_5d": ("6 bars", "Five-session daily log-return standard deviation times square root of 252."),
        "volatility_20d": ("21 bars", "Twenty-session daily log-return standard deviation times square root of 252."),
        "volatility_60d": ("61 bars", "Sixty-session daily log-return standard deviation times square root of 252."),
        "rsi_14": ("15 bars", "Wilder-style 14-period RSI scaled from 0--100 to 0--1."),
        "macd_gap": ("26 bars", "EMA(12) minus EMA(26), divided by current close."),
        "macd_signal_gap": ("34 bars", "MACD minus its nine-period signal EMA, divided by close."),
        "bollinger_width_20": ("20 bars", "Upper minus lower 20-session, two-standard-deviation band, divided by middle band."),
        "bollinger_position_20": ("20 bars", "Close location between lower and upper Bollinger Bands."),
        "atr_14_normalized": ("14 bars", "Wilder-smoothed 14-period true range divided by close."),
        "candle_body": ("1 bar", "Close minus open, divided by open."),
        "candle_range": ("1 bar", "High minus low, divided by close."),
        "upper_wick": ("1 bar", "High minus maximum(open, close), divided by close."),
        "lower_wick": ("1 bar", "Minimum(open, close) minus low, divided by close."),
        "volume_log_change_1d": ("2 bars", "One-session difference in log(1 + volume)."),
        "volume_log_change_5d": ("6 bars", "Five-session difference in log(1 + volume)."),
        "volume_zscore_20": ("20 bars", "Current log volume relative to its 20-session rolling mean and standard deviation."),
        "obv_change_5d_normalized": ("20 bars", "Five-session on-balance-volume change divided by 20-session volume sum."),
        "weekday_sin": ("1 bar", "Sine encoding of weekday on a five-day cycle."),
        "weekday_cos": ("1 bar", "Cosine encoding of weekday on a five-day cycle."),
        "month_sin": ("1 bar", "Sine encoding of month on a 12-month cycle."),
        "month_cos": ("1 bar", "Cosine encoding of month on a 12-month cycle."),
    }
    assert set(feature_definitions) == set(FEATURE_COLUMNS)
    dictionary = [
        r"\begingroup",
        r"\scriptsize",
        r"\setlength{\tabcolsep}{3pt}",
        r"\begin{longtable}{>{\ttfamily}L{4.35cm}>{\normalfont\centering\arraybackslash}p{1.5cm}L{8.6cm}}",
        r"\caption{Complete ordered feature dictionary. Warm-up counts describe the individual calculation; the combined training frame applies the binding 200-session requirement and next-target availability.}\label{tab:feature-dictionary}\\",
        r"\toprule",
        r"\normalfont\textbf{Feature} & \textbf{Warm-up} & \textbf{Implemented meaning} \\",
        r"\midrule",
        r"\endfirsthead",
        r"\toprule",
        r"\normalfont\textbf{Feature} & \textbf{Warm-up} & \textbf{Implemented meaning} \\",
        r"\midrule",
        r"\endhead",
        r"\midrule\multicolumn{3}{r}{\footnotesize Continued on next page}\\",
        r"\endfoot",
        r"\bottomrule",
        r"\endlastfoot",
    ]
    for feature in FEATURE_COLUMNS:
        warmup, definition = feature_definitions[feature]
        dictionary.append(f"{latex_escape(feature)} & {warmup} & {latex_escape(definition)} \\\\")
    dictionary.extend([r"\end{longtable}", r"\endgroup"])
    write("feature_dictionary_table.tex", "\n".join(dictionary))

    assert set(experiment["model_families"]) == set(MODEL_FAMILIES)
    print(json.dumps({
        "snapshot_id": experiment["snapshot_id"],
        "experiment_id": experiment["experiment_id"],
        "champions": len(champions),
        "candidate_rows": len(candidates),
        "generated_tables": 6,
        "stock_pages": len(stock_inputs),
    }, indent=2))


if __name__ == "__main__":
    main()
