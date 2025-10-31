import pandas as pd
pm = pd.read_parquet("data_raw/prices_monthly.parquet")
rm = pd.read_parquet("data_raw/returns_monthly.parquet")
print("month idx equal? ", pm.index.equals(rm.index))
print("months:", pm.index.min(), "→", pm.index.max(), "(", len(pm), ")")
print("tickers:", pm.shape[1])
print(pm.head(3)); print(rm.head(3))

prices = pd.read_parquet("data_raw/prices_monthly.parquet")
returns = pd.read_parquet("data_raw/returns_monthly.parquet")

# 재계산한 수익률과 저장된 수익률 비교
diff = (prices.pct_change() - returns).abs().max().max()
print(f"Max diff between recomputed and saved returns = {diff:.10f}")