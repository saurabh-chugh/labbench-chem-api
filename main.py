import logging
import os
import uuid
from datetime import datetime, timezone
from typing import Optional

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from auth import *  # noqa: F401,F403 — issue_token, set_scope, get_scope

logger = logging.getLogger("chem-api")
logging.basicConfig(level=logging.INFO)

app = FastAPIXXXX(
    title="Chemical Lookup Integration API",
    description=(
        "Chemical structure lookup & registration service for the research ELN — "
        "AWS-hosted integration layer. Demonstration service: all data is synthetic."
    ),
    version="2.4.1",
)

ui_origins = [o.strip() for o in os.getenv("UI_ORIGIN", "*").split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=ui_origins,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
    expose_headers=["x-request-id"],
)


@app.middleware("http")
async def request_context(request: Request, call_next):
    """Attach a request id, disable caching, and convert unhandled errors to a
    clean 500 while logging the full traceback for operations."""
    request_id = uuid.uuid4().hex[:16]
    try:
        response = await call_next(request)
    except Exception:
        logger.exception("Unhandled error [request_id=%s] %s %s",
                         request_id, request.method, request.url.path)
        response = JSONResponse(
            status_code=500,
            content={"detail": "Internal server error", "request_id": request_id},
        )
    response.headers["x-request-id"] = request_id
    response.headers["cache-control"] = "no-store"
    return response


# ---------- Models ----------
class Compound(BaseModel):
    compound_id: str
    name: str
    formula: str
    mw: str
    purity: str
    batch: str
    proj: Optional[str] = None


# ---------- In-memory stores (synthetic demonstration data) ----------
compounds_db: dict[str, dict] = {
    "VRT-0042": {
        "compound_id": "VRT-0042", "rec": "CMP-000042",
        "name": "4-(aminomethyl)benzamide analog",
        "formula": "C15H18N2O3", "mw": "274.32 g/mol", "purity": "99.2 %",
        "batch": "B-2611-A", "reg": "2026-02-14", "mod": "2026-06-21",
        "proj": "Lead optimization — Series 7",
        "audit": [
            ["2026-02-14 09:12", "Registered", "Initial registration from synthesis request SR-1180"],
            ["2026-03-02 14:40", "Batch linked", "B-2611-A, 2.4 g, QC passed"],
            ["2026-06-21 11:05", "Record updated", "Purity re-assayed after storage review"],
        ],
    },
    "VRT-0117": {
        "compound_id": "VRT-0117", "rec": "CMP-000117",
        "name": "pyrazine carboxamide intermediate",
        "formula": "C11H12N4O2", "mw": "232.24 g/mol", "purity": "98.7 %",
        "batch": "B-2648-C", "reg": "2026-04-02", "mod": "2026-05-11",
        "proj": "Process chemistry",
        "audit": [
            ["2026-04-02 10:28", "Registered", "Intermediate registered from route scouting"],
            ["2026-05-11 16:02", "Batch linked", "B-2648-C, 11.0 g"],
        ],
    },
    "VRT-0338": {
        "compound_id": "VRT-0338", "rec": "CMP-000338",
        "name": "fluorinated indazole scaffold",
        "formula": "C13H9FN2O", "mw": "228.22 g/mol", "purity": "99.5 %",
        "batch": "B-2702-B", "reg": "2026-07-19", "mod": "2026-08-04",
        "proj": "Backup series screen",
        "audit": [
            ["2026-07-19 13:51", "Registered", "Scaffold registered for backup series"],
            ["2026-08-04 09:16", "Batch linked", "B-2702-B, 0.9 g"],
        ],
    },
}

barcodes_db: dict[str, str] = {
    "884512": "VRT-0042",
    "884517": "VRT-0117",
    "884533": "VRT-0338",
}


# ---------- Routes ----------
@app.get("/")
def root():
    return {
        "service": "Chemical Lookup Integration API",
        "status": "running",
        "notice": "demonstration service — synthetic data only",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "chem-api",
        "notice": "demonstration service — synthetic data only",
    }


@app.get("/compounds")
def list_compounds():
    return {
        "compounds": [
            {"compound_id": c["compound_id"], "name": c["name"], "batch": c["batch"]}
            for c in compounds_db.values()
        ],
        "count": len(compounds_db),
    }


@app.post("/compounds", status_code=201)
def register_compound(compound: Compound):
    if compound.compound_id in compounds_db:
        raise HTTPException(status_code=409, detail="Compound already registered")
    record = compound.model_dump()
    record.update({
        "rec": f"CMP-{uuid.uuid4().hex[:6].upper()}",
        "reg": datetime.now(timezone.utc).date().isoformat(),
        "mod": datetime.now(timezone.utc).date().isoformat(),
        "audit": [[datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M"),
                   "Registered", "Registered via integration API"]],
    })
    compounds_db[compound.compound_id] = record
    return record


@app.get("/compounds/{compound_id}")
def chemical_lookup(compound_id: str):
    """Chemical lookup — returns the full compound record for the ELN."""
    compound_id = compound_id.upper()
    if compound_id not in compounds_db:
        raise HTTPException(status_code=404, detail="Compound not found")
    token = issue_token("eln-frontend")
    token = set_scope(token, "compound:read")
    record = dict(compounds_db[compound_id])
    record["access_scope"] = get_scope(token)
    return record


@app.get("/lookup/barcode/{barcode}")
def barcode_lookup(barcode: str):
    """Resolve a scanned barcode to its registered compound record."""
    if barcode not in barcodes_db:
        raise HTTPException(status_code=404, detail="Barcode not linked to a compound")
    token = issue_token("barcode-station")
    token = set_scope(token, "compound:read")
    record = dict(compounds_db[barcodes_db[barcode]])
    record["access_scope"] = get_scope(token)
    return record


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", "8000")))
