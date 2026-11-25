"""Phase 1: create every report figure from committed experiment artifacts."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend" / "src"))
from ml.config import STOCKS  # noqa: E402
from ml.data import load_snapshot  # noqa: E402
from ml.features import make_feature_frame  # noqa: E402

OUT = ROOT / "reports" / "figures"
OUT.mkdir(parents=True, exist_ok=True)
sns.set_theme(style="whitegrid", context="paper")
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.titlesize": 12, "axes.titleweight": "bold"})
BLUE, GREEN, AMBER, RED, SLATE = "#2563eb", "#059669", "#d97706", "#e11d48", "#475569"


def save(fig: plt.Figure, name: str) -> None:
    fig.savefig(OUT / name, dpi=170, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(name)


def load_results():
    pointer = json.loads((ROOT / "reports" / "metrics" / "latest.json").read_text())
    experiment_path = ROOT / pointer["manifest"]
    experiment = json.loads(experiment_path.read_text())
    directory = experiment_path.parent
    return (
        experiment,
        pd.read_csv(directory / "model_metrics.csv"),
        pd.read_csv(directory / "test_predictions.csv", parse_dates=["session", "target_date"]),
        pd.read_csv(directory / "champion_oof_predictions.csv", parse_dates=["session", "target_date"]),
        pd.read_csv(directory / "feature_importance.csv"),
    )


def diagram(name: str, title: str, columns: list[list[tuple[str, str]]]) -> None:
    """Draw six ordered stages in a bounded, edge-connected serpentine flow."""
    if len(columns) != 3 or any(len(boxes) != 2 for boxes in columns):
        raise ValueError("Flow diagrams require three column pairs (six stages)")

    fig, ax = plt.subplots(figsize=(12, 5.4))
    ax.set(xlim=(0, 1), ylim=(0, 1))
    ax.axis("off")
    ax.set_title(title, pad=18)

    stages = [box for pair in columns for box in pair]
    width, height = 0.26, 0.23
    xs = [0.04, 0.37, 0.70]
    top_y, bottom_y = 0.60, 0.18
    positions = [
        (xs[0], top_y),
        (xs[1], top_y),
        (xs[2], top_y),
        (xs[2], bottom_y),
        (xs[1], bottom_y),
        (xs[0], bottom_y),
    ]

    for index, ((heading, detail), (x, y)) in enumerate(zip(stages, positions), start=1):
        patch = FancyBboxPatch(
            (x, y),
            width,
            height,
            boxstyle="round,pad=0.012",
            facecolor="#eff6ff",
            edgecolor="#60a5fa",
            linewidth=1.3,
            zorder=2,
        )
        ax.add_patch(patch)
        ax.text(
            x + 0.018,
            y + height - 0.035,
            f"{index:02d}",
            ha="left",
            va="center",
            fontsize=7,
            weight="bold",
            color=BLUE,
            zorder=3,
        )
        ax.text(
            x + width / 2,
            y + 0.145,
            heading,
            ha="center",
            va="center",
            weight="bold",
            color="#1e3a8a",
            zorder=3,
        )
        ax.text(
            x + width / 2,
            y + 0.062,
            detail,
            ha="center",
            va="center",
            fontsize=7.5,
            color="#475569",
            zorder=3,
        )

    arrow = {"arrowstyle": "-|>", "color": SLATE, "lw": 1.6, "mutation_scale": 16}
    top_mid = top_y + height / 2
    bottom_mid = bottom_y + height / 2
    connections = [
        ((xs[0] + width, top_mid), (xs[1], top_mid)),
        ((xs[1] + width, top_mid), (xs[2], top_mid)),
        ((xs[2] + width / 2, top_y), (xs[2] + width / 2, bottom_y + height)),
        ((xs[2], bottom_mid), (xs[1] + width, bottom_mid)),
        ((xs[1], bottom_mid), (xs[0] + width, bottom_mid)),
    ]
    for start, end in connections:
        ax.annotate("", xy=end, xytext=start, arrowprops=arrow, zorder=4)

    save(fig, name)


def main() -> None:
    histories, snapshot = load_snapshot()
    experiment, models, test_predictions, oof, importance = load_results()
    champions = models[models["selected_champion"]].copy()
    summaries = {row["ticker"]: row for row in experiment["stock_summaries"]}
    labels = {stock.ticker: stock.ticker.replace(".NS", "") for stock in STOCKS}

    diagram("system_architecture.png", "Offline research and lightweight inference architecture", [
        [("Immutable snapshot", "10 years · 15 CSVs\nSHA-256 manifest"), ("Shared features", "38 causal OHLCV\nand calendar inputs")],
        [("Chronological experiments", "80% development + 5 folds\n20% untouched test"), ("Atomic model registry", "90 evaluations\n15 compressed champions")],
        [("FastAPI inference", "Recent yfinance bars\n4-model lazy LRU"), ("Next.js dashboard", "Forecast + interval\nmetrics + warnings")],
    ])
    diagram("chronological_protocol.png", "Chronological development, cross-validation, and untouched testing", [
        [("Development: 1,817 rows", "Oldest 80%\nNo test leakage"), ("Five expanding folds", "Fit preprocessing in-fold\nSelect hyperparameters")],
        [("Select champion", "Lowest mean fold RMSE\nTest remains hidden"), ("Untouched test: 455 rows", "Jan 2025–Nov 2026\nReport once")],
        [("Production refit", "All 2,272 eligible rows\nAfter evaluation"), ("Versioned promotion", "Load + checksum tests\nAtomic latest.json")],
    ])

    fig, ax = plt.subplots(figsize=(12, 6))
    for stock in STOCKS:
        close = histories[stock.ticker]["Close"]
        ax.plot(close.index, close / close.iloc[0] * 100, label=labels[stock.ticker], linewidth=1.1)
    ax.set(title="Ten-year adjusted-close development (first observation = 100)", ylabel="Normalized adjusted close", xlabel="Session")
    ax.legend(ncol=5, fontsize=7)
    save(fig, "normalized_price_histories.png")

    fig, axes = plt.subplots(5, 3, figsize=(12, 15), sharex=False)
    for ax, stock in zip(axes.flat, STOCKS):
        close = histories[stock.ticker]["Close"]
        ax.plot(close.index, close, color=BLUE, linewidth=0.9)
        ax.set_title(labels[stock.ticker], fontsize=10)
        ax.set_ylabel("INR")
        ax.tick_params(axis="x", labelsize=7)
    fig.suptitle("Adjusted-close histories across the watchlist", fontsize=15, weight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.98))
    save(fig, "individual_price_histories.png")

    returns = pd.DataFrame({labels[stock.ticker]: histories[stock.ticker]["Close"].pct_change() for stock in STOCKS})
    fig, ax = plt.subplots(figsize=(11, 8))
    sns.heatmap(returns.corr(), cmap="RdBu_r", center=0, vmin=-1, vmax=1, annot=True, fmt=".2f", annot_kws={"fontsize": 6}, ax=ax)
    ax.set_title("Cross-stock daily-return correlation")
    save(fig, "return_correlation_heatmap.png")

    risk = pd.DataFrame({
        "Annualized volatility (%)": returns.std() * np.sqrt(252) * 100,
        "Mean daily return (%)": returns.mean() * 100,
        "Positive sessions (%)": (returns > 0).mean() * 100,
    }).sort_values("Annualized volatility (%)", ascending=False)
    fig, axes = plt.subplots(1, 2, figsize=(12, 6))
    risk["Annualized volatility (%)"].plot.bar(ax=axes[0], color=BLUE)
    axes[0].set(title="Realized daily-return volatility", ylabel="Annualized volatility (%)")
    risk["Positive sessions (%)"].plot.bar(ax=axes[1], color=GREEN)
    axes[1].axhline(50, color=RED, linestyle="--", linewidth=1)
    axes[1].set(title="Frequency of positive sessions", ylabel="Positive sessions (%)", ylim=(0, 65))
    for ax in axes: ax.tick_params(axis="x", rotation=60)
    fig.tight_layout()
    save(fig, "return_risk_summary.png")

    raw = histories["RELIANCE.NS"]
    features = make_feature_frame(raw)
    fig, axes = plt.subplots(4, 1, figsize=(12, 10), sharex=True)
    axes[0].plot(raw.index, raw["Close"], label="Adjusted close", color=BLUE)
    for window, color in [(20, AMBER), (50, GREEN), (200, RED)]:
        axes[0].plot(raw.index, raw["Close"].rolling(window).mean(), label=f"SMA {window}", linewidth=1, color=color)
    axes[0].set(title="RELIANCE.NS: visual interpretation of engineered features", ylabel="INR")
    axes[0].legend(ncol=4)
    axes[1].plot(features.index, features["rsi_14"] * 100, color="#7c3aed")
    axes[1].axhline(70, color=RED, linestyle="--"); axes[1].axhline(30, color=GREEN, linestyle="--")
    axes[1].set(ylabel="RSI-14", ylim=(0, 100))
    axes[2].plot(features.index, features["volatility_20d"] * 100, color=AMBER)
    axes[2].set(ylabel="20d volatility (%)")
    axes[3].plot(features.index, features["bollinger_width_20"] * 100, color=BLUE)
    axes[3].set(ylabel="Bollinger width (%)", xlabel="Session")
    fig.tight_layout()
    save(fig, "feature_engineering_examples.png")

    chosen_features = ["return_1d", "return_5d", "return_20d", "sma_20_gap", "sma_50_gap", "sma_200_gap", "volatility_20d", "rsi_14", "macd_gap", "bollinger_width_20", "atr_14_normalized", "volume_zscore_20"]
    fig, ax = plt.subplots(figsize=(10, 8))
    sns.heatmap(features[chosen_features].corr(), cmap="RdBu_r", center=0, annot=True, fmt=".2f", annot_kws={"fontsize": 7}, ax=ax)
    ax.set_title("Selected RELIANCE.NS feature correlations")
    save(fig, "feature_correlation_heatmap.png")

    family = models.groupby("model_label")[["cv_mape_percent", "test_mape_percent"]].mean().sort_values("test_mape_percent")
    fig, ax = plt.subplots(figsize=(11, 5.5))
    family.plot.bar(ax=ax, color=[BLUE, GREEN], width=0.72)
    ax.set(title="Mean development OOF and untouched-test MAPE across 15 stocks", ylabel="MAPE (%)", xlabel="")
    ax.tick_params(axis="x", rotation=25); ax.legend(["Development OOF", "Untouched test"])
    fig.tight_layout()
    save(fig, "family_mape_comparison.png")

    pivot = models.pivot(index="model_label", columns="ticker", values="test_mape_percent").reindex(columns=[s.ticker for s in STOCKS])
    pivot.columns = [labels[c] for c in pivot.columns]
    fig, ax = plt.subplots(figsize=(13, 5.5))
    sns.heatmap(pivot, cmap="YlGnBu", annot=True, fmt=".2f", cbar_kws={"label": "Test MAPE (%)"}, ax=ax)
    ax.set(title="Untouched-test MAPE for every stock-model combination", xlabel="", ylabel="")
    ax.tick_params(axis="x", rotation=50); ax.tick_params(axis="y", rotation=0)
    fig.tight_layout()
    save(fig, "model_stock_error_heatmap.png")

    counts = champions["model_label"].value_counts()
    fig, ax = plt.subplots(figsize=(8, 5))
    counts.plot.bar(ax=ax, color=BLUE)
    ax.set(title="Development-selected champion families", ylabel="Number of stocks", xlabel="", ylim=(0, max(counts) + 2))
    for idx, value in enumerate(counts): ax.text(idx, value + 0.15, str(value), ha="center", weight="bold")
    ax.tick_params(axis="x", rotation=25)
    fig.tight_layout()
    save(fig, "champion_distribution.png")

    comparison = pd.DataFrame({
        "ticker": [s["ticker"] for s in summaries.values()],
        "Champion": [s["champion_label"] for s in summaries.values()],
        "ML champion": [champions.loc[champions.ticker == ticker, "test_rmse"].iloc[0] for ticker in summaries],
        "Persistence": [s["persistence_test"]["rmse"] for s in summaries.values()],
    }, index=[labels[s] for s in summaries])
    fig, ax = plt.subplots(figsize=(12, 6))
    x = np.arange(len(comparison))
    ax.plot(x, comparison["ML champion"], "o-", label="ML champion", color=BLUE)
    ax.plot(x, comparison["Persistence"], "s--", label="Persistence", color=AMBER)
    ax.set_xticks(x, comparison.index, rotation=55)
    ax.set(title="Untouched-test RMSE: champion versus persistence", ylabel="RMSE (INR; stock scales differ)")
    ax.legend()
    fig.tight_layout()
    save(fig, "champion_vs_persistence_rmse.png")

    ordered = champions.set_index("ticker").loc[[s.ticker for s in STOCKS]]
    fig, axes = plt.subplots(1, 2, figsize=(12, 5.5))
    axes[0].barh([labels[t] for t in ordered.index], ordered["test_mape_percent"], color=BLUE)
    axes[0].set(title="Champion test MAPE", xlabel="MAPE (%)")
    axes[0].invert_yaxis()
    axes[1].barh([labels[t] for t in ordered.index], ordered["test_directional_accuracy_percent"], color=GREEN)
    axes[1].axvline(50, color=RED, linestyle="--")
    axes[1].set(title="Champion directional accuracy", xlabel="Correct direction (%)")
    axes[1].invert_yaxis()
    fig.tight_layout()
    save(fig, "champion_error_and_direction.png")

    coverage = ordered["interval_test_coverage"] * 100
    fig, ax = plt.subplots(figsize=(10, 5))
    colors = [GREEN if value >= 90 else AMBER for value in coverage]
    ax.bar([labels[t] for t in ordered.index], coverage, color=colors)
    ax.axhline(90, color=RED, linestyle="--", label="Nominal 90%")
    ax.set(title="Empirical interval coverage on untouched test sessions", ylabel="Coverage (%)", ylim=(75, 100))
    ax.tick_params(axis="x", rotation=50); ax.legend()
    fig.tight_layout()
    save(fig, "interval_test_coverage.png")

    actual_return = (oof["actual_close"] / oof["base_close"] - 1) * 100
    predicted_return = (oof["predicted_close"] / oof["base_close"] - 1) * 100
    residual = oof["actual_close"] - oof["predicted_close"]
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.5))
    low, high = np.quantile(actual_return, [0.01, 0.99])
    mask = actual_return.between(low, high) & predicted_return.between(low, high)
    axes[0].hexbin(actual_return[mask], predicted_return[mask], gridsize=35, cmap="Blues", mincnt=1)
    axes[0].plot([low, high], [low, high], "--", color=RED)
    axes[0].set(title="OOF return prediction", xlabel="Actual next-session return (%)", ylabel="Predicted return (%)")
    clipped = residual.clip(*np.quantile(residual, [0.01, 0.99]))
    axes[1].hist(clipped, bins=45, color=BLUE, alpha=0.8)
    axes[1].set(title="OOF residual distribution", xlabel="Actual − predicted (INR)", ylabel="Frequency")
    axes[2].scatter(oof["predicted_close"], residual, s=3, alpha=0.2, color=SLATE)
    axes[2].axhline(0, color=RED, linestyle="--")
    axes[2].set(title="Residuals versus fitted price", xlabel="Predicted adjusted close (INR)", ylabel="Residual (INR)")
    fig.tight_layout()
    save(fig, "residual_diagnostics.png")

    selected_stocks = ["HDFCBANK.NS", "RELIANCE.NS", "TCS.NS", "MARUTI.NS"]
    fig, axes = plt.subplots(2, 2, figsize=(12, 9))
    for ax, ticker in zip(axes.flat, selected_stocks):
        top = importance[importance.ticker == ticker].nlargest(10, "importance_mean").sort_values("importance_mean")
        ax.barh(top["feature"], top["importance_mean"], xerr=top["importance_std"], color=BLUE, alpha=0.85)
        ax.set_title(f"{labels[ticker]} · {summaries[ticker]['champion_label']}")
        ax.set_xlabel("Increase in log-return RMSE after permutation")
    fig.suptitle("Development-only permutation importance (top 10 features)", fontsize=14, weight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    save(fig, "feature_importance_comparison.png")

    diagram("deployment_data_flow.png", "Production request lifecycle and failure boundaries", [
        [("Validate ticker", "Exact 15-stock catalog\n404 for unsupported"), ("Fetch recent bars", "3y daily · to_thread\nDrop partial current bar")],
        [("Shared features", "Latest complete row\nSame 38 columns"), ("Lazy model LRU", "Checksum + joblib load\nMaximum four packages")],
        [("Typed response", "Price + 90% interval\nTraining/data provenance"), ("Fresh / cached / stale", "15-minute cache\n503 if no fallback")],
    ])

    runtime = json.loads((ROOT / "reports" / "verification" / "backend-runtime.json").read_text())
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.8))
    axes[0].bar(["One prediction", "Five tickers", "Free-tier target"], [runtime["docker"]["memory_mib_after_one_prediction"], runtime["docker"]["memory_mib_after_five_tickers"], 512], color=[GREEN, BLUE, SLATE])
    axes[0].set(title="Measured Docker memory", ylabel="MiB", ylim=(0, 560))
    axes[1].bar(["Startup", "After five tickers"], [0, runtime["docker"]["models_loaded_after_five_tickers"]], color=[GREEN, BLUE])
    axes[1].axhline(4, color=AMBER, linestyle="--", label="LRU cap")
    axes[1].set(title="Lazy model loading", ylabel="Loaded estimators", ylim=(0, 6)); axes[1].legend()
    fig.tight_layout()
    save(fig, "runtime_footprint.png")

    for stock in STOCKS:
        ticker, slug = stock.ticker, stock.slug
        raw = histories[ticker]
        stock_models = models[models.ticker == ticker]
        stock_test = test_predictions[(test_predictions.ticker == ticker) & test_predictions.selected_champion]
        fig, axes = plt.subplots(2, 2, figsize=(12, 8))
        axes[0, 0].plot(raw.index, raw["Close"], color=BLUE, linewidth=1)
        axes[0, 0].set_title(f"{stock.name}: ten-year adjusted close")
        axes[0, 0].set_ylabel("INR")
        recent = stock_test.tail(160)
        axes[0, 1].plot(recent["target_date"], recent["actual_close"], label="Actual", color=SLATE, linewidth=1.6)
        axes[0, 1].plot(recent["target_date"], recent["predicted_close"], label="Champion forecast", color=BLUE, linewidth=1.1)
        axes[0, 1].set_title("Untouched test (recent 160 sessions)")
        axes[0, 1].legend()
        ordered_models = stock_models.sort_values("test_mape_percent")
        axes[1, 0].barh(ordered_models["model_label"], ordered_models["test_mape_percent"], color=BLUE)
        axes[1, 0].invert_yaxis(); axes[1, 0].set_title("All-six test MAPE (lower is better)"); axes[1, 0].set_xlabel("MAPE (%)")
        stock_residual = stock_test["actual_close"] - stock_test["predicted_close"]
        axes[1, 1].hist(stock_residual, bins=35, color=GREEN, alpha=0.8)
        axes[1, 1].axvline(0, color=RED, linestyle="--"); axes[1, 1].set_title("Untouched-test residuals"); axes[1, 1].set_xlabel("Actual − predicted (INR)")
        fig.suptitle(f"{ticker} · Champion: {summaries[ticker]['champion_label']}", fontsize=15, weight="bold")
        fig.tight_layout(rect=(0, 0, 1, 0.96))
        save(fig, f"stock_{slug}_dashboard.png")

    manifest = {"snapshot_id": snapshot["snapshot_id"], "experiment_id": experiment["experiment_id"], "figures": len(list(OUT.glob('*.png')))}
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
