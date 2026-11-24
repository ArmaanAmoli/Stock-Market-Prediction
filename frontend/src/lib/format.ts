export const inr = (value: number, decimals = 2) =>
  new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  }).format(value);

export const number = (value: number, decimals = 2) =>
  new Intl.NumberFormat("en-IN", { maximumFractionDigits: decimals }).format(value);

export const shortTicker = (ticker: string) => ticker.replace(/\.NS$/, "");

export const formatDate = (value: string, includeTime = false) =>
  new Intl.DateTimeFormat("en-IN", {
    dateStyle: "medium",
    ...(includeTime ? { timeStyle: "short" } : {}),
    timeZone: "Asia/Kolkata",
  }).format(new Date(value));

export const signed = (value: number, suffix = "") =>
  `${value >= 0 ? "+" : ""}${value.toFixed(2)}${suffix}`;
