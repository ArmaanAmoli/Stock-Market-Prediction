import type { z } from "zod";
import type {
  healthSchema,
  historyBarSchema,
  modelMetricSchema,
  predictionSchema,
  quoteSchema,
  stockModelsSchema,
  stockSchema,
} from "@/types/schemas";

export type Quote = z.infer<typeof quoteSchema>;
export type Stock = z.infer<typeof stockSchema>;
export type Health = z.infer<typeof healthSchema>;
export type ModelMetric = z.infer<typeof modelMetricSchema>;
export type StockModels = z.infer<typeof stockModelsSchema>;
export type Prediction = z.infer<typeof predictionSchema>;
export type HistoryBar = z.infer<typeof historyBarSchema>;
export type QuoteConnection = "connecting" | "live" | "reconnecting" | "offline";
export type ChartInterval = "1h" | "1d" | "1wk";
