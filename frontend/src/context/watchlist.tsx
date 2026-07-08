// import {createContext , useContext , useState} from 'react'
// import { quote } from '@/types/types';
// import React from 'react';
// import { wsManager } from '@/lib/webSockets';
// import { useTicker } from '@/hooks/tickerHook';

// const WatchlistContext = createContext<Record<string , quote>>({});

// export function WatchlistContextComponent(children:React.ReactNode){

//     //we will create a hashmap cosisting of state of all the symbols

//     const quotes:Record<string , quote|undefined> = {}

//     wsManager.subscribers.forEach(ticker=>{
//         quotes[ticker] = useTicker(ticker)
//     })

//     return (
//     <WatchlistContext.Provider value={{}}>
//         {children}
//     </WatchlistContext.Provider>
//     );
// }