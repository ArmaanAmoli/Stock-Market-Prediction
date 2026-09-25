import { createChart, ColorType, CandlestickSeries} from "lightweight-charts";
import type { IChartApi, ISeriesApi, CandlestickData, Time } from "lightweight-charts";
import { useEffect, useRef, useState} from "react";
import { fetchData } from '@/lib/fetchData'
import { useCallback } from "react";
import { CrosshairMode } from "lightweight-charts";
import { useTicker } from "@/hooks/tickerHook";

const INTERVAL_SECONDS = {
    "15m": 900,
    "30m": 1800,
    "1h": 3600,
    "1d": 86400,
    "1wk": 86400 * 7
};

const API_INTERVALS = {
    "15m": { interval: "15m", period: "60d" },
    "30m": { interval: "30m", period: "60d" },
    "1h": { interval: "60m", period: "730d" },
    "1d": { interval: "1d", period: "max" },
    "1wk": { interval: "1wk", period: "max" }
} as const;

type ChartCandle = CandlestickData<Time>;

interface HistoricalQuote {
    Date: string;
    Open: number;
    High: number;
    Low: number;
    Close: number;
}

export interface CandleStickChartParam {
    ticker: string;
    interval: "15m" | "30m" | "1h" | "1d" | "1wk";
}

export function CandleStickChartComponent(param: CandleStickChartParam) {
    const { ticker, interval } = param;

    const currentData = useTicker(ticker); // WS connection for realtime candle

    const chartContainerRef = useRef<HTMLDivElement>(null);
    const chartRef = useRef< IChartApi>(null);
    const seriesRef = useRef<ISeriesApi<"Candlestick"> | null>(null);
    const bufferedCandleUpdaterRef = useRef<((candle: ChartCandle) => void) | null>(null);
    const [data, SetData] = useState<ChartCandle[]>([]);

    const paneManagerRef = useRef(null);
    const ohlcvDataRef = useRef<ChartCandle[]>([]);
    const latestQuotePriceRef = useRef<number|null>(null);
    const lastAppliedQuotePriceRef = useRef<number>(null);
    const [historyLoaded, setHistoryLoaded] = useState(false);



    // function to update chart
    const mergePriceIntoLastCandle = useCallback((price: number) => {

        if (!seriesRef.current || !ohlcvDataRef.current.length) return;

        const intervalSec = INTERVAL_SECONDS[interval];
        const lastCandle = ohlcvDataRef.current[ohlcvDataRef.current.length - 1];
        
        const lastCandleTime = Number(lastCandle.time);
        const nextCandleTime = lastCandleTime + intervalSec;
        if (nextCandleTime <= lastCandleTime) {
            return;
        }

        if (Math.floor(Date.now() / 1000) < nextCandleTime) {
            const updated = {
                ...lastCandle,
                high: Math.max(lastCandle.high, price),
                low: Math.min(lastCandle.low, price),
                close: price,
            };
            ohlcvDataRef.current[ohlcvDataRef.current.length - 1] = updated;
            const updater = bufferedCandleUpdaterRef.current ?? ((p: ChartCandle) => seriesRef.current!.update(p));
            updater(updated);
        } else {
            const newCandle = {
                time: nextCandleTime as Time,
                open: lastCandle.close,
                high: price,
                low: price,
                close: price,
            };
            ohlcvDataRef.current.push(newCandle);
            const updater = bufferedCandleUpdaterRef.current ?? ((p: ChartCandle) => seriesRef.current!.update(p));
            updater(newCandle);
        }
    }, [interval]);

    const applyQuoteToChart = useCallback((price: number) => {
        if (!Number.isFinite(price)) return;
        if (lastAppliedQuotePriceRef.current === price) return;

        lastAppliedQuotePriceRef.current = price;
        mergePriceIntoLastCandle(price);
    }, [mergePriceIntoLastCandle]);


    //fetching Historical data
    useEffect(() => {
        let cancelled = false;

        const getData = async () => {
            setHistoryLoaded(false);
            const request = API_INTERVALS[interval];
            const rawData = await fetchData(ticker, request.interval, request.period);
            if (cancelled) return;

            const finalData = rawData.flatMap((quote: HistoricalQuote) => {
                const time = new Date(quote.Date).getTime() / 1000;
                const values = [quote.Open, quote.High, quote.Low, quote.Close];
                if (!Number.isFinite(time) || values.some((value) => !Number.isFinite(value))) {
                    return [];
                }

                const quoteFinal: ChartCandle = {
                    time: time as Time,
                    high: quote.High,
                    close: quote.Close,
                    open: quote.Open,
                    low: quote.Low
                };
                return [quoteFinal];
            });
            ohlcvDataRef.current = finalData
            SetData(finalData);
            setHistoryLoaded(true);
        }
        getData();

        return () => {
            cancelled = true;
        };
    }, [ticker, interval]);

    //Creating the chart
    useEffect(() => {
        //return if either no container exist for keeping chart or if a chart already exist.
        if (!chartContainerRef.current || chartRef.current) return;
        const chart = createChart(chartContainerRef.current, {
            autoSize: true,
            layout: {
                background: { type: ColorType.Solid, color: '#FFFFFF' },
                textColor: 'black',
            },
            grid: {
                vertLines: { color: '#ffffff0c' },
                horzLines: { color: '#ffffff0c' },
            },
            timeScale: {
                borderColor: 'rgba(197, 203, 206, 0.8)',
                timeVisible: true,
                secondsVisible: false,
            },
            width: chartContainerRef.current.clientWidth,
            height: chartContainerRef.current.clientHeight,

            crosshair: { mode: CrosshairMode.Normal },


        });

        const series = chart.addSeries(CandlestickSeries, {
            upColor: '#26a69a',   // Green for increasing price
            downColor: '#ef5350', // Red for decreasing price
            borderVisible: false,
            wickUpColor: '#26a69a',
            wickDownColor: '#ef5350',
        }, 0);
        chartRef.current = chart; // Saving the chart object accross rerender
        seriesRef.current = series;
        // Create a buffered updater for the main candlestick series to avoid
        // blocking the main thread when many quote updates arrive.

        const handleResize = () => {
            chart.applyOptions({ width: chartContainerRef.current?.clientWidth });
        }
        window.addEventListener('resize', handleResize);

        return () => {
            window.removeEventListener('resize', handleResize);
            chart.remove();
            chartRef.current = null;
            seriesRef.current = null;
            paneManagerRef.current = null;
        };
    }, []);

    // Set candle data when fetched or ticker/interval changes
    useEffect(() => {
        if (!seriesRef.current || !data.length) return;
        seriesRef.current.setData(data);
    }, [data]);

    // Websockts updating candlestick
    useEffect(() => {
        if (!currentData) return
        const price = Number(currentData.currentPrice);
        if (!Number.isFinite(price) || price === 0) return;
        latestQuotePriceRef.current = price;
        if (seriesRef.current && historyLoaded) {
            applyQuoteToChart(price);
        }
    }, [applyQuoteToChart, currentData, historyLoaded]);

    useEffect(() => {
        if (!seriesRef.current || !historyLoaded) return;

        const pendingPrice = latestQuotePriceRef.current;
        if (pendingPrice === null) return;

        applyQuoteToChart(pendingPrice);
    }, [applyQuoteToChart, historyLoaded]);


    return (
        <div ref={chartContainerRef} style={{ width: "100%", height: "100%" }}></div>
    );

}