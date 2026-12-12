# Atividade Final — Motor de Descontos e Limite de Gastos

Motor de limite mensal de gastos e cashback em Python, com padrões **Strategy** e **Repository**.

## Estrutura

```
src/ledger.py        # Entry e AccountLedger (regra de negócio)
src/strategies.py    # NoDiscountStrategy e TieredCashbackStrategy
src/repository.py    # EntryRepository, InMemoryEntryRepository, PostgresEntryRepository
tests/test_ledger.py # testes pytest
```

## Como rodar os testes

```bash
# 1. entrar na pasta do projeto
cd AtvReposicao

# 2. criar e ativar o ambiente virtual
python -m venv .venv
source .venv/bin/activate        # Windows (PowerShell): .venv\Scripts\Activate.ps1

# 3. instalar as dependências
pip install -r requirements.txt

# 4. rodar os testes (sempre da raiz do projeto)
python -m pytest -v
```

Resultado esperado: `26 passed`.

## Respostas AD 1 a 5

- **Limite mensal padrão:** R$ 1.000,00 (`DEFAULT_MONTHLY_LIMIT`).
- **Despesa acima do limite:** levanta `LimitExceededError` e nada é gravado. Exatamente no limite é permitido.
- **Regra na faixa de transição:** limite inferior inclusivo — R$ 100,00 → 2%; R$ 500,00 → 5%; abaixo de R$ 100,00 → 0%.
- **Classe do repositório:** `src/repository.py` → `PostgresEntryRepository` (interface `EntryRepository`).
- **Cenários de borda nos testes:** 10+ (seção "cenários de borda" em `tests/test_ledger.py`).
- **Comando para rodar os testes:** `python -m pytest -v`