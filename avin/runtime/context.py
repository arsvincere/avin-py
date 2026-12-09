# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from typing import ClassVar

from avin.service.facade import Service
from avin.workspace.root import Workspace


class Context:
    _default: ClassVar[Context | None] = None

    def __init__(
        self,
        wsp: Workspace,
        service: Service | None = None,
    ) -> None:
        self._wsp = wsp
        self._service = service if service is not None else Service(wsp)

    @property
    def wsp(self) -> Workspace:
        return self._wsp

    @property
    def service(self) -> Service:
        return self._service

    @classmethod
    def default(cls) -> Context:
        if cls._default is None:
            ws = Workspace.get()
            cls._default = cls(ws)

        return cls._default

    @classmethod
    def set_default(cls, ctx: Context | None) -> None:
        cls._default = ctx

    @classmethod
    def reset(cls) -> None:
        cls._default = None
