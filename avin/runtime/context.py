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
        service: Service | None = None,
    ) -> None:
        if not isinstance(ws, Workspace):
            raise TypeError(f"Expected Workspace, got {type(ws).__name__}")

        if service is not None and not isinstance(service, Service):
            raise TypeError(f"Expected Service, got {type(service).__name__}")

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
            cls._default = cls(Workspace.get())

        return cls._default

    @classmethod
    def set_default(cls, ctx: Context | None) -> None:
        if ctx is not None and not isinstance(ctx, Context):
            raise TypeError(f"Expected Context, got {type(ctx).__name__}")

        cls._default = ctx
