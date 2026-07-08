import { useTicker } from "@/hooks/tickerHook";
import { quote } from "@/types/types";
import { tickerContainerProps } from "@/types/types";

export function TickerContainer(prop:tickerContainerProps){

    const quote:quote|undefined = useTicker(prop.ticker)

    if(!quote){
        return (<></>)
    }
    return (

        <div className="w-full h-50px flex gap-0.5 items-center justify-center border">
        <div className="flex w-2/6 items-center justify-start overflow-hidden">{quote.ticker}</div>
        <div className="flex w-2/6 items-center justify-center">{quote.currentPrice}</div>
        <div className="flex w-1/6 items-center justify-center">{quote.change}</div>
        <div className="flex w-1/6 items-center justify-center">{quote.percentChange}</div>
    </div>);
}