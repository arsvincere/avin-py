# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────


def bootstrap() -> None:
    from avin.workspace import Workspace, setup_logging

    ws = Workspace.get()
    setup_logging(ws)
