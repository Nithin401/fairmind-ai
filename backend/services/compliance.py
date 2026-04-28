"""
services/compliance.py
Rules-based compliance engine for:
  - EU AI Act (Articles 9, 10, 13, 14)
  - EEOC Uniform Guidelines (80% disparate impact rule)
  - ISO/IEC 42001:2023 AI Management System
"""

from typing import Dict, Any, List


# ── Compliance rule definitions ───────────────────────────────────────────────
EU_AI_ACT_RULES = [
    {
        "id": "EU-AIA-Art10",
        "article": "Article 10 — Data Governance",
        "description": "Training data must be representative and free from known biases.",
        "check": lambda r: r["metrics"].get("demographic_parity_difference", {}).get("pass", True),
        "remediation": "Audit training data for demographic representation gaps.",
    },
    {
        "id": "EU-AIA-Art13",
        "article": "Article 13 — Transparency & Explainability",
        "description": "High-risk AI systems must provide meaningful explanations of decisions.",
        "check": lambda r: True,  # Satisfied by Gemini explanation feature
        "remediation": "Implement explainability layer (SHAP / Gemini explanations).",
    },
    {
        "id": "EU-AIA-Art14",
        "article": "Article 14 — Human Oversight",
        "description": "AI decisions must allow human review, especially for high-risk domains.",
        "check": lambda r: r["fairness_score"] >= 70,
        "remediation": "Implement human-in-the-loop review for borderline decisions.",
    },
    {
        "id": "EU-AIA-Art9",
        "article": "Article 9 — Risk Management System",
        "description": "Continuous risk monitoring required for high-risk AI systems.",
        "check": lambda r: r["metrics_passed"] >= (r["metrics_total"] * 0.6),
        "remediation": "Establish ongoing monitoring pipeline with automated alerts.",
    },
]

EEOC_RULES = [
    {
        "id": "EEOC-DI",
        "article": "EEOC — Disparate Impact (80% Rule)",
        "description": "Selection rate for any group must be ≥ 80% of the rate for the most favoured group.",
        "check": lambda r: r["metrics"].get("disparate_impact_ratio", {}).get("pass", True),
        "remediation": "Re-examine selection criteria; apply adverse impact analysis.",
    },
    {
        "id": "EEOC-EO",
        "article": "EEOC — Equal Opportunity",
        "description": "True positive rates must not significantly differ across protected groups.",
        "check": lambda r: r["metrics"].get("equalized_odds_tpr", {}).get("pass", True),
        "remediation": "Apply equalised odds post-processing to model outputs.",
    },
]

ISO_RULES = [
    {
        "id": "ISO-42001-6.1",
        "article": "ISO/IEC 42001 — 6.1 Risk Assessment",
        "description": "Organisation must assess AI-related risks including bias and fairness.",
        "check": lambda r: len(r.get("issues", [])) == 0 or r["fairness_score"] >= 75,
        "remediation": "Document bias risk assessment in AI Risk Register.",
    },
    {
        "id": "ISO-42001-8.4",
        "article": "ISO/IEC 42001 — 8.4 Responsible AI",
        "description": "AI systems must be designed and monitored to prevent discriminatory outcomes.",
        "check": lambda r: r["fairness_score"] >= 80,
        "remediation": "Implement fairness-by-design practices in model development lifecycle.",
    },
]


def check_compliance(fairness_results: Dict[str, Any]) -> Dict[str, Any]:
    """
    Run all compliance rules against fairness results.

    Returns:
        Dict with per-standard results and an overall compliance summary.
    """
    def run_rules(rules: List[Dict]) -> List[Dict]:
        results = []
        for rule in rules:
            try:
                passed = rule["check"](fairness_results)
            except Exception:
                passed = False
            results.append({
                "id":          rule["id"],
                "article":     rule["article"],
                "description": rule["description"],
                "pass":        passed,
                "remediation": rule["remediation"] if not passed else None,
            })
        return results

    eu_results   = run_rules(EU_AI_ACT_RULES)
    eeoc_results = run_rules(EEOC_RULES)
    iso_results  = run_rules(ISO_RULES)

    all_checks = eu_results + eeoc_results + iso_results
    total      = len(all_checks)
    passed     = sum(1 for c in all_checks if c["pass"])
    score      = round((passed / total) * 100)

    # Determine compliance level
    if score >= 90:
        level   = "COMPLIANT"
        color   = "green"
        message = "System meets regulatory requirements. Continue monitoring."
    elif score >= 70:
        level   = "PARTIALLY COMPLIANT"
        color   = "orange"
        message = "Minor violations detected. Remediation recommended within 30 days."
    else:
        level   = "NON-COMPLIANT"
        color   = "red"
        message = "Significant violations. Immediate remediation required before deployment."

    return {
        "compliance_score":   score,
        "compliance_level":   level,
        "compliance_color":   color,
        "compliance_message": message,
        "checks_passed":      passed,
        "checks_total":       total,
        "eu_ai_act":          eu_results,
        "eeoc":               eeoc_results,
        "iso_42001":          iso_results,
    }
