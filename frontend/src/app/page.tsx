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

  return (
    <div className="flex flex-col flex-1 items-center justify-center bg-white font-sans min-h-[600px] min-w-[900px] text-black p-0.5 gap-0.5 ">
      <div className="flex w-full h-[48px] border border-black/10">
        Navbar
      </div>
      <div className="flex flex-1  w-full gap-1">
        <div className="flex flex-col flex-1 gap-0.5">

          <div className="flex flex-1 border border-black/10">
            <CandleStickChartComponent ticker={"RELIANCE.NS"} interval={"1h"} />
          </div>

          <div className="w-full h-[200px] border border-black/10">
            info
          </div>

        </div>
        <WatchlistContextComponent>

          <div className="flex flex-col border border-black/10 w-[360px]">
            {/* watchlist should only render when we are sure websockets are connected*/}
            <Watchlist />
          </div>

        </WatchlistContextComponent>

      </div>

    </div>
  );
}
