# ────────────────────────────────────────────────────────────────────────────
#  Alex Avin
#  Сводная статистика range и val по инструментам и таймфреймам за 1 год
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from pathlib import Path

import polars as pl
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.domain.time import Time
from avin.domain.time_range import TimeRange
from avin.fmt import format_compact
from avin.service.facade import Service
from avin.storage.data_key import DataKey
from avin.storage.instruments_key import InstrumentsKey
from avin.tool.analytics.bar.stat import BarFeat, BarStat
from avin.workspace.workspace import Workspace

TFS: tuple[MarketData, ...] = (
    MarketData.BAR_1M,
    MarketData.BAR_5M,
    MarketData.BAR_1H,
    MarketData.BAR_DAY,
)
MIN_LEVERAGE = 20.0
OUT_CSV = Path(__file__).parent / "bar_stats_1y.csv"
_YEAR_NS = 365 * 86_400_000_000_000


def main() -> None:
    ws = Workspace.get()
    service = Service(ws)
    inst_key = InstrumentsKey(
        Provider.BYBIT, Exchange.BYBIT, Category.PERPETUAL
    )
    pack = service.instruments._storage.load(inst_key)

    end = Time.now()
    begin = Time(end.ts - _YEAR_NS)
    tr = TimeRange(begin, end)

    rows: list[dict[str, object]] = []
    header = (
        f"{'IID':<30} {'Lev':>4} {'TF':<6} "
        f"{'r_min':>6} {'r_max':>6} {'r_avg':>6} "
        f"{'r_med':>6} {'r_mod':>6} "
        f"{'v_min':>9} {'v_max':>9} {'v_avg':>9} "
        f"{'v_med':>9} {'v_mod':>9}"
    )
    print(header)
    print("-" * len(header))

    for info in pack:
        raw = info.raw_info
        if raw.get("quoteCoin") != "USDT":
            continue

        lev = float((raw.get("leverageFilter") or {}).get("maxLeverage", 0))
        if lev < MIN_LEVERAGE:
            continue

        for md in TFS:
            md_key = DataKey(Provider.BYBIT, info.iid, md)
            if not service.data._storage.available_years(md_key):
                continue

            df = service.data._storage.load_range(md_key, tr)
            if df is None or df.is_empty():
                continue

            df = df.filter(pl.col("volume") > 0)
            if df.is_empty():
                continue

            feat_df = BarStat.eval_features(
                df, feats=(BarFeat.RANGE, BarFeat.VAL), decimals=2
            )
            summary = BarStat.eval_summary(feat_df)
            if summary is None:
                continue

            r = summary[BarFeat.RANGE]
            v = summary[BarFeat.VAL]

            line = (
                f"{str(info.iid):<30} {int(lev):>4} {md.key():<6} "
                f"{r.min:>6.2f} {r.max:>6.2f} {r.avg:>6.2f} "
                f"{r.median:>6.2f} {r.mode:>6.2f} "
                f"{format_compact(v.min):>9} {format_compact(v.max):>9} "
                f"{format_compact(v.avg):>9} {format_compact(v.median):>9} "
                f"{format_compact(v.mode):>9}"
            )
            print(line)

            rows.append(
                {
                    "iid": str(info.iid),
                    "lev": int(lev),
                    "tf": md.key(),
                    "bars": summary.count,
                    "r_min": r.min,
                    "r_max": r.max,
                    "r_avg": round(r.avg, 3),
                    "r_med": r.median,
                    "r_mod": r.mode,
                    "v_min": v.min,
                    "v_max": v.max,
                    "v_avg": round(v.avg, 1),
                    "v_med": v.median,
                    "v_mod": v.mode,
                }
            )

    # if rows:
    #     with OUT_CSV.open("w", newline="") as f:
    #         writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    #         writer.writeheader()
    #         writer.writerows(rows)
    #     print(f"\nSaved {len(rows)} rows to {OUT_CSV}")


if __name__ == "__main__":
    main()
