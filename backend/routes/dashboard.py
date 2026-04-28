"""
routes/dashboard.py
GET /api/dashboard/stats  — Aggregated stats for the dashboard home
"""

from fastapi import APIRouter
import random

router = APIRouter()


@router.get("/dashboard/stats")
async def get_dashboard_stats():
    """
    Returns aggregated audit statistics for the dashboard.
    In production these come from BigQuery / a database.
    Here we return realistic demo data.
    """
    random.seed(7)
    return {
        "overall_fairness_score": 74,
        "total_audits": 1247,
        "critical_alerts": 3,
        "last_audit": "2 hours ago",
        "domains": {
            "hiring":     {"audits": 412, "avg_score": 71, "trend": "+3"},
            "lending":    {"audits": 389, "avg_score": 68, "trend": "-2"},
            "healthcare": {"audits": 283, "avg_score": 82, "trend": "+5"},
            "justice":    {"audits": 163, "avg_score": 61, "trend": "+1"},
        },
        "recent_audits": [
            {"id": "AUD-2847", "domain": "hiring",     "score": 65, "status": "FAIL", "time": "2h ago"},
            {"id": "AUD-2846", "domain": "lending",    "score": 72, "status": "WARN", "time": "5h ago"},
            {"id": "AUD-2845", "domain": "healthcare", "score": 88, "status": "PASS", "time": "8h ago"},
            {"id": "AUD-2844", "domain": "justice",    "score": 59, "status": "FAIL", "time": "1d ago"},
            {"id": "AUD-2843", "domain": "hiring",     "score": 79, "status": "PASS", "time": "1d ago"},
        ],
        "attribute_scores": {
            "gender": 71,
            "race":   63,
            "age":    78,
            "other":  82,
        },
        "compliance_summary": {
            "eu_ai_act": {"score": 75, "level": "PARTIAL"},
            "eeoc":      {"score": 68, "level": "PARTIAL"},
            "iso_42001": {"score": 80, "level": "COMPLIANT"},
        },
    }
