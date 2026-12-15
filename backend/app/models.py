from __future__ import annotations

from datetime import date

from sqlalchemy import Date, Float, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base


class Account(Base):
    """A nostro, settlement or reserve account (fictional)."""

    __tablename__ = "accounts"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    kind: Mapped[str] = mapped_column(String(20))  # nostro | settlement | reserve
    currency: Mapped[str] = mapped_column(String(3))
    balance: Mapped[float] = mapped_column(Float)
    region: Mapped[str] = mapped_column(String(20))


class Flow(Base):
    """Forecast cash flow by currency and day (negative = outflow)."""

    __tablename__ = "flows"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    currency: Mapped[str] = mapped_column(String(3))
    day: Mapped[date] = mapped_column(Date)
    amount: Mapped[float] = mapped_column(Float)
    category: Mapped[str] = mapped_column(String(30))


class FxRate(Base):
    __tablename__ = "fx_rates"
    currency: Mapped[str] = mapped_column(String(3), primary_key=True)
    usd_per_unit: Mapped[float] = mapped_column(Float)


class StablecoinSnapshot(Base):
    """Daily supply and reserve snapshot for the USDL pilot token."""

    __tablename__ = "stablecoin_snapshots"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    day: Mapped[date] = mapped_column(Date)
    supply: Mapped[float] = mapped_column(Float)
    reserves_cash: Mapped[float] = mapped_column(Float)
    reserves_tbills: Mapped[float] = mapped_column(Float)
    last_attestation: Mapped[date] = mapped_column(Date)
