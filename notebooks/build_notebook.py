"""Build and execute the academic demonstration notebook from actual experiment outputs."""

from pathlib import Path

import nbformat
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "notebooks" / "Classical_ML_Next_Day_Price.ipynb"

cells = [
    nbformat.v4.new_markdown_cell(
        "# Classical Machine Learning for Next-Day NSE Stock Prices\n\n"
        "This executed notebook reproduces the research view of the shared pipeline: immutable yfinance snapshots, causal OHLCV features, chronological model comparison, and untouched-test diagnostics. It predicts adjusted closing price through an internal next-session log-return target. It is educational research, not financial advice."
    ),
    nbformat.v4.new_code_cell(
        "from pathlib import Path\n"
        "import json, sys\n"
        "ROOT = Path.cwd()\n"
        "sys.path.insert(0, str(ROOT / 'backend' / 'src'))\n"
        "import matplotlib.pyplot as plt\n"
        "import pandas as pd\n"
        "import seaborn as sns\n"
        "from ml.config import STOCKS\n"
        "from ml.data import load_snapshot\n"
        "from ml.features import make_training_dataset\n"
        "sns.set_theme(style='whitegrid')\n"
        "pd.set_option('display.max_columns', 30)"
    ),
    nbformat.v4.new_markdown_cell("## 1. Immutable ten-year data snapshot"),
    nbformat.v4.new_code_cell(
        "histories, snapshot = load_snapshot()\n"
        "snapshot_table = pd.DataFrame(snapshot['stocks'])[['company','ticker','rows','first_session','last_session','sha256']]\n"
        "display(snapshot_table)\n"
        "print('Snapshot:', snapshot['snapshot_id'], '| yfinance:', snapshot['source_version'])"
    ),
    nbformat.v4.new_code_cell(
        "fig, ax = plt.subplots(figsize=(14, 7))\n"
        "for ticker, frame in histories.items():\n"
        "    normalized = frame['Close'] / frame['Close'].iloc[0] * 100\n"
        "    ax.plot(normalized.index, normalized, label=ticker.replace('.NS',''), linewidth=1)\n"
        "ax.set(title='Adjusted-close growth (first observation = 100)', ylabel='Normalized price')\n"
        "ax.legend(ncol=5, fontsize=8)\n"
        "plt.tight_layout()\n"
        "plt.show()"
    ),
    nbformat.v4.new_markdown_cell(
        "## 2. Causal features and one-session-ahead target\n\n"
        "Every feature at date *t* uses information through the completed session at *t*. `target_close` and `target_log_return` belong to the next observed session. The first 200 sessions are warm-up observations, not missing values to be filled with future information."
    ),
    nbformat.v4.new_code_cell(
        "demo_raw = histories['RELIANCE.NS']\n"
        "demo = make_training_dataset(demo_raw)\n"
        "display(demo[['return_1d','sma_20_gap','volatility_20d','rsi_14','base_close','target_close','target_log_return','target_date']].tail())\n"
        "print('Usable chronological rows:', len(demo))"
    ),
    nbformat.v4.new_code_cell(
        "selected_features = ['return_1d','return_5d','return_20d','sma_20_gap','sma_50_gap','sma_200_gap','volatility_20d','rsi_14','macd_gap','bollinger_width_20','atr_14_normalized','volume_zscore_20']\n"
        "fig, ax = plt.subplots(figsize=(11, 8))\n"
        "sns.heatmap(demo[selected_features].corr(), cmap='coolwarm', center=0, annot=True, fmt='.2f', ax=ax)\n"
        "ax.set_title('RELIANCE.NS feature correlation (training snapshot)')\n"
        "plt.tight_layout()\n"
        "plt.show()"
    ),
    nbformat.v4.new_markdown_cell(
        "## 3. Reproduce the full experiment\n\n"
        "The committed experiment contains six model families for each of 15 stocks. Tuning is capped at 12 candidates per family and uses five `TimeSeriesSplit` folds inside the initial 80% development segment only. Set the flag below to create a new experiment; it is disabled here so notebook execution does not repeat hours of CPU work or replace the registry."
    ),
    nbformat.v4.new_code_cell(
        "RUN_FULL_TRAINING = False\n"
        "if RUN_FULL_TRAINING:\n"
        "    from ml.training import run_training\n"
        "    run_training(jobs=4)\n"
        "else:\n"
        "    print('Using the committed experiment. Set RUN_FULL_TRAINING=True to retrain and atomically publish a new version.')"
    ),
    nbformat.v4.new_markdown_cell("## 4. Actual model-comparison results"),
    nbformat.v4.new_code_cell(
        "pointer = json.loads((ROOT / 'reports' / 'metrics' / 'latest.json').read_text())\n"
        "experiment_path = ROOT / pointer['manifest']\n"
        "experiment = json.loads(experiment_path.read_text())\n"
        "metrics_dir = experiment_path.parent\n"
        "models = pd.read_csv(metrics_dir / 'model_metrics.csv')\n"
        "predictions = pd.read_csv(metrics_dir / 'test_predictions.csv', parse_dates=['session','target_date'])\n"
        "champions = models[models['selected_champion']].copy()\n"
        "display(champions[['ticker','model_label','cv_rmse','test_rmse','test_mae','test_mape_percent','test_r2','test_directional_accuracy_percent','interval_test_coverage']])"
    ),
    nbformat.v4.new_code_cell(
        "summary = models.groupby('model_label')[['cv_mape_percent','test_mape_percent','test_directional_accuracy_percent']].mean().sort_values('test_mape_percent')\n"
        "display(summary)\n"
        "summary[['cv_mape_percent','test_mape_percent']].plot(kind='bar', figsize=(13, 6), ylabel='Mean MAPE across 15 stocks (%)', title='Development OOF versus untouched-test error')\n"
        "plt.xticks(rotation=25, ha='right')\n"
        "plt.tight_layout()\n"
        "plt.show()"
    ),
    nbformat.v4.new_code_cell(
        "ticker = 'RELIANCE.NS'\n"
        "comparison = models[models['ticker'] == ticker].set_index('model_label')\n"
        "comparison[['cv_rmse','test_rmse']].plot(kind='bar', figsize=(12, 5), ylabel='RMSE (INR)', title=f'{ticker}: model comparison; selection uses CV only')\n"
        "plt.xticks(rotation=25, ha='right')\n"
        "plt.tight_layout()\n"
        "plt.show()"
    ),
    nbformat.v4.new_code_cell(
        "champion_predictions = predictions[(predictions['ticker'] == ticker) & predictions['selected_champion']].copy()\n"
        "fig, ax = plt.subplots(figsize=(14, 6))\n"
        "ax.plot(champion_predictions['target_date'], champion_predictions['actual_close'], label='Actual adjusted close', linewidth=2)\n"
        "ax.plot(champion_predictions['target_date'], champion_predictions['predicted_close'], label='Champion forecast', alpha=.85)\n"
        "ax.set(title=f'{ticker}: untouched chronological test predictions', ylabel='INR')\n"
        "ax.legend()\n"
        "plt.tight_layout()\n"
        "plt.show()"
    ),
    nbformat.v4.new_markdown_cell(
        "## 5. Interpretation and limitations\n\n"
        "Model badges are selected by development cross-validation RMSE, never by the test results displayed above. Compare every champion with the persistence baseline in `experiment.json`; weak or negative findings must not be hidden. The heuristic interval is based on development out-of-fold residual quantiles and is not a guarantee. yfinance is an unofficial, revisable source; current large-cap membership also introduces survivorship bias. Production inference excludes in-progress daily candles and exposes market-data and training timestamps separately."
    ),
]

notebook = nbformat.v4.new_notebook(
    cells=cells,
    metadata={
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python", "version": "3.12"},
    },
)
client = NotebookClient(
    notebook,
    timeout=300,
    kernel_name="python3",
    resources={"metadata": {"path": str(ROOT)}},
)
client.execute()
nbformat.write(notebook, OUTPUT)
print(f"Executed notebook written to {OUTPUT}")
