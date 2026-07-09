import { Dispatch , SetStateAction , useState } from "react";

export interface quote{
    ticker:string;
    currentPrice:number;
    change:number;
    percentChange:number;
}

export interface subscriptionMessage{
    action : "subscribe" | "unsubscribe";
    ticker : string;
}

export interface dynamicQuote{
    quote:quote;
    handlers:Dispatch<SetStateAction<quote | undefined>>[];
}

export interface tickerContainerProps{
    ticker:string;
}

export interface wsConnection{
    name:string;
    url:string;
    wsObj:WebSocket;
    reconnectTimer: NodeJS.Timeout | null;
    shouldReconnect:boolean;
}
