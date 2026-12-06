# Input
## Assets
• SelectWatchlist(name: str)
• SelectInstrument(iid: InstrumentId)
• SelectTimeFrame(tf: TimeFrame)

## Indicators

## Orders
OrderEvent
    OrderPosted
    OrderAmended
    OrderFilled
    OrderCanceled
    OrderRejected

## Positions
ClosePositionIntent(asset_id)

# Output
## Assets
ChartLoaded(chart: Chart) | ChartUpdated(iid: InstrumentId, tf: TimeFrame, bar: Bar)
WatchlistChanged(watchlist: Watchlist)

## Order
OrderUpdated(order: AnyOrder)

## Positions
PositionUpdated(position: Position)

## Account
AccountSynced(account: Account)

## Messages
TerminalError(source: str, message: str) (чтобы UI мог показать тост/
TerminalNotify(...) | TerminalInfo(...)
