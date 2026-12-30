import pandas as pd 

df = pd.read_csv("sp500_prices_2026.csv")
df = df.sort_values(by = ["CIK", "date"])

df.to_csv("Sorted_Data.csv", index= False)
