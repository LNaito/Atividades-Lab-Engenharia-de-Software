"""Modelo de domínio: Entry e AccountLedger (regra de negócio, sem SQL)."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from typing import Optional

CENT = Decimal("0.01")
DEFAULT_MONTHLY_LIMIT = Decimal("1000.00")  # R$ 1.000,00 por mês


class LimitExceededError(Exception):
    """Despesa rejeitada por ultrapassar o limite mensal."""


class EntryNotFoundError(LookupError):
    """Lançamento inexistente."""


class RefundError(ValueError):
    """Estorno inválido (já estornado)."""


def to_money(value) -> Decimal:
    """Converte para Decimal com 2 casas (nunca use float para dinheiro)."""
    if isinstance(value, float):
        value = str(value)
    return Decimal(value).quantize(CENT, rounding=ROUND_HALF_UP)


@dataclass
class Entry:
    amount: Decimal
    description: str
    occurred_on: date
    cashback: Decimal = Decimal("0.00")
    refunded: bool = False
    id: Optional[int] = None

    def __post_init__(self):
        self.amount = to_money(self.amount)
        if self.amount <= 0:
            raise ValueError("O valor deve ser maior que zero.")


class AccountLedger:
    """Regra de negócio. Persistência fica no repository; benefício na strategy."""

    def __init__(self, repository, strategy=None,
                 monthly_limit=DEFAULT_MONTHLY_LIMIT):
        from .strategies import NoDiscountStrategy
        self._repo = repository
        self._strategy = strategy or NoDiscountStrategy()
        self.monthly_limit = to_money(monthly_limit)

    # --- strategy intercambiável ---
    @property
    def strategy(self):
        return self._strategy

    def set_strategy(self, strategy) -> None:
        self._strategy = strategy

    # --- consultas ---
    def spent_in_month(self, year: int, month: int) -> Decimal:
        entries = self._repo.list_by_month(year, month)
        return sum((e.amount for e in entries if not e.refunded), Decimal("0.00"))

    # --- comandos ---
    def register(self, amount, description: str = "",
                 when: Optional[date] = None) -> Entry:
        """Registra despesa. Se passar do limite mensal: LimitExceededError
        e NADA é gravado. Exatamente no limite é permitido."""
        when = when or date.today()
        entry = Entry(amount, description, when)  # valida valor (ValueError)
        projected = self.spent_in_month(when.year, when.month) + entry.amount
        if projected > self.monthly_limit:
            raise LimitExceededError(
                f"Limite mensal de R$ {self.monthly_limit} excedido "
                f"(seria R$ {projected}).")
        entry.cashback = to_money(self._strategy.calculate(entry.amount))
        return self._repo.add(entry)

    def refund(self, entry_id: int) -> Entry:
        """Estorna: libera o limite do mês e anula o cashback."""
        entry = self._repo.get(entry_id)
        if entry is None:
            raise EntryNotFoundError(f"Lançamento {entry_id} não existe.")
        if entry.refunded:
            raise RefundError("Lançamento já estornado.")
        entry.refunded = True
        entry.cashback = Decimal("0.00")
        return self._repo.update(entry)
