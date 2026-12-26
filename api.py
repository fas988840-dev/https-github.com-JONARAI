from fastapi import FastAPI
from fastapi.responses import FileResponse

from agents.runtime import AGENT_RUNTIME_STATUS

app = FastAPI(
    title="JONARAI SPX Read-Only Preview",
    version="0.2.0",
    description="SPX/SPXW information display only; no trading or order execution.",
)


@app.get("/", include_in_schema=False)
def root():
    return FileResponse("dashboard.html")


@app.get("/health")
def health():
    return {
        "status": "ok",
        "mode": "READ_ONLY",
        "execution_enabled": False,
    }


@app.get("/status")
def status():
    # No market feed is configured in this isolated preview.
    # Never substitute synthetic, delayed, or fallback values as live quotes.
    return {
        "status": "not_connected",
        "mode": "READ_ONLY",
        "scope": {
            "index": "SPX",
            "options": "SPXW",
            "expiration": "0DTE",
        },
        "market_data": "NOT_CONNECTED",
        "options_chain": "NOT_CONNECTED",
        "options_flow": "NOT_CONNECTED",
        "greeks": "NOT_CONNECTED",
        "gamma": "NOT_CONNECTED",
        "execution_enabled": False,
        "message": "لم يتم ربط مصدر بيانات موثوق. لا توجد أسعار مباشرة.",
    }


@app.get("/agents/status")
def agents_status():
    """Expose implementation maturity without claiming market-data connectivity."""
    return {
        "catalog_count": 24,
        "implemented_read_only_count": len(AGENT_RUNTIME_STATUS),
        "specification_only_count": 24 - len(AGENT_RUNTIME_STATUS),
        "agents": AGENT_RUNTIME_STATUS,
        "mode": "READ_ONLY",
        "execution_enabled": False,
        "market_data_connected": False,
    }
