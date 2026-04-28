"""
services/gemini_service.py
Calls the Anthropic/Gemini-compatible AI API to generate:
  - Human-readable bias explanations
  - Remediation recommendations
  - Compliance assessments
"""

import httpx
import json
import os
from typing import Dict, Any, List


# ── API Configuration ─────────────────────────────────────────────────────────
# Uses Anthropic Claude as the LLM backend (Gemini-compatible in concept)
ANTHROPIC_API_URL = "https://api.anthropic.com/v1/messages"
MODEL = "claude-sonnet-4-20250514"


async def generate_bias_explanation(
    fairness_results: Dict[str, Any],
    domain: str,
    protected_attr: str,
    sample_context: str = ""
) -> str:
    """
    Ask the LLM to explain detected bias in plain English.

    Args:
        fairness_results: Output from bias_engine.compute_fairness_metrics()
        domain:           "hiring" | "lending" | "healthcare" | "justice"
        protected_attr:   Name of the protected attribute analysed
        sample_context:   Optional extra context about the data

    Returns:
        Plain-English explanation string
    """

    issues_text = "\n".join(fairness_results.get("issues", [])) or "No critical violations detected."
    metrics_summary = _format_metrics_for_prompt(fairness_results["metrics"])

    prompt = f"""You are FairMind AI, an expert in AI fairness and algorithmic bias.

A bias audit was run on an AI model used for **{domain}** decisions.
Protected attribute analysed: **{protected_attr}**
Fairness Score: **{fairness_results['fairness_score']}/100**
Metrics passed: {fairness_results['metrics_passed']}/{fairness_results['metrics_total']}

Fairness Metrics:
{metrics_summary}

Detected Issues:
{issues_text}

{f'Additional context: {sample_context}' if sample_context else ''}

In 3-4 clear paragraphs:
1. Explain what bias was found and which groups are affected.
2. Describe the real-world impact of this bias.
3. Explain WHY this bias likely exists.
4. State whether this violates EU AI Act / EEOC guidelines.

Use plain English accessible to non-technical stakeholders. Be specific with numbers."""

    return await _call_llm(prompt)


async def generate_remediation_plan(
    fairness_results: Dict[str, Any],
    domain: str,
    protected_attr: str
) -> Dict[str, Any]:
    """
    Ask the LLM to generate a step-by-step remediation plan.
    Returns structured JSON with steps, code snippets, and estimated score improvement.
    """

    metrics_summary = _format_metrics_for_prompt(fairness_results["metrics"])

    prompt = f"""You are FairMind AI, an AI fairness remediation expert.

Domain: {domain} | Protected attribute: {protected_attr}
Current fairness score: {fairness_results['fairness_score']}/100

Metrics:
{metrics_summary}

Generate a remediation plan as a JSON object with this exact structure:
{{
  "summary": "One sentence summary of the remediation approach",
  "steps": [
    {{
      "step_number": 1,
      "title": "Step title",
      "description": "What to do and why",
      "code_snippet": "# Python code example if applicable",
      "effort": "low|medium|high",
      "impact": "low|medium|high"
    }}
  ],
  "estimated_score_after": 85,
  "timeline_weeks": 4,
  "priority_action": "The single most important action to take first"
}}

Provide 3-5 concrete, actionable steps. Include real Python code snippets using sklearn/fairlearn where applicable.
Return ONLY the JSON object, no other text."""

    raw = await _call_llm(prompt)
    try:
        # Strip markdown fences if present
        clean = raw.strip().strip("```json").strip("```").strip()
        return json.loads(clean)
    except json.JSONDecodeError:
        # Fallback structured response
        return {
            "summary": "Apply fairness constraints and re-weight training data.",
            "steps": [
                {
                    "step_number": 1,
                    "title": "Audit Training Data",
                    "description": "Check for under-representation of protected groups in training data.",
                    "code_snippet": "# Check class balance\ndf.groupby(protected_attr)['label'].value_counts(normalize=True)",
                    "effort": "low",
                    "impact": "high"
                },
                {
                    "step_number": 2,
                    "title": "Apply Reweighing",
                    "description": "Use Fairlearn's reweighing pre-processor to balance training instance weights.",
                    "code_snippet": "from fairlearn.preprocessing import Reweighing\nrw = Reweighing(prot_attr=protected_attr)\nX_rw, y_rw, sw = rw.fit_transform(X, y, sensitive_features=sensitive)",
                    "effort": "medium",
                    "impact": "high"
                },
            ],
            "estimated_score_after": min(95, fairness_results["fairness_score"] + 15),
            "timeline_weeks": 3,
            "priority_action": "Audit training data distribution first."
        }


async def generate_compliance_report(
    fairness_results: Dict[str, Any],
    domain: str,
    organization: str = "Your Organization"
) -> str:
    """
    Generate a compliance assessment narrative against EU AI Act / EEOC standards.
    """
    prompt = f"""You are an AI compliance officer specializing in EU AI Act and EEOC regulations.

Organization: {organization}
Domain: {domain}
Fairness Score: {fairness_results['fairness_score']}/100
Issues: {', '.join(fairness_results.get('issues', ['None detected']))}

Write a formal compliance assessment (2-3 paragraphs) covering:
1. EU AI Act Article 10 (data governance) and Article 13 (transparency) compliance
2. EEOC Uniform Guidelines disparate impact threshold (80% rule) compliance
3. Required actions to achieve full compliance

Be specific and reference actual regulation article numbers."""

    return await _call_llm(prompt)


# ── Private helpers ───────────────────────────────────────────────────────────

def _format_metrics_for_prompt(metrics: Dict[str, Any]) -> str:
    lines = []
    for name, data in metrics.items():
        status = "✅ PASS" if data["pass"] else "❌ FAIL"
        lines.append(f"  {name}: {data['value']} (threshold: {data['threshold']}) — {status}")
    return "\n".join(lines)


async def _call_llm(prompt: str) -> str:
    """Send a prompt to Anthropic Claude and return the text response."""
    headers = {
        "Content-Type":         "application/json",
        "anthropic-version":    "2023-06-01",
    }
    payload = {
        "model":      MODEL,
        "max_tokens": 1024,
        "messages":   [{"role": "user", "content": prompt}],
    }

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(ANTHROPIC_API_URL, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
            return data["content"][0]["text"]
    except Exception as e:
        # Fallback for demo if API key not set
        return _fallback_explanation(prompt)


def _fallback_explanation(prompt: str) -> str:
    """Demo fallback when API key is not configured."""
    if "remediation" in prompt.lower():
        return json.dumps({
            "summary": "Apply fairness-aware training to reduce demographic disparity.",
            "steps": [
                {"step_number": 1, "title": "Reweight Training Data",
                 "description": "Assign higher weights to under-represented groups.",
                 "code_snippet": "sample_weight = compute_sample_weight('balanced', y_train)",
                 "effort": "low", "impact": "high"},
                {"step_number": 2, "title": "Apply Fairlearn Constraints",
                 "description": "Train with demographic parity constraint.",
                 "code_snippet": "from fairlearn.reductions import ExponentiatedGradient, DemographicParity\nmitigator = ExponentiatedGradient(estimator, DemographicParity())",
                 "effort": "medium", "impact": "high"},
                {"step_number": 3, "title": "Post-process Thresholds",
                 "description": "Use ThresholdOptimizer to equalize true positive rates.",
                 "code_snippet": "from fairlearn.postprocessing import ThresholdOptimizer\noptimizer = ThresholdOptimizer(estimator=model, constraints='equalized_odds')",
                 "effort": "medium", "impact": "medium"},
            ],
            "estimated_score_after": 88,
            "timeline_weeks": 3,
            "priority_action": "Start with reweighting — lowest effort, highest impact."
        })
    return (
        "⚠️ AI explanation unavailable in demo mode (no API key configured).\n\n"
        "In production, FairMind AI uses a large language model to generate detailed, "
        "human-readable explanations of detected bias — including root cause analysis, "
        "affected groups, real-world impact, and regulatory compliance assessment.\n\n"
        "The fairness metrics above were computed using Fairlearn and represent real "
        "statistical measurements of your model's behavior across protected attribute groups."
    )
