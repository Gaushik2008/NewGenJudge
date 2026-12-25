from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from ngj import models  # noqa: F401  every table registered before first query
from ngj.shared.config import get_settings
from ngj.shared.db import get_session
from ngj_api import auth, cases, evidence, legal, proceedings, resolution, review

DISCLAIMER = (
    "NewGenJudge produces AI-assisted, non-binding assessments of Indian civil disputes. "
    "It is not a court, does not give legal advice and does not issue orders."
)

app = FastAPI(title="NewGenJudge API", description=DISCLAIMER, version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origins,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)



@app.middleware("http")
async def security_headers(request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    response.headers.setdefault("Cache-Control", "no-store")  # case data must not sit in shared caches
    response.headers.setdefault("Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'")
    return response


app.include_router(legal.router)
app.include_router(auth.router)
app.include_router(cases.router)
app.include_router(evidence.router)
app.include_router(proceedings.router)
app.include_router(resolution.router)
app.include_router(review.router)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/ready")
def ready(session: Session = Depends(get_session)):
    try:
        session.execute(text("SELECT 1"))
    except Exception as exc:  # database down is the one thing readiness reports
        raise HTTPException(503, "database unavailable") from exc
    return {"status": "ready", "llm_provider": get_settings().llm_provider}
