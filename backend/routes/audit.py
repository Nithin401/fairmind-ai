"""
routes/audit.py
POST /api/audit  — Main bias audit endpoint
POST /api/audit/sample — Run audit on built-in sample data
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import random

from services.bias_engine import compute_fairness_metrics, generate_counterfactuals
from services.gemini_service import generate_bias_explanation, generate_remediation_plan
from services.compliance import check_compliance

router = APIRouter()


# ── Request / Response schemas ────────────────────────────────────────────────
class AuditRequest(BaseModel):
    domain: str = Field(
        default="hiring",
        description="Domain: hiring | lending | healthcare | justice"
    )
    protected_attribute: str = Field(
        default="gender",
        description="Protected attribute to analyse (gender, race, age_group, …)"
    )
    predictions: List[int] = Field(
        description="Model output labels (0 = rejected, 1 = approved)"
    )
    ground_truth: List[int] = Field(
        description="True labels (0 = negative, 1 = positive)"
    )
    protected_values: List[str] = Field(
        description="Protected attribute value per sample (e.g. ['male','female',…])"
    )
    sample_input: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Single sample input for counterfactual generation"
    )
    original_decision: Optional[int] = Field(
        default=None,
        description="Decision for the sample_input (0/1)"
    )
    include_remediation: bool = Field(default=True)
    include_compliance:  bool = Field(default=True)


# ── Endpoints ─────────────────────────────────────────────────────────────────
@router.post("/audit")
async def run_audit(req: AuditRequest):
    """
    Full bias audit pipeline:
    1. Compute fairness metrics (Fairlearn)
    2. Generate Gemini explanation
    3. Generate counterfactuals
    4. (Optional) Remediation plan
    5. (Optional) Compliance check
    """
    # Validate inputs
    n = len(req.predictions)
    if len(req.ground_truth) != n or len(req.protected_values) != n:
        raise HTTPException(
            status_code=422,
            detail="predictions, ground_truth, and protected_values must have equal length"
        )
    if n < 10:
        raise HTTPException(
            status_code=422,
            detail="Need at least 10 samples for a meaningful audit"
        )

    # Step 1 — Fairness metrics
    fairness = compute_fairness_metrics(
        predictions=req.predictions,
        ground_truth=req.ground_truth,
        protected_attr=req.protected_values,
        attr_name=req.protected_attribute,
    )

    # Step 2 — LLM explanation
    explanation = await generate_bias_explanation(
        fairness_results=fairness,
        domain=req.domain,
        protected_attr=req.protected_attribute,
    )

    # Step 3 — Counterfactuals
    counterfactuals = []
    if req.sample_input and req.original_decision is not None:
        counterfactuals = generate_counterfactuals(
            sample=req.sample_input,
            protected_attrs=[req.protected_attribute],
            original_decision=req.original_decision,
            domain=req.domain,
        )

    # Step 4 — Remediation (optional)
    remediation = None
    if req.include_remediation:
        remediation = await generate_remediation_plan(
            fairness_results=fairness,
            domain=req.domain,
            protected_attr=req.protected_attribute,
        )

    # Step 5 — Compliance (optional)
    compliance = None
    if req.include_compliance:
        compliance = check_compliance(fairness)

    return {
        "status":          "success",
        "domain":          req.domain,
        "protected_attr":  req.protected_attribute,
        "sample_count":    n,
        "fairness":        fairness,
        "explanation":     explanation,
        "counterfactuals": counterfactuals,
        "remediation":     remediation,
        "compliance":      compliance,
    }


@router.post("/audit/sample")
async def run_sample_audit(
    domain: str = "hiring",
    protected_attr: str = "gender",
    bias_level: str = "medium"
):
    """
    Run an audit on synthetic sample data so users can explore FairMind AI
    without uploading their own data.
    bias_level: low | medium | high
    """
    random.seed(42)

    # Generate synthetic biased dataset
    n = 200
    bias_map = {"low": 0.05, "medium": 0.20, "high": 0.40}
    bias_delta = bias_map.get(bias_level, 0.20)

    groups = ["male", "female"] if protected_attr == "gender" else ["group_a", "group_b"]
    protected_values = [groups[i % 2] for i in range(n)]
    ground_truth = [random.randint(0, 1) for _ in range(n)]

    predictions = []
    for i, (g, gt) in enumerate(zip(protected_values, ground_truth)):
        # Introduce systematic bias against the second group
        if g == groups[1] and gt == 1:
            pred = 1 if random.random() > bias_delta else 0
        else:
            pred = gt if random.random() > 0.05 else (1 - gt)
        predictions.append(pred)

    # Build a sample input for counterfactual demo
    sample_input = {
        "age": "35", protected_attr: groups[0],
        "experience_years": "8", "education": "bachelor"
    }

    req = AuditRequest(
        domain=domain,
        protected_attribute=protected_attr,
        predictions=predictions,
        ground_truth=ground_truth,
        protected_values=protected_values,
        sample_input=sample_input,
        original_decision=1,
        include_remediation=True,
        include_compliance=True,
    )

    result = await run_audit(req)
    result["note"] = f"This audit used synthetic data with '{bias_level}' bias level for demonstration."
    return result
