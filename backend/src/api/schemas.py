from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class StockSummary(BaseModel):
    slug: str
    ticker: str
    company: str
    sector: str
    currency: Literal["INR"] = "INR"
    champion_family: str
    champion_label: str
    baseline_outperformed_models: bool


class ModelMetric(BaseModel):
    family: str
    model_label: str
    selected_champion: bool
    best_parameters: dict[str, Any]
    candidates_evaluated: int
    cv_observations: int
    cv_rmse: float
    cv_mae: float
    cv_mape_percent: float
    cv_r2: float
    cv_directional_accuracy_percent: float
    test_rmse: float
    test_mae: float
    test_mape_percent: float
    test_r2: float
    test_directional_accuracy_percent: float
    interval_test_coverage: float | None = None


class StockModels(BaseModel):
    ticker: str
    selection_policy: str
    models: list[ModelMetric]


class PredictionInterval(BaseModel):
    lower: float
    upper: float
    nominal_coverage: float = Field(ge=0, le=1)
    test_coverage: float = Field(ge=0, le=1)
    method: str


class PredictionModel(BaseModel):
    family: str
    label: str
    parameters: dict[str, Any]
    trained_at: datetime
    training_data_through: date
    training_rows: int


class PredictionEvaluation(BaseModel):
    cv_rmse: float
    test_rmse: float
    test_mae: float
    test_mape_percent: float
    test_r2: float
    test_directional_accuracy_percent: float
    persistence_cv_rmse: float
    persistence_test_rmse: float
    baseline_outperformed_models: bool
    persistence_outperformed_on_test: bool


class PredictionResponse(BaseModel):
    ticker: str
    slug: str
    company: str
    sector: str
    currency: Literal["INR"] = "INR"
    horizon: Literal["next_trading_session"] = "next_trading_session"
    market_data_through: date
    expected_target_session: date
    latest_completed_close: float
    predicted_close: float
    predicted_change: float
    predicted_percent_change: float
    prediction_interval: PredictionInterval
    model: PredictionModel
    evaluation: PredictionEvaluation
    data_status: Literal["fresh", "cached", "stale"]
    stale: bool
    generated_at: datetime
    served_at: datetime
    cache_age_seconds: float
    warnings: list[str]
    disclaimer: str


class HealthResponse(BaseModel):
    status: Literal["ok"]
    experiment_id: str
    snapshot_id: str
    models_available: int
    models_loaded: int
    total_artifact_bytes: int
