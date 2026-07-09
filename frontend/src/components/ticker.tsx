import { useTicker } from "@/hooks/tickerHook";
import { quote } from "@/types/types";
import { tickerContainerProps } from "@/types/types";
import { useState } from "react";

export function TickerContainer(prop: tickerContainerProps) {

    const quote: quote | undefined = useTicker(prop.ticker)
    return (

        <div className="w-full h-[32px] flex gap-0.5 items-center justify-center border-b border-black/10 px-1">
            <div className="flex w-4/10 items-center justify-start overflow-hidden text-shadow-2xs font-bold">{quote?.ticker}</div>
            <div className="flex w-2/10 items-center justify-center text-shadow-2xs font-bold">{quote?.currentPrice}</div>
            <div className={`flex w-2/10 items-center justify-center text-shadow-2xs font-bold ${quote ? quote!.change >= 0 ? 'text-green-600' : 'text-red-500' : ''}`}>{(quote?.change)?.toFixed(2)}</div>
            <div className={`flex w-2/10 items-center justify-center text-shadow-2xs font-bold ${quote ? quote!.percentChange >= 0 ? 'text-green-600' : 'text-red-500' : ''}`}>{(quote?.percentChange)?.toFixed(2)}%</div>
        </div>
    );
}