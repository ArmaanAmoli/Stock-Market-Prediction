import { quote, subscriptionMessage  , dynamicQuote} from "@/types/types";
import { Dispatch, SetStateAction } from "react";

class WebSocketManager{
    private ws:WebSocket;
    private shouldReconnect:boolean;
    private reconnectTimer:NodeJS.Timeout | null;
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

    constructor(){
        this.ws= new WebSocket('ws://localhost:8000/ws');
        this.shouldReconnect = true;
        this.reconnectTimer = null;
        this._open();
    }
    tickerList:string[] = []
    dataRecord:Record<string , dynamicQuote> = {}

    _open(){
        this.ws.onopen = ()=>{
            console.log("WS connection successfull");
            for(const ticker in this.subscribers){
                //subscription message
                const messageObj:subscriptionMessage = {action:"subscribe" , ticker};
                const message:string = JSON.stringify(messageObj);
                this.ws.send(message)
            }
        }

        this.ws.onmessage = (event) =>{
            const data = JSON.parse(event.data) as quote;
            this.dataRecord[data.ticker].quote = data;

            this.dataRecord[data.ticker].handlers.forEach(handler=>{handler(data)});
        }

        this.ws.onclose= ()=>{
            console.log("ws closed");
            if(this.shouldReconnect){
                this.reconnectTimer = setTimeout(()=> this._open() , 3000); // if connection closed try to reconnect after 3 seconds
            }
        }

        this.ws.onerror = (err)=>{
            console.log('error in ws: ' , err);
            if(this.shouldReconnect){
                this.reconnectTimer  = setTimeout(()=>this._open() , 3000);
            }
        }
    
    }

    addHandler(ticker:string , handler:Dispatch<SetStateAction<quote|undefined>>):boolean{
        if(!handler) return false;
        if(this.dataRecord[ticker]){
            this.dataRecord[ticker].handlers.push(handler);
            return true;
        }
        return false;
    }

    disconnect(){
        this.shouldReconnect = false;
        if(!this.reconnectTimer){
            return;
        }
        clearTimeout(this.reconnectTimer);
        this.ws.close();
        console.log("WS disconnected successfully.")
    }
}


export const wsManager:WebSocketManager = new WebSocketManager();

/*
a hash map will store all the current data ws is streaming then we will create a hook
that have access to that map which will later be provided all across the app

Add a context over the entire app which will store state of all the tickers , basically it will be like a ticker to state mapping
ticker -> [state , setState]
then for the watchlist we will just use that context to load stuff. as the state change eveyone who is using that rerenders it.
but I have a doubt that if i change one state in context the context will rerun if that happen will all the elements  using that context rerender ?
this may casuse some serious performance issues.
*/