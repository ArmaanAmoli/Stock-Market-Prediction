import { createChart, ColorType, CandlestickSeries, LineSeries, HistogramSeries, LineStyle } from "lightweight-charts";
import { useEffect, useRef, useState, useContext } from "react";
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

export interface CandleStickChartParam {
    ticker: string;
    interval: "15m" | "30m" | "1h" | "1d" | "1wk";
}

export function CandleStickChartComponent(param: CandleStickChartParam) {
    const { ticker, interval } = param;

    const currentData = useTicker(ticker); // WS connection for realtime candle

    const chartContainerRef = useRef(null);
    const chartRef = useRef(null);
    const seriesRef = useRef(null);
    const bufferedCandleUpdaterRef = useRef(null);
    const [data, SetData] = useState([]);

    const paneManagerRef = useRef(null);
    const ohlcvDataRef = useRef([]);
    const indicatorHandlersRef = useRef(new Map()); // id -> { handler, properties }
    const latestQuotePriceRef = useRef(null);
    const lastAppliedQuotePriceRef = useRef(null);
    const [historyLoaded, setHistoryLoaded] = useState(false);



    // function to update chart
    const mergePriceIntoLastCandle = useCallback((price: any) => {
        if (!Number.isFinite(price)) return;

        if (!seriesRef.current || !ohlcvDataRef.current.length) return;

        const intervalSec = INTERVAL_SECONDS[interval];
        const lastCandle = ohlcvDataRef.current[ohlcvDataRef.current.length - 1];
        // @ts-ignore
        const nextCandleTime = lastCandle.time + intervalSec;
        // @ts-ignore
        if (nextCandleTime <= lastCandle.time) {
            return;
        }

        if (Math.floor(Date.now() / 1000) < nextCandleTime) {
            const updated = {
                //@ts-ignore
                ...lastCandle,
                //@ts-ignore
                high: Math.max(lastCandle.high, price),
                //@ts-ignore
                low: Math.min(lastCandle.low, price),
                close: price,
            };
            //@ts-ignore
            ohlcvDataRef.current[ohlcvDataRef.current.length - 1] = updated;
            //@ts-ignore
            const updater = bufferedCandleUpdaterRef.current ?? ((p) => seriesRef.current.update(p));
            updater(updated);
        } else {
            const newCandle = {
                time: nextCandleTime,
                //@ts-ignore
                open: lastCandle.close,
                high: price,
                low: price,
                close: price,
            };
            //@ts-ignore
            ohlcvDataRef.current.push(newCandle);
            //@ts-ignore
            const updater = bufferedCandleUpdaterRef.current ?? ((p) => seriesRef.current.update(p));
            updater(newCandle);
        }
    }, [interval]);

    const applyQuoteToChart = useCallback((price: any) => {
        if (!Number.isFinite(price)) return;
        if (lastAppliedQuotePriceRef.current === price) return;

        lastAppliedQuotePriceRef.current = price;
        mergePriceIntoLastCandle(price);
    }, [mergePriceIntoLastCandle]);


    //fetching Historical data
    useEffect(() => {
        const getData = async () => {
            setHistoryLoaded(false);
            const rawData = await fetchData(ticker, interval, "max");
            console.log("RAW DATA ", rawData)
            const finalData = rawData.map((quote: any) => {
                return ({
                    time: (new Date(quote.Date)).getTime() / 1000,
                    open: quote.Open,
                    high: quote.High,
                    low: quote.Low,
                    close: quote.Close
                });
            });
            ohlcvDataRef.current = finalData
            SetData(finalData);
            setHistoryLoaded(true);
        }
        getData();
    }, [ticker, interval]);

    //Creating the chart
    useEffect(() => {
        //return if either no container exist for keeping chart or if a chart already exist.
        if (!chartContainerRef.current || chartRef.current) return;
        const chart = createChart(chartContainerRef.current, {
            autoSize: true,
            layout: {
                // @ts-ignore
                type: ColorType.Solid,
                color: '#FFFFFF', // Your clean white background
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
            // @ts-ignore
            width: chartContainerRef.current.clientWidth,
            // @ts-ignore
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
        // @ts-ignore
        chartRef.current = chart; // Saving the chart object accross rerender
        // @ts-ignore
        seriesRef.current = series;
        // Create a buffered updater for the main candlestick series to avoid
        // blocking the main thread when many quote updates arrive.

        const handleResize = () => {
            //@ts-ignore
            chart.applyOptions({ width: chartContainerRef.current.clientWidth });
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
        //@ts-ignore
        seriesRef.current.setData(data);
    }, [data]);

    // Websockts updating candlestick
    useEffect(() => {
        //@ts-ignore
        if (!currentData) return
        const price = Number(currentData.currentPrice);
        if (!Number.isFinite(price) || price === 0) return;
        //@ts-ignore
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