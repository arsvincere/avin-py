# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from .perpetual import Perpetual
from .spot import Spot

type AnyAsset = Spot | Perpetual

# TODO: refactor
# Просто не надо называть активом Index вообще... тогда не понадбится понятие
# трейдабл ассет.
