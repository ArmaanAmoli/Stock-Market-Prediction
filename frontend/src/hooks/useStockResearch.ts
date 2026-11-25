"use client";

import { useEffect, useState } from "react";
import { ApiError, getPrediction, getStockModels } from "@/lib/api";
import type { Prediction, StockModels } from "@/types/types";

const message = (error: unknown, fallback: string) =>
  error instanceof ApiError ? error.message : fallback;

export function useStockResearch(ticker: string | null, refreshKey: number) {
  const [prediction, setPrediction] = useState<Prediction | null>(null);
  const [models, setModels] = useState<StockModels | null>(null);
  const [loading, setLoading] = useState(false);
  const [predictionError, setPredictionError] = useState<string | null>(null);
  const [modelsError, setModelsError] = useState<string | null>(null);

  useEffect(() => {
    if (!ticker) return;
    const controller = new AbortController();
    const load = async () => {
      setLoading(true);
      setPrediction(null);
      setModels(null);
      setPredictionError(null);
      setModelsError(null);
      const [predictionResult, modelsResult] = await Promise.allSettled([
        getPrediction(ticker, controller.signal),
        getStockModels(ticker, controller.signal),
      ]);
      if (controller.signal.aborted) return;
      if (predictionResult.status === "fulfilled") {
        setPrediction(predictionResult.value);
      } else {
        setPredictionError(message(predictionResult.reason, "Prediction generation failed."));
      }
      if (modelsResult.status === "fulfilled") {
        setModels(modelsResult.value);
      } else {
        setModelsError(message(modelsResult.reason, "Model metrics could not be loaded."));
      }
      setLoading(false);
    };
    void load();
    return () => controller.abort();
  }, [ticker, refreshKey]);

  return { prediction, models, loading, predictionError, modelsError };
}
