# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from bisect import bisect_right

import msgspec
import polars as pl


class Dist(msgspec.Struct, frozen=True):
    vals: tuple[float, ...]
    pdf_vals: tuple[float, ...]
    cdf_vals: tuple[float, ...]
    ccdf_vals: tuple[float, ...]

    def pdf(self, value: float) -> float:
        """Probability Density Function (PDF) / Probability Mass Function

        Плотность (вероятность) каждого значения
        P(X == x)
        """
        idx = bisect_right(self.vals, value) - 1
        if idx < 0 or self.vals[idx] != value:
            return 0.0
        return self.pdf_vals[idx]

    def cdf(self, value: float) -> float:
        """Cumulative Distribution Function (CDF) / Percentile

        Вероятность того, что значение будет меньше или равно текущему
        P(X <= x)
        """
        idx = bisect_right(self.vals, value) - 1
        if idx < 0:
            return 0.0
        return self.cdf_vals[idx]

    def ccdf(self, value: float) -> float:
        """Complementary CDF (CCDF) / Survival Function (1 - CDF)

        Вероятность пройти как минимум до x
        P(X >= x)
        """
        idx = bisect_right(self.vals, value) - 1
        if idx < 0:
            return 1.0
        if value == self.vals[idx]:
            return self.ccdf_vals[idx]
        if idx + 1 < len(self.vals):
            return self.ccdf_vals[idx + 1]
        return 0.0

    @classmethod
    def from_df(cls, df: pl.DataFrame) -> Dist:
        return cls(
            vals=tuple(df["val"].to_list()),
            pdf_vals=tuple(df["pdf"].to_list()),
            cdf_vals=tuple(df["cdf"].to_list()),
            ccdf_vals=tuple(df["ccdf"].to_list()),
        )

    @staticmethod
    def eval(values: pl.Series) -> pl.DataFrame:
        """Evaluate empirical distribution from a Polars Series.

        >>> s = pl.Series("amp", [0.2, 0.5, 0.5, 1.0])
        >>> Dist.eval(s)
        shape: (3, 5)
        ┌─────┬───────┬──────┬──────┬──────┐
        │ val ┆ count ┆ pdf  ┆ cdf  ┆ ccdf │
        │ --- ┆ ---   ┆ ---  ┆ ---  ┆ ---  │
        │ f64 ┆ u32   ┆ f64  ┆ f64  ┆ f64  │
        ╞═════╪═══════╪══════╪══════╪══════╡
        │ 0.2 ┆ 1     ┆ 0.25 ┆ 0.25 ┆ 1.0  │
        │ 0.5 ┆ 2     ┆ 0.5  ┆ 0.75 ┆ 0.75 │
        │ 1.0 ┆ 1     ┆ 0.25 ┆ 1.0  ┆ 0.25 │
        └─────┴───────┴──────┴──────┴──────┘
        """

        if values.is_empty():
            raise ValueError("Cannot build distribution from empty series")

        # >>> s = pl.Series("color", ["r", "b", "r", "g", "b", "b"])
        # >>> s.value_counts()
        # shape: (3, 2)
        # ┌───────┬───────┐
        # │ color ┆ count │
        # │ ---   ┆ ---   │
        # │ str   ┆ u32   │
        # ╞═══════╪═══════╡
        # │ r     ┆ 2     │
        # │ g     ┆ 1     │
        # │ b     ┆ 3     │
        # └───────┴───────┘
        values_counts = values.value_counts(sort=False).sort(values.name)
        total = values.len()

        return (
            values_counts.rename({values_counts.columns[0]: "val"})
            .with_columns((pl.col("count") / total).alias("pdf"))
            .with_columns(
                pl.col("pdf").cum_sum().clip(0.0, 1.0).alias("cdf"),
            )
            .with_columns(
                (1.0 - pl.col("cdf").shift(1, fill_value=0.0))
                .clip(0.0, 1.0)
                .alias("ccdf"),
            )
        )
