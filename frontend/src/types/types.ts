import { Dispatch , SetStateAction } from "react";

export interface WatchlistQuote{
    ticker:string;
    currentPrice:number;
    change:number;
    percentChange:number;
}

export interface SubscriptionMessage{
    action : "subscribe" | "unsubscribe";
    ticker : string;
}

export interface DynamicQuote{
    quote:WatchlistQuote;
    handlers:Dispatch<SetStateAction<WatchlistQuote>>[];
}

export interface TickerContainerProps{
    ticker:string;
}

export interface WsConnection{
    name:string;
    url:string;
    wsObj:WebSocket;
    reconnectTimer: NodeJS.Timeout | null;
    shouldReconnect:boolean;
}

export interface CandleStickChartQuote{
    time?: number,
    open: number,
    high: number,
    low: number,
    close: number,
    Date?: string | number | Date
}

export interface WebSocketQuote{
    OPEN: number,
    HIGH: number,
    LOW: number,
    CLOSE: number,
    Date: string
}