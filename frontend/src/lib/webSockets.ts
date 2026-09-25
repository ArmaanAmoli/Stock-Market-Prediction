import { WatchlistQuote, SubscriptionMessage, DynamicQuote, WsConnection } from "@/types/types";
import { Dispatch, SetStateAction } from "react";

class WebSocketManager {
    private connections: Record<string, WsConnection> = {};
    public subscribers = [
        //Banking & Financial Services
        "HDFCBANK.NS",
        "ICICIBANK.NS",
        "SBIN.NS",
        "KOTAKBANK.NS",
        "AXISBANK.NS",

        //IT / Technology
        "TCS.NS",
        "INFY.NS",
        "WIPRO.NS",
        "HCLTECH.NS",

        //Consumer, Industrial & Energy
        "RELIANCE.NS",
        "ITC.NS",
        "HINDUNILVR.NS",
        "LT.NS",
        "MARUTI.NS",
        "SUNPHARMA.NS",
    ]

    tickerList: string[] = []
    dataRecord: Record<string, DynamicQuote> = {}

    constructor() {
    }


    connect(name: string, url: string, shouldReconnect?: boolean) {
        const wsCon: WsConnection = {
            name,
            url,
            wsObj: new WebSocket(url),
            shouldReconnect: shouldReconnect ? shouldReconnect : true,
            reconnectTimer: null
        }

        this.connections[name] = wsCon;
        const ws = wsCon.wsObj;
        let reconnectTimer = wsCon.reconnectTimer;
        ws.onopen = () => {

            if (reconnectTimer) {
                clearTimeout(reconnectTimer);
                reconnectTimer = null;
            }

            console.log("WS connection successfull");
            for (const ticker of this.subscribers) {
                const messageObj: SubscriptionMessage = { action: "subscribe", ticker };
                ws.send(JSON.stringify(messageObj));
            }
        }

        ws.onmessage = async (event) => {
            let data = await JSON.parse(event.data);
            /*currentPrice:number;
    change:number;
    percentChange:number;
    ticker:string; */
            if (data.ticker && data.change && data.percentChange && data.ticker) {
                data = data as WatchlistQuote
            }

            // 1. Ensure the entry for this specific ticker exists in the record
            if (!this.dataRecord[data.ticker]) {
                this.dataRecord[data.ticker] = {
                    quote: data,
                    handlers: []
                };
            } else {
                // 2. If it already exists, safely update the quote property
                this.dataRecord[data.ticker].quote = data;
            }

            // 3. Trigger your event handlers safely using optional chaining
            this.dataRecord[data.ticker].handlers?.forEach(handler => {
                handler(data);
            });

        }

        const handleReconnection = (name: string, url: string) => {
            if (!shouldReconnect || reconnectTimer) return;
            console.log("WS offline attempting to safely reconnect in 3 seconds....");
            reconnectTimer = setTimeout(() => {
                reconnectTimer = null;
                this.connect(name, url)
            }, 3000);
        };

        ws.onclose = () => {
            console.log("WS closed");
            handleReconnection(name, url);
        }

        ws.onerror = (err) => {
            console.error('Error in WS: ', err);
            handleReconnection(name, url);
        }

    }

    addHandler(ticker: string, handler: Dispatch<SetStateAction<WatchlistQuote>>): boolean {
        if (!handler) return false;
        if (this.dataRecord[ticker]) {
            this.dataRecord[ticker].handlers.push(handler);
            return true;
        }
        else{
            this.dataRecord[ticker] = {quote:{ticker:ticker , currentPrice:0 , change:0 , percentChange:0} , handlers:[handler]}
        /* if the data record dont exist we need to define this default state otherwise watchlist won't update
        because in the watchlist code we dont have polling to constantly check if the ws is connected, this default state 
        at least provide us with the handler function for that particular watchlist row so that we can update it when ws is available*/
        }
        return false;
    }

    disconnect(name: string) {
        const ws = this.connections[name]
        ws.shouldReconnect = false;
        if (!ws.reconnectTimer) {
            return;
        }
        clearTimeout(ws.reconnectTimer);
        ws.wsObj.close();
        console.log("WS disconnected successfully.")
    }
}


export const wsManager: WebSocketManager = new WebSocketManager();

/*
a hash map will store all the current data ws is streaming then we will create a hook
that have access to that map which will later be provided all across the app

Add a context over the entire app which will store state of all the tickers , basically it will be like a ticker to state mapping
ticker -> [state , setState]
then for the watchlist we will just use that context to load stuff. as the state change eveyone who is using that rerenders it.
but I have a doubt that if i change one state in context the context will rerun if that happen will all the elements  using that context rerender ?
this may casuse some serious performance issues.
*/