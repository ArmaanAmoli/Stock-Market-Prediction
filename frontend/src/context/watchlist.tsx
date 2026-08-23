import {createContext , JSX, ReactElement, useContext , useState} from 'react'
import { quote } from '@/types/types';
import React from 'react';
import { wsManager } from '@/lib/webSockets';
import { useTicker } from '@/hooks/tickerHook';

export const WatchlistContext = createContext<Record<string , quote>>({});

interface WatchlistContextComponentArg{
    children:React.JSX.Element
}

export function WatchlistContextComponent({children}:WatchlistContextComponentArg){

    //we will create a hashmap cosisting of state of all the symbols

    const quotes:Record<string , quote> = {}

    wsManager.subscribers.forEach(ticker=>{
        quotes[ticker] = useTicker(ticker)
    })

    return (
    <WatchlistContext.Provider value={quotes}>
        {children}
    </WatchlistContext.Provider>
    );
}