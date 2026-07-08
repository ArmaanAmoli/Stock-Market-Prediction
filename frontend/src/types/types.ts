
export interface quote{
    ticker:string
    currentPrice:number;
    change:number;
    percentChange:number;
}

export interface subscriptionMessage{
    action : "subscribe" | "unsubscribe";
    ticker : string;
}