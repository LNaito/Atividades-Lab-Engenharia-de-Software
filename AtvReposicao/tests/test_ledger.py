from datetime import date
from decimal import Decimal as D

import pytest

from src.ledger import (AccountLedger, Entry, EntryNotFoundError,
                        LimitExceededError, RefundError)
from src.repository import InMemoryEntryRepository, EntryRepository
from src.strategies import NoDiscountStrategy, TieredCashbackStrategy

JAN = date(2026, 1, 10)


@pytest.fixture
def repo():
    return InMemoryEntryRepository()


@pytest.fixture
def ledger(repo):
    return AccountLedger(repo)  # limite padrão R$ 1000,00


# ---- validação ----
@pytest.mark.parametrize("v", [0, "0.00", -1, "-0.01"])
def test_valor_zero_ou_negativo_levanta_valueerror(ledger, v):
    with pytest.raises(ValueError):
        ledger.register(v, when=JAN)


def test_entry_rejeita_valor_invalido():
    with pytest.raises(ValueError):
        Entry(0, "x", JAN)


# ---- limite mensal ----
def test_despesa_dentro_do_limite_e_registrada(ledger):
    e = ledger.register("300", when=JAN)
    assert e.id == 1 and ledger.spent_in_month(2026, 1) == D("300.00")


def test_despesa_que_ultrapassa_limite_e_rejeitada_e_nao_grava(ledger, repo):
    ledger.register("900", when=JAN)
    with pytest.raises(LimitExceededError):
        ledger.register("100.01", when=JAN)
    assert len(repo.list_by_month(2026, 1)) == 1


# ---- estorno / falha ----
def test_estorno_libera_limite(ledger):
    e = ledger.register("1000", when=JAN)
    ledger.refund(e.id)
    assert ledger.spent_in_month(2026, 1) == D("0.00")
    ledger.register("1000", when=JAN)  # volta a caber


def test_estorno_zera_cashback():
    ledger = AccountLedger(InMemoryEntryRepository(), TieredCashbackStrategy())
    e = ledger.register("500", when=JAN)
    assert e.cashback == D("25.00")
    assert ledger.refund(e.id).cashback == D("0.00")


def test_estorno_duplo_falha(ledger):
    e = ledger.register("10", when=JAN)
    ledger.refund(e.id)
    with pytest.raises(RefundError):
        ledger.refund(e.id)


def test_estorno_de_lancamento_inexistente(ledger):
    with pytest.raises(EntryNotFoundError):
        ledger.refund(999)


def test_falha_no_repositorio_nao_deixa_estado_inconsistente():
    class Quebrado(InMemoryEntryRepository):
        def add(self, entry):
            raise RuntimeError("banco fora do ar")
    repo = Quebrado()
    ledger = AccountLedger(repo)
    with pytest.raises(RuntimeError):
        ledger.register("100", when=JAN)
    assert ledger.spent_in_month(2026, 1) == D("0.00")


# ---- troca de strategy ----
def test_troca_de_strategy_em_tempo_de_execucao(ledger):
    assert ledger.register("500", when=JAN).cashback == D("0.00")
    ledger.set_strategy(TieredCashbackStrategy())
    assert ledger.register("200", when=JAN).cashback == D("4.00")
    ledger.set_strategy(NoDiscountStrategy())
    assert ledger.register("100", when=JAN).cashback == D("0.00")


def test_troca_de_strategy_nao_altera_lancamentos_antigos(repo):
    ledger = AccountLedger(repo, TieredCashbackStrategy())
    e = ledger.register("500", when=JAN)
    ledger.set_strategy(NoDiscountStrategy())
    assert repo.get(e.id).cashback == D("25.00")


# ---- cenários de borda (não óbvios) ----
def test_borda_exatamente_no_limite_e_permitido(ledger):
    ledger.register("1000.00", when=JAN)


def test_borda_um_centavo_acima_do_limite_e_rejeitado(ledger):
    with pytest.raises(LimitExceededError):
        ledger.register("1000.01", when=JAN)


def test_borda_limite_e_por_mes_nao_acumula(ledger):
    ledger.register("1000", when=date(2026, 1, 31))
    ledger.register("1000", when=date(2026, 2, 1))


@pytest.mark.parametrize("valor,esperado", [
    ("99.99", "0.00"),    # logo abaixo da 1ª transição
    ("100.00", "2.00"),   # exatamente na transição -> faixa superior
    ("499.99", "10.00"),  # 9,9998 arredondado
    ("500.00", "25.00"),  # exatamente na 2ª transição -> 5%
])
def test_borda_faixas_do_cashback(valor, esperado):
    ledger = AccountLedger(InMemoryEntryRepository(), TieredCashbackStrategy())
    assert ledger.register(valor, when=JAN).cashback == D(esperado)


def test_borda_arredondamento_half_up_do_cashback():
    ledger = AccountLedger(InMemoryEntryRepository(), TieredCashbackStrategy())
    assert ledger.register("100.25", when=JAN).cashback == D("2.01")  # 2,005


def test_borda_float_nao_gera_erro_de_precisao(ledger):
    assert ledger.register(0.1 + 0.2, when=JAN).amount == D("0.30")


def test_borda_valor_menor_que_um_centavo_vira_zero_e_e_rejeitado(ledger):
    with pytest.raises(ValueError):
        ledger.register("0.004", when=JAN)


def test_borda_estorno_so_libera_o_mes_do_lancamento(ledger):
    jan = ledger.register("1000", when=JAN)
    ledger.register("500", when=date(2026, 2, 5))
    ledger.refund(jan.id)
    assert ledger.spent_in_month(2026, 2) == D("500.00")


def test_repository_e_abstrato():
    with pytest.raises(TypeError):
        EntryRepository()
