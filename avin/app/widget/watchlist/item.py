# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import PySide6  # noqa: F401 # isort: skip
from __feature__ import snake_case  # type: ignore # noqa: F401 # isort: skip

from avin.domain.instrument.instrument_id import InstrumentId
from PySide6.QtWidgets import (
    QTreeWidgetItem,
)


class WatchlistItem(QTreeWidgetItem):
    def __init__(self, iid: InstrumentId) -> None:
        super().__init__(
            [
                str(iid.ticker),
            ]
        )
        self._iid = iid

    @property
    def iid(self) -> InstrumentId:
        return self._iid
