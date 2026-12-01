# ────────────────────────────────────────────────────────────────────────────
#  Alex Avin
#  Разведка максимальных плеч по фьючерсам Bybit
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from avin.domain.data.provider import Provider
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.service.facade import Service
from avin.storage.instruments_key import InstrumentsKey
from avin.workspace.workspace import Workspace


def main() -> None:
    ws = Workspace.get()
    service = Service(ws)
    key = InstrumentsKey(Provider.BYBIT, Exchange.BYBIT, Category.PERPETUAL)
    pack = service.instruments._storage.load(key)

    leverages: set[float] = set()
    by_lev: list[tuple[float, str]] = []

    for info in pack:
        raw = info.raw_info
        if raw.get("quoteCoin") != "USDT":
            continue

        lev_filter = raw.get("leverageFilter") or {}
        max_lev_str = lev_filter.get("maxLeverage")
        if not max_lev_str:
            continue

        max_lev = float(max_lev_str)
        leverages.add(max_lev)
        by_lev.append((max_lev, str(info.iid.ticker)))

    by_lev.sort(key=lambda x: (-x[0], x[1]))

    print(f"Total active USDT perpetuals: {len(by_lev)}")
    print(f"Unique maxLeverage values: {sorted(leverages)}")

    bands: tuple[tuple[str, float, float], ...] = (
        ("x >= 100", 100.0, float("inf")),
        ("100 > x >= 50", 50.0, 100.0),
        ("50 > x >= 20", 20.0, 50.0),
        ("20 > x >= 10", 10.0, 20.0),
        ("10 > x >= 5", 5.0, 10.0),
        ("x < 5", 0.0, 5.0),
    )

    for label, low, high in bands:
        matched = [t for lev, t in by_lev if low <= lev < high]
        print(f"\n{label} ({len(matched)} instruments):")
        print(",\n".join(matched))


if __name__ == "__main__":
    main()
