"""Larkspur Treasury Dashboard API (fictional client, synthetic data)."""

from __future__ import annotations

import json
import logging
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request, Response
from fastapi.responses import JSONResponse, PlainTextResponse

from . import services
from .config import Settings, get_settings
from .db import Base, make_engine, make_sessionmaker, ping
from .seed import seed


class JsonFormatter(logging.Formatter):
    def format(self, record):
        payload = {"level": record.levelname, "msg": record.getMessage(), "logger": record.name}
        payload.update(getattr(record, "extra_fields", {}))
        return json.dumps(payload)


handler = logging.StreamHandler()
handler.setFormatter(JsonFormatter())
log = logging.getLogger("treasury")
log.handlers = [handler]
log.setLevel(logging.INFO)

METRICS = {"requests_total": 0, "errors_total": 0, "latency_ms_sum": 0.0}


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    engine = make_engine(settings.database_url)
    Session = make_sessionmaker(engine)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        Base.metadata.create_all(engine)
        if settings.seed_demo_data:
            with Session() as s:
                seed(s)
        log.info("startup", extra={"extra_fields": {"env": settings.app_env, "version": settings.version}})
        yield
        engine.dispose()

    app = FastAPI(title="Larkspur Treasury Dashboard", version=settings.version, lifespan=lifespan)

    def db():
        with Session() as s:
            yield s

    @app.middleware("http")
    async def observe(request: Request, call_next):
        rid = request.headers.get("x-request-id") or uuid.uuid4().hex[:12]
        t0 = time.perf_counter()
        try:
            response: Response = await call_next(request)
        except Exception:
            METRICS["errors_total"] += 1
            log.exception("unhandled", extra={"extra_fields": {"request_id": rid, "path": request.url.path}})
            response = JSONResponse({"detail": "internal error", "request_id": rid}, status_code=500)
        ms = (time.perf_counter() - t0) * 1000
        METRICS["requests_total"] += 1
        METRICS["latency_ms_sum"] += ms
        if response.status_code >= 500:
            METRICS["errors_total"] += 1
        response.headers["x-request-id"] = rid
        log.info(
            "request",
            extra={"extra_fields": {"request_id": rid, "method": request.method, "path": request.url.path, "status": response.status_code, "ms": round(ms, 1)}},
        )
        return response

    @app.get("/health/live")
    def live():
        return {"status": "ok"}

    @app.get("/health/ready")
    def ready():
        ok = ping(engine)
        return JSONResponse({"status": "ok" if ok else "degraded", "database": ok, "version": settings.version}, status_code=200 if ok else 503)

    @app.get("/metrics", response_class=PlainTextResponse)
    def metrics():
        return "\n".join(f"treasury_{k} {v}" for k, v in METRICS.items()) + "\n"

    @app.get("/api/positions")
    def positions(s=Depends(db)):
        return services.positions(s)

    @app.get("/api/liquidity")
    def liquidity(s=Depends(db)):
        return services.liquidity(s, settings)

    @app.get("/api/stablecoin")
    def stablecoin(s=Depends(db)):
        return services.stablecoin(s, settings)

    @app.get("/api/alerts")
    def alerts(s=Depends(db)):
        return services.alerts(s, settings)

    @app.get("/api/summary")
    def summary(s=Depends(db)):
        pos = services.positions(s)
        sc = services.stablecoin(s, settings)["latest"]
        al = services.alerts(s, settings)
        return {
            "total_usd": pos["total_usd"],
            "currencies": len(pos["by_currency"]),
            "usdl_supply": sc["supply"] if sc else None,
            "usdl_reserve_ratio": sc["reserve_ratio"] if sc else None,
            "open_alerts": len(al),
            "high_alerts": sum(a["severity"] == "high" for a in al),
            "env": settings.app_env,
        }

    return app


app = create_app()
