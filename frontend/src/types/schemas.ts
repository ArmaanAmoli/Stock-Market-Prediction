import { z } from "zod";

export const quoteSchema = z.object({
  ticker: z.string(),
  currentPrice: z.number(),
  change: z.number(),
  percentChange: z.number(),
});

export const stockSchema = z.object({
  slug: z.string(),
  ticker: z.string(),
  company: z.string(),
  sector: z.string(),
  currency: z.literal("INR"),
  champion_family: z.string(),
  champion_label: z.string(),
  baseline_outperformed_models: z.boolean(),
});
export const stocksSchema = z.array(stockSchema);

export const healthSchema = z.object({
  status: z.literal("ok"),
  experiment_id: z.string(),
  snapshot_id: z.string(),
  models_available: z.number(),
  models_loaded: z.number(),
  total_artifact_bytes: z.number(),
});

export const modelMetricSchema = z.object({
  family: z.string(),
  model_label: z.string(),
  selected_champion: z.boolean(),
  best_parameters: z.record(z.string(), z.unknown()),
  candidates_evaluated: z.number(),
  cv_observations: z.number(),
  cv_rmse: z.number(),
  cv_mae: z.number(),
  cv_mape_percent: z.number(),
  cv_r2: z.number(),
  cv_directional_accuracy_percent: z.number(),
  test_rmse: z.number(),
  test_mae: z.number(),
  test_mape_percent: z.number(),
  test_r2: z.number(),
  test_directional_accuracy_percent: z.number(),
  interval_test_coverage: z.number().nullable(),
});

export const stockModelsSchema = z.object({
  ticker: z.string(),
  selection_policy: z.string(),
  models: z.array(modelMetricSchema).length(6),
});

export const predictionSchema = z.object({
  ticker: z.string(),
  slug: z.string(),
  company: z.string(),
  sector: z.string(),
  currency: z.literal("INR"),
  horizon: z.literal("next_trading_session"),
  market_data_through: z.string(),
  expected_target_session: z.string(),
  latest_completed_close: z.number(),
  predicted_close: z.number(),
  predicted_change: z.number(),
  predicted_percent_change: z.number(),
  prediction_interval: z.object({
    lower: z.number(),
    upper: z.number(),
    nominal_coverage: z.number(),
    test_coverage: z.number(),
    method: z.string(),
  }),
  model: z.object({
    family: z.string(),
    label: z.string(),
    parameters: z.record(z.string(), z.unknown()),
    trained_at: z.string(),
    training_data_through: z.string(),
    training_rows: z.number(),
  }),
  evaluation: z.object({
    cv_rmse: z.number(),
    test_rmse: z.number(),
    test_mae: z.number(),
    test_mape_percent: z.number(),
    test_r2: z.number(),
    test_directional_accuracy_percent: z.number(),
    persistence_cv_rmse: z.number(),
    persistence_test_rmse: z.number(),
    baseline_outperformed_models: z.boolean(),
    persistence_outperformed_on_test: z.boolean(),
  }),
  data_status: z.enum(["fresh", "cached", "stale"]),
  stale: z.boolean(),
  generated_at: z.string(),
  served_at: z.string(),
  cache_age_seconds: z.number(),
  warnings: z.array(z.string()),
  disclaimer: z.string(),
});

export const historyBarSchema = z.object({
  Date: z.string(),
  Open: z.number(),
  High: z.number(),
  Low: z.number(),
  Close: z.number(),
  Volume: z.number().nullable().optional(),
}).passthrough();
export const historySchema = z.array(historyBarSchema);
