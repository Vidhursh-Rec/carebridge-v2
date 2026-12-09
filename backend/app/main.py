import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.config import CORS_ORIGINS
from app.db import pool
from app.jobs import scheduler
from app.routes import auth, desk, doctor, family, links, mgmt, patient, pills, providers, tasks

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logging.getLogger("apscheduler").setLevel(logging.WARNING)  # the upload worker runs every 3 s


class _SkipOverlapNotice(logging.Filter):
    """The upload worker runs every 3 s; while the AI is still reading one summary the next tick is
    skipped on purpose (max_instances=1). That is expected, not an error, so don't log it."""
    def filter(self, record: logging.LogRecord) -> bool:
        return "maximum number of running instances reached" not in record.getMessage()


logging.getLogger("apscheduler.scheduler").addFilter(_SkipOverlapNotice())
logging.getLogger("httpx").setLevel(logging.WARNING)


@asynccontextmanager
async def lifespan(app: FastAPI):
    pool.open()
    scheduler.start()
    yield
    scheduler.shutdown(wait=False)
    pool.close()


app = FastAPI(title="CareBridge API", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
# Only the management website calls the API from a browser. The mobile app needs no CORS.
app.add_middleware(CORSMiddleware, allow_origins=CORS_ORIGINS, allow_credentials=False,
                   allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE"],
                   allow_headers=["Authorization", "Content-Type"])


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Cache-Control"] = "no-store"  # health data never sits in a shared cache
    return response


app.include_router(auth.router)
app.include_router(family.router)
app.include_router(patient.router)
app.include_router(doctor.router)
app.include_router(tasks.router)
app.include_router(pills.router)
app.include_router(providers.router)
app.include_router(mgmt.router)
app.include_router(desk.router)
app.include_router(links.router)


@app.get("/health")
def health():
    return {"ok": True}
