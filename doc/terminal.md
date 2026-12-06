# Input
## Assets
• SelectWatchlist(name: str)
• SelectInstrument(iid: InstrumentId)
• SelectChart(tf: TimeFrame)

## Indicators

## Orders
type OrderCommand = (
    PostOrder | AmendOrder | CancelOrder | CancelOrders | CancelAllOrders
)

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
