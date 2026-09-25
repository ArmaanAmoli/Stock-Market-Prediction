'use client';
import Image from "next/image";
import { wsManager } from "@/lib/webSockets";
import { TickerContainer } from "@/components/ticker";
import { Watchlist } from "@/components/watchlist";
import { useLayoutEffect } from "react";
import { CandleStickChartComponent } from "../components/stockChart"
import { WatchlistContextComponent } from "../context/watchlist"
export default function Home() {



  useLayoutEffect(() => {
    //clean up for websocket when unmount
    wsManager.connect('quote', 'ws://127.0.0.1:8000/ws/quote')

    return () => wsManager.disconnect('quote');
  }, [])

  return (<CandleStickChartComponent ticker={"RELIANCE.NS"} interval={"1h"} />);
}
