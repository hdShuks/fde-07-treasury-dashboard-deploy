"""Deterministic demo data for the fictional Larkspur Bank."""

from __future__ import annotations

import random
from datetime import date, timedelta

from sqlalchemy.orm import Session

from .models import Account, Flow, FxRate, StablecoinSnapshot

ACCOUNTS = [
    ("USD settlement (Fed)", "settlement", "USD", 182_000_000, "US"),
    ("USD nostro, correspondent A", "nostro", "USD", 41_500_000, "US"),
    ("EUR nostro, correspondent B", "nostro", "EUR", 23_800_000, "EU"),
    ("GBP nostro, correspondent C", "nostro", "GBP", 6_200_000, "UK"),
    ("INR nostro, correspondent D", "nostro", "INR", 1_650_000_000, "APAC"),
    ("SGD nostro, correspondent E", "nostro", "SGD", 12_400_000, "APAC"),
    ("MXN nostro, correspondent F", "nostro", "MXN", 96_000_000, "LATAM"),
    ("USDL reserve, cash", "reserve", "USD", 38_000_000, "US"),
]
FX = {"USD": 1.0, "EUR": 1.08, "GBP": 1.27, "INR": 0.012, "SGD": 0.74, "MXN": 0.058}
# Average net daily outflow per currency, in local units (drives the runway calculation)
DAILY_OUT = {"USD": 21_000_000, "EUR": 3_100_000, "GBP": 2_400_000, "INR": 260_000_000, "SGD": 1_500_000, "MXN": 11_000_000}


def seed(session: Session, today: date | None = None) -> None:
    if session.query(Account).first():
        return
    today = today or date.today()
    rng = random.Random(42)
    session.add_all(Account(name=n, kind=k, currency=c, balance=b, region=r) for n, k, c, b, r in ACCOUNTS)
    session.add_all(FxRate(currency=c, usd_per_unit=v) for c, v in FX.items())
    for ccy, out in DAILY_OUT.items():
        for d in range(14):
            day = today + timedelta(days=d)
            session.add(Flow(currency=ccy, day=day, amount=-out * rng.uniform(0.7, 1.3), category="payments_out"))
            session.add(Flow(currency=ccy, day=day, amount=out * rng.uniform(0.4, 0.9), category="payments_in"))
    supply = 60_000_000.0
    for d in range(30, -1, -1):
        day = today - timedelta(days=d)
        supply *= 1 + rng.uniform(-0.01, 0.025)
        session.add(
            StablecoinSnapshot(
                day=day,
                supply=round(supply, 2),
                reserves_cash=round(supply * 0.62, 2),
                reserves_tbills=round(supply * rng.uniform(0.385, 0.40), 2),
                last_attestation=today - timedelta(days=21),
            )
        )
    session.commit()
