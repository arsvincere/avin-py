from pybit.unified_trading import HTTP

MIN_VAL = 10_000_000

session = HTTP(testnet=False)

# Запрашиваем тикеры для всех линейных контрактов одним запросом
response = session.get_tickers(category="linear")
tickers = response["result"]["list"]  # type: ignore

# Фильтруем контракты с суточным оборотом >= 1,000,000 USDT
liquid_symbols = [
    t["symbol"]
    for t in tickers
    if t["symbol"].endswith("USDT")
    and float(t.get("turnover24h", 0)) >= MIN_VAL
]

print("Filter perpetuals VAL >= {MIN_VAL}: ", len(liquid_symbols), "count")
for ticker in liquid_symbols:
    print(f"{ticker},")
