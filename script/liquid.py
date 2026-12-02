from pybit.unified_trading import HTTP

MIN_VAL = 10_000_000

session = HTTP(testnet=False)

# Запрашиваем тикеры для всех линейных контрактов одним запросом
response = session.get_tickers(category="linear")
tickers = response["result"]["list"]  # type: ignore

# Фильтруем контракты с суточным оборотом >= 1,000,000 USDT
liquid_symbols = [
    (t["symbol"], t["price24hPcnt"])
    for t in tickers
    if t["symbol"].endswith("USDT")
    and float(t.get("turnover24h", 0)) >= MIN_VAL
]

print("Filter perpetuals VAL >= {MIN_VAL}: ", len(liquid_symbols), "count")
for ticker in liquid_symbols:
    print(f"{ticker},")


# from pybit.unified_trading import HTTP
#
# session = HTTP(testnet=False)
#
# # 1. Получаем актуальные активные бессрочные USDT-контракты
# instruments = session.get_instruments_info(category="linear")["result"][
#     "list"
# ]
# valid_perps = {
#     item["symbol"]
#     for item in instruments
#     if item["contractType"] == "LinearPerpetual"
#     and item["quoteCoin"] == "USDT"
#     and item["status"] == "Trading"
# }
#
# # 2. Получаем тикеры и фильтруем по обороту >= 1M USDT
# tickers = session.get_tickers(category="linear")["result"]["list"]
#
# filtered_data = []
# for t in tickers:
#     symbol = t["symbol"]
#     turnover = float(t.get("turnover24h") or 0)
#
#     if symbol in valid_perps and turnover >= 1_000_000:
#         # Переводим десятичную долю в проценты
#         price_change_pct = float(t.get("price24hPcnt") or 0) * 100
#
#         filtered_data.append({
#             "symbol": symbol,
#             "lastPrice": float(t["lastPrice"]),
#             "turnover24h": turnover,
#             "change24h_pct": round(price_change_pct, 2)
#         })
#
# # Сортируем по изменению цены за 24ч (от лидеров роста к лидерам падения)
# filtered_data.sort(key=lambda x: x["change24h_pct"], reverse=True)
#
# for item in filtered_data[:10]:
#     print(f"{item['symbol']}: цена {item['lastPrice']}, изм. 24ч: {item['change24h_pct']}%, оборот: ${item['turnover24h']:,.0f}")
