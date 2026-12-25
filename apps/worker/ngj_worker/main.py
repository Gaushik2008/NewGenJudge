"""Background worker: picks up proceedings that are queued, or were left running by a process
that died, and advances them.   PYTHONPATH=packages:apps/api:apps/worker python -m ngj_worker.main"""
import logging
import time
from datetime import timedelta

from sqlalchemy import or_, select

from ngj import models  # noqa: F401
from ngj.cases.models import now
from ngj.debate_engine.models import Proceeding
from ngj.orchestration.runner import advance
from ngj.shared.db import SessionLocal

STALE = timedelta(minutes=30)
log = logging.getLogger("ngj.worker")


def tick() -> int:
    with SessionLocal() as session:
        ids = list(session.scalars(select(Proceeding.id).where(or_(
            Proceeding.status == "queued",
            (Proceeding.status == "running") & (Proceeding.updated_at < now() - STALE)))))
    for pid in ids:
        with SessionLocal() as session:
            p = advance(session, pid)
            log.info("proceeding %s -> %s at %s", pid, p.status, p.stage)
    return len(ids)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    while True:
        if not tick():
            time.sleep(3)
