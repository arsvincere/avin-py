# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.runtime.context import Context
from avin.service.facade import Service
from avin.workspace.workspace import Workspace


def test_context_init_with_workspace_and_explicit_service(
    tmp_workspace: Workspace,
) -> None:
    ctx = Context(tmp_workspace)
    assert ctx.ws is tmp_workspace
    assert isinstance(ctx.service, Service)

    explicit_service = Service(tmp_workspace)
    ctx_explicit = Context(tmp_workspace, explicit_service)
    assert ctx_explicit.service is explicit_service


def test_context_default_caches_and_resets(
    tmp_workspace: Workspace,
) -> None:
    Context.set_default(None)
    try:
        first = Context.default()
        second = Context.default()
        assert first is second
        assert first.ws is tmp_workspace

        custom = Context(tmp_workspace)
        Context.set_default(custom)
        assert Context.default() is custom
    finally:
        Context.set_default(None)


def test_context_validation_raises_type_error(
    tmp_workspace: Workspace,
) -> None:
    with pytest.raises(TypeError, match="Expected Workspace"):
        Context("not-a-workspace")  # type: ignore[arg-type]

    with pytest.raises(TypeError, match="Expected Service"):
        Context(tmp_workspace, "not-a-service")  # type: ignore[arg-type]

    with pytest.raises(TypeError, match="Expected Context"):
        Context.set_default("not-a-context")  # type: ignore[arg-type]
