import os
import time
import pandas as pd
import requests
from dotenv import load_dotenv
import yfinance
import time
import pandas as pd
import yfinance as yf

def load_constituents(file_path):
    companies = pd.read_csv(file_path, dtype={"CIK": "string"})
    companies.columns = companies.columns.str.strip()

    companies["Symbol"] = companies["Symbol"].str.strip()
    companies["CIK"] = companies["CIK"].str.strip()

    if companies[["Symbol", "CIK"]].isna().any().any():
        raise ValueError("Some companies have a missing Symbol or CIK.")

    if companies["Symbol"].duplicated().any():
        raise ValueError("Duplicate symbols found in constituents.csv.")

    return companies

def fetch_daily_prices(symbol, year):
    yahoo_symbol = symbol.replace(".", "-")

    prices = yf.download(
        yahoo_symbol,
        start=f"{year}-01-01",
        end=f"{year + 1}-01-01",
        interval="1d",
        auto_adjust=False,
        multi_level_index=False,
        progress=False,
        threads=False,
        timeout=30,
    )

    if prices is None or prices.empty:
        raise ValueError(f"No price data returned for {symbol}.")

    return prices


def prepare_prices(prices, symbol, year):
    prices = prices.copy()
    prices.index.name = "date"
    prices = prices.reset_index()

    prices = prices.rename(columns={
        "Open": "open",
        "High": "high",
        "Low": "low",
        "Close": "close",
        "Adj Close": "adjusted_close",
        "Volume": "volume",
    })

    prices["date"] = pd.to_datetime(prices["date"]).dt.tz_localize(None)
    prices = prices.loc[prices["date"].dt.year == year].copy()
    prices = prices.dropna(subset=["close"])
    prices["Symbol"] = symbol

    return prices.sort_values("date")



#DOUBLE CHECK, but it works. 
def collect_prices(companies, year, pause_seconds=1.0):
    frames = []
    failures = []

    for position, symbol in enumerate(companies["Symbol"], start=1):
        print(f"[{position}/{len(companies)}] Fetching {symbol}")

        try:
            raw_prices = fetch_daily_prices(symbol, year)
            prices = prepare_prices(raw_prices, symbol, year)

            if prices.empty:
                raise ValueError(f"No usable {year} prices for {symbol}.")

            frames.append(prices)

        except Exception as error:
            print(f"  Failed: {error}")
            failures.append({
                "Symbol": symbol,
                "error": str(error),
            })

        if position < len(companies):
            time.sleep(pause_seconds)

    if not frames:
        raise RuntimeError("No stock data was downloaded successfully.")

    combined = pd.concat(frames, ignore_index=True)
    failed = pd.DataFrame(failures, columns=["Symbol", "error"])

    return combined, failed


def merge_company_data(prices, companies):
    merged = prices.merge(
        companies,
        on="Symbol",
        how="left",
        validate="many_to_one",
    )

    key = ["date", "CIK", "Symbol"]

    if merged.duplicated(subset=key).any():
        raise ValueError("Duplicate date/CIK/Symbol combinations found.")

    first_columns = [
        "date", "CIK", "Symbol",
        "open", "high", "low", "close", "adjusted_close", "volume",
    ]
    other_columns = [
        column for column in merged.columns
        if column not in first_columns
    ]

    return (
        merged[first_columns + other_columns]
        .sort_values(key)
        .reset_index(drop=True)
    )

def save_dataset(data, file_path):
    data.to_csv(file_path, index=False, date_format="%Y-%m-%d")
    print(f"Saved {len(data):,} rows to {file_path}")


def main():
    year = 2026
    companies = load_constituents("constituents.csv")

    prices, failures = collect_prices(companies, year)
    merged = merge_company_data(prices, companies)

    save_dataset(merged, f"sp500_prices_{year}.csv")
    save_dataset(failures, f"failed_downloads_{year}.csv")

    if not failures.empty:
        print(
            f"WARNING: Dataset is incomplete. "
            f"{len(failures)} symbols failed; see failed_downloads_{year}.csv."
        )


if __name__ == "__main__":
    main()

