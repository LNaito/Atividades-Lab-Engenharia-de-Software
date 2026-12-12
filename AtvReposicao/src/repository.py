"""Padrão Repository. Banco relacional (PostgreSQL), sem SQLite.

Uso:  PostgresEntryRepository("postgresql+psycopg2://user:pass@localhost/ledger")
"""
from abc import ABC, abstractmethod
from datetime import date
from typing import List, Optional

from sqlalchemy import (Boolean, Column, Date, Integer, MetaData, Numeric,
                        String, Table, create_engine, extract, insert,
                        select, update)

from .ledger import Entry


class EntryRepository(ABC):
    @abstractmethod
    def add(self, entry: Entry) -> Entry: ...
    @abstractmethod
    def get(self, entry_id: int) -> Optional[Entry]: ...
    @abstractmethod
    def list_by_month(self, year: int, month: int) -> List[Entry]: ...
    @abstractmethod
    def update(self, entry: Entry) -> Entry: ...


class InMemoryEntryRepository(EntryRepository):
    """Implementação para testes unitários (sem banco)."""
    def __init__(self):
        self._data, self._seq = {}, 0

    def add(self, entry):
        self._seq += 1
        entry.id = self._seq
        self._data[entry.id] = entry
        return entry

    def get(self, entry_id):
        return self._data.get(entry_id)

    def list_by_month(self, year, month):
        return [e for e in self._data.values()
                if e.occurred_on.year == year and e.occurred_on.month == month]

    def update(self, entry):
        self._data[entry.id] = entry
        return entry


_metadata = MetaData()
entries_table = Table(
    "entries", _metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("amount", Numeric(12, 2), nullable=False),
    Column("description", String(255), nullable=False, default=""),
    Column("occurred_on", Date, nullable=False),
    Column("cashback", Numeric(12, 2), nullable=False, default=0),
    Column("refunded", Boolean, nullable=False, default=False),
)


class PostgresEntryRepository(EntryRepository):
    """Repositório relacional (PostgreSQL via SQLAlchemy)."""
    def __init__(self, url: str):
        self._engine = create_engine(url)
        _metadata.create_all(self._engine)

    @staticmethod
    def _to_entry(row) -> Entry:
        return Entry(amount=row.amount, description=row.description,
                     occurred_on=row.occurred_on, cashback=row.cashback,
                     refunded=row.refunded, id=row.id)

    def add(self, entry):
        with self._engine.begin() as conn:
            res = conn.execute(insert(entries_table).values(
                amount=entry.amount, description=entry.description,
                occurred_on=entry.occurred_on, cashback=entry.cashback,
                refunded=entry.refunded))
            entry.id = res.inserted_primary_key[0]
        return entry

    def get(self, entry_id):
        with self._engine.connect() as conn:
            row = conn.execute(select(entries_table)
                               .where(entries_table.c.id == entry_id)).first()
        return self._to_entry(row) if row else None

    def list_by_month(self, year, month):
        t = entries_table
        with self._engine.connect() as conn:
            rows = conn.execute(select(t).where(
                extract("year", t.c.occurred_on) == year,
                extract("month", t.c.occurred_on) == month)).all()
        return [self._to_entry(r) for r in rows]

    def update(self, entry):
        with self._engine.begin() as conn:
            conn.execute(update(entries_table)
                         .where(entries_table.c.id == entry.id)
                         .values(refunded=entry.refunded,
                                 cashback=entry.cashback))
        return entry
