# ────────────────────────────────────────────────────────────────────────────
#  Alex Avin
#  Analyse bar profile
# ────────────────────────────────────────────────────────────────────────────

from avin import Analytics, Asset, BarFeat, Time, TimeFrame, TimeRange
from avin.domain.time import DAY

profiler = Analytics.bar()

btc = Asset.perpetual("bybit.perpetual.btcusdt")
eth = Asset.perpetual("bybit.perpetual.ethusdt")
sol = Asset.perpetual("bybit.perpetual.solusdt")
assets = [btc, eth, sol]

now = Time.now()
begin = Time(now.ts - DAY * 365)
tr = TimeRange(begin, now)

tfs = [TimeFrame.M1, TimeFrame.M5, TimeFrame.H1]
feats = [BarFeat.RANGE, BarFeat.VAL]
profiler.run(assets, tfs, feats, tr)

tfs = [TimeFrame.DAY]
feats = BarFeat.all()
profiler.run(assets, tfs, feats, tr)

tf = TimeFrame.M5
dist = profiler.dist(btc, tf, BarFeat.RANGE)
summary = profiler.summary(btc, tf)
print()
print(dist)
print()
print(summary)
print()
print(summary.feats[BarFeat.RANGE])
print(summary.feats[BarFeat.RANGE].sz_bins)
print(summary.feats[BarFeat.RANGE].size_bins)
