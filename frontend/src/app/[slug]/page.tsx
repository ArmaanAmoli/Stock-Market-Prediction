"use client"
import Image from "next/image";
import { wsManager } from "@/lib/webSockets";
import { TickerContainer } from "@/components/ticker";
import { Watchlist } from "@/components/watchlist";
import { useLayoutEffect } from "react";
import { CandleStickChartComponent } from "../../components/stockChart"
import { WatchlistContextComponent } from "../../context/watchlist"
import { useParams} from 'next/navigation'

export default function Home() {
  const params = useParams();
  
  // 1. Fallback default value if slug is missing
  let tick = 'RELIANCE'; 
  
  if (typeof params.slug === 'string') {
    // 2. Automatically decodes %2E back to "." if you used encoding,
    // or you can handle string normalization here if needed.
    tick = decodeURIComponent(params.slug)+'.NS'; 
  }

  useLayoutEffect(() => {
    //clean up for websocket when unmount
    wsManager.connect('quote', 'ws://127.0.0.1:8000/ws/quote')

    return () => wsManager.disconnect('quote');
  }, [])

  return (<CandleStickChartComponent ticker={tick} interval={"1h"} />);
}
