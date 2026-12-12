"""Padrão Strategy para cálculo de benefício."""
from abc import ABC, abstractmethod
from decimal import Decimal


class DiscountStrategy(ABC):
    @abstractmethod
    def calculate(self, amount: Decimal) -> Decimal:
        """Retorna o benefício (cashback) em reais para o valor."""


class NoDiscountStrategy(DiscountStrategy):
    def calculate(self, amount: Decimal) -> Decimal:
        return Decimal("0.00")


class TieredCashbackStrategy(DiscountStrategy):
    """Faixas (limite inferior INCLUSIVO; no valor exato da transição vale
    o percentual da faixa mais alta):
        < 100,00        -> 0%
        100,00–499,99   -> 2%
        >= 500,00       -> 5%
    """
    TIERS = (  # (valor mínimo, percentual), do maior para o menor
        (Decimal("500.00"), Decimal("0.05")),
        (Decimal("100.00"), Decimal("0.02")),
        (Decimal("0.00"), Decimal("0.00")),
    )

    def calculate(self, amount: Decimal) -> Decimal:
        for minimum, pct in self.TIERS:
            if amount >= minimum:
                return amount * pct
        return Decimal("0.00")
