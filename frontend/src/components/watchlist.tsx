"use client"

import { wsManager } from '../lib/webSockets'
import { useContext } from 'react'
import { WatchlistContext } from '../context/watchlist'
import { TickerContainer } from './ticker';

export function Watchlist() {

    let i = 0;
    const watchlist = useContext(WatchlistContext)
    return (
        <div className="flex flex-col flex-1 w-full">

            <div className="w-full h-[32px] flex gap-0.5 items-center justify-center border-b border-black/10 px-1">
                <div className="flex w-4/10 items-center justify-start overflow-hidden text-shadow-2xs font-bold">Symbol</div>
                <div className="flex w-2/10 items-center justify-center text-shadow-2xs font-bold">Price</div>
                <div className={`flex w-2/10 items-center justify-center text-shadow-2xs font-bold`}>Chg</div>
                <div className={`flex w-2/10 items-center justify-center text-shadow-2xs font-bold`}>%Chg</div>
            </div>

            <div className="flex flex-col flex-1 w-full">
                {/* {wsManager.subscribers.map((ticker) => (<TickerContainer ticker={ticker} key={i++}/>))} */}
                {wsManager.subscribers.map((ticker) => (<TickerContainer
                    ticker={ticker}
                    currentPrice={watchlist[ticker].currentPrice}
                    change={watchlist[ticker].change}
                    percentChange={watchlist[ticker].percentChange}
                    key={i++}
                ></TickerContainer>))
                }
            </div>

        </div>
    );
}