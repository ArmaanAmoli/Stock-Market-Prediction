// export async function fetchData(ticker:string, interval:string, period:string) {
//     const url = 'http://localhost:8000/data';
//     try {
        
//         const response = await fetch(url, {
//             method:"GET",
//             param: new URLSearchParams({ ticker, period, interval }).toString(),
//         });

//         const data = response.json();
//         console.log("Data: ", data);
//         return data;
//     } catch (err) {
//         console.warn("fetchData failed", err);
//         return [];
//     }
// }

export async function fetchData(ticker: string, interval: string, period: string) {
    // 1. Properly append query parameters to the URL string
    const queryParams = new URLSearchParams({ ticker, period, interval }).toString();
    const url = `http://localhost:8000/data?${queryParams}`;

    try {
        const response = await fetch(url, {
            method: "GET" // Optional, since GET is the default
        });

        // 2. Always check if the server returned a successful status code
        if (!response.ok) {
            throw new Error(`HTTP error! Status: ${response.status}`);
        }

        // 3. Added 'await' to resolve the JSON promise properly
        const data = await response.json();
        console.log("Data: ", data);
        return data;
        
    } catch (err) {
        console.warn("fetchData failed:", err);
        return [];
    }
}
