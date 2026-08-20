from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import APP_HOST, APP_PORT
from .db import init_db
from .seed import ensure_nhcx_query_pat10482, seed_if_empty
from .routers import intake, clinical, billing, claims, queries, trigger


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    seed_if_empty()
    ensure_nhcx_query_pat10482()
    yield


app = FastAPI(
    title="Inpatient Discharge and Cashless Claims API",
    description="Backend for the Seven-Step Inpatient Discharge and Cashless Claims workflow.",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", tags=["system"])
def health():
    return {"status": "ok"}


app.include_router(intake.router, prefix="/api")
app.include_router(clinical.router, prefix="/api")
app.include_router(billing.router, prefix="/api")
app.include_router(claims.router, prefix="/api")
app.include_router(queries.router, prefix="/api")
app.include_router(trigger.router, prefix="/api")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host=APP_HOST, port=APP_PORT, reload=True)
