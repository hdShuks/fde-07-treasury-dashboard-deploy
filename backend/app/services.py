"""Treasury calculations. Pure functions over the DB so they are easy to test."""

from __future__ import annotations

from collections import defaultdict
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import Settings
from .models import Account, Flow, FxRate, StablecoinSnapshot


def fx(session: Session) -> dict[str, float]:
    return {r.currency: r.usd_per_unit for r in session.scalars(select(FxRate))}


def positions(session: Session) -> dict:
    rates = fx(session)
    by_ccy: dict[str, float] = defaultdict(float)
    accounts = []
    for a in session.scalars(select(Account).order_by(Account.id)):
        usd = a.balance * rates.get(a.currency, 0)
        by_ccy[a.currency] += a.balance
        accounts.append(
            {
                "id": a.id,
                "name": a.name,
                "kind": a.kind,
                "currency": a.currency,
                "region": a.region,
                "balance": round(a.balance, 2),
                "balance_usd": round(usd, 2),
            }
        )
    total_usd = sum(x["balance_usd"] for x in accounts)
    return {
        "total_usd": round(total_usd, 2),
        "accounts": accounts,
        "by_currency": [{"currency": c, "balance": round(b, 2), "balance_usd": round(b * rates.get(c, 0), 2)} for c, b in sorted(by_ccy.items())],
    }


def liquidity(session: Session, settings: Settings, today: date | None = None) -> list[dict]:
    """Runway per currency: days until projected balance (excluding reserve accounts) goes below zero."""
    today = today or date.today()
    balances: dict[str, float] = defaultdict(float)
    for a in session.scalars(select(Account).where(Account.kind != "reserve")):
        balances[a.currency] += a.balance
    net_by_day: dict[str, dict[date, float]] = defaultdict(lambda: defaultdict(float))
    for f in session.scalars(select(Flow).where(Flow.day >= today).order_by(Flow.day)):
        net_by_day[f.currency][f.day] += f.amount
    out = []
    for ccy, bal in sorted(balances.items()):
        days = sorted(net_by_day[ccy])
        running, runway, low = bal, None, bal
        for i, d in enumerate(days):
            running += net_by_day[ccy][d]
            low = min(low, running)
            if running < 0 and runway is None:
                runway = i
        horizon = len(days)
        avg_out = -sum(v for v in net_by_day[ccy].values()) / horizon if horizon else 0
        status = "ok"
        effective = runway if runway is not None else (bal / avg_out if avg_out > 0 else float("inf"))
        if effective < settings.min_liquidity_days:
            status = "breach"
        elif effective < settings.min_liquidity_days * 2:
            status = "watch"
        out.append(
            {
                "currency": ccy,
                "balance": round(bal, 2),
                "avg_net_outflow_per_day": round(avg_out, 2),
                "runway_days": None if effective == float("inf") else round(effective, 1),
                "lowest_projected_balance": round(low, 2),
                "horizon_days": horizon,
                "status": status,
            }
        )
    return out


def stablecoin(session: Session, settings: Settings, today: date | None = None) -> dict:
    today = today or date.today()
    snaps = list(session.scalars(select(StablecoinSnapshot).order_by(StablecoinSnapshot.day)))
    if not snaps:
        return {"history": [], "latest": None}
    hist = [
        {
            "day": s.day.isoformat(),
            "supply": s.supply,
            "reserves": round(s.reserves_cash + s.reserves_tbills, 2),
            "reserve_ratio": round((s.reserves_cash + s.reserves_tbills) / s.supply, 4),
        }
        for s in snaps
    ]
    last = snaps[-1]
    latest = {
        **hist[-1],
        "reserves_cash": last.reserves_cash,
        "reserves_tbills": last.reserves_tbills,
        "cash_share": round(last.reserves_cash / (last.reserves_cash + last.reserves_tbills), 4),
        "last_attestation": last.last_attestation.isoformat(),
        "attestation_age_days": (today - last.last_attestation).days,
    }
    return {"history": hist, "latest": latest}


def alerts(session: Session, settings: Settings, today: date | None = None) -> list[dict]:
    out = []
    for row in liquidity(session, settings, today):
        if row["status"] != "ok":
            out.append(
                {
                    "severity": "high" if row["status"] == "breach" else "medium",
                    "area": "liquidity",
                    "message": f"{row['currency']} runway {row['runway_days']} days (policy minimum {settings.min_liquidity_days})",
                }
            )
    sc = stablecoin(session, settings, today)["latest"]
    if sc:
        if sc["reserve_ratio"] < settings.min_reserve_ratio:
            out.append(
                {"severity": "high", "area": "stablecoin", "message": f"USDL reserve ratio {sc['reserve_ratio']:.4f} below {settings.min_reserve_ratio:.2f}"}
            )
        if sc["attestation_age_days"] > settings.max_attestation_age_days:
            out.append(
                {
                    "severity": "medium",
                    "area": "stablecoin",
                    "message": f"USDL attestation is {sc['attestation_age_days']} days old (limit {settings.max_attestation_age_days})",
                }
            )
    return out
