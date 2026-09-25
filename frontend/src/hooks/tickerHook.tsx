import { wsManager } from "@/lib/webSockets";
import { WatchlistQuote } from "@/types/types";
import { useEffect, useState } from "react";


/*
This hook returns quote state object which keep on updating by out websocket server
because our websocket have access to it setState function.
*/

export function useTicker(ticker:string){
    const [quote , setQuote] = useState<WatchlistQuote>({ticker:ticker , currentPrice:0 , change:0 , percentChange:0});
    useEffect(()=>{
        if(!setQuote){
            return
        }
        wsManager.addHandler(ticker , setQuote);
        
    },)
    return quote
}