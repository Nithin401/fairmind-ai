"""
FairMind AI - Main FastAPI Application
Detects, explains, and mitigates bias in AI decision-making systems
"""

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from fastapi.requests import Request
import os

# Import route modules
from routes.audit import router as audit_router
from routes.dashboard import router as dashboard_router
from routes.report import router as report_router

# ── App setup ─────────────────────────────────────────────────────────────────
app = FastAPI(
    title="FairMind AI",
    description="AI Bias Detection, Explanation & Remediation Platform",
    version="1.0.0"
)

# Allow frontend to call backend (CORS)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve static assets (CSS, JS)
app.mount(
    "/static",
    StaticFiles(directory=os.path.join(os.path.dirname(__file__), "../frontend/static")),
    name="static"
)

templates = Jinja2Templates(
    directory=os.path.join(os.path.dirname(__file__), "../frontend/templates")
)

# ── Include routers ────────────────────────────────────────────────────────────
app.include_router(audit_router,     prefix="/api", tags=["Bias Audit"])
app.include_router(dashboard_router, prefix="/api", tags=["Dashboard"])
app.include_router(report_router,    prefix="/api", tags=["Reports"])

# ── Frontend page routes ───────────────────────────────────────────────────────
@app.get("/")
async def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/audit")
async def audit_page(request: Request):
    return templates.TemplateResponse("audit.html", {"request": request})

@app.get("/dashboard")
async def dashboard_page(request: Request):
    return templates.TemplateResponse("dashboard.html", {"request": request})

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
