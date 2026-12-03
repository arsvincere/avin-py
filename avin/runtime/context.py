# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from typing import ClassVar

from avin.service.facade import Service
from avin.workspace.workspace import Workspace


class Context:
    _default: ClassVar[Context | None] = None

    def __init__(
        self,
        ws: Workspace,
        service: Service,
    ) -> None:
        self._ws = ws
        self._service = service if service is not None else Service(ws)

    @property
    def ws(self) -> Workspace:
        return self._ws

    @property
    def service(self) -> Service:
        return self._service

    @classmethod
    def default(cls) -> Context:
        if cls._default is None:
            ws = Workspace.get()
            service = Service(ws)
            cls._default = cls(ws, service)

        return cls._default

    @classmethod
    def set_default(cls, ctx: Context) -> None:
        cls._default = ctx

    @classmethod
    def reset(cls) -> None:
        cls._default = None
