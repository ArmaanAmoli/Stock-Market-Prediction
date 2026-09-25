"use client"
import { useTicker } from "@/hooks/tickerHook";
import { WatchlistQuote } from "@/types/types";
import { TickerContainerProps } from "@/types/types";
import { useState } from "react";
import Link from 'next/link'

export function TickerContainer({ ticker, currentPrice, change, percentChange }: WatchlistQuote) {

    // add a onclick to the div such that it navigates to the chart page of that ticker
    return (

        <div className="w-full h-[32px] flex gap-0.5 items-center justify-center border-b border-black/10 px-1">
            <Link href={`/${ticker.slice(0, ticker.length - 3)}`} className="w-full h-[32px] flex">
                <div className="flex w-4/10 items-center justify-start overflow-hidden text-shadow-2xs font-bold">{ticker}</div>
                <div className="flex w-2/10 items-center justify-center text-shadow-2xs font-bold">{currentPrice}</div>
                <div className={`flex w-2/10 items-center justify-center text-shadow-2xs font-bold ${change >= 0 ? 'text-green-600' : 'text-red-500'}`}>{(change).toFixed(2)}</div>
                <div className={`flex w-2/10 items-center justify-center text-shadow-2xs font-bold ${percentChange >= 0 ? 'text-green-600' : 'text-red-500'}`}>{(percentChange).toFixed(2)}%</div>
            </Link>

        </div>
    );
}