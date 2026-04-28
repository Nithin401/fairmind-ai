/**
 * audit.js
 * Handles the Bias Audit page:
 *   - Demo mode (POST /api/audit/sample)
 *   - Manual audit (POST /api/audit)
 *   - Renders results: metrics, explanation, counterfactuals, compliance, remediation
 *   - PDF report download
 */

// ── Store last result for PDF download ────────────────────────────────────────
let lastAuditResult = null;

// ── Demo shortcut ─────────────────────────────────────────────────────────────
async function runDemo(domain, attr, biasLevel) {
  showLoading();
  try {
    const url = `/api/audit/sample?domain=${domain}&protected_attr=${attr}&bias_level=${biasLevel}`;
    const res = await fetch(url, { method: "POST" });
    if (!res.ok) throw new Error(await res.text());
    const data = await res.json();
    lastAuditResult = data;
    renderResults(data);
  } catch (err) {
    showError(err.message);
  }
}

// ── Manual audit ──────────────────────────────────────────────────────────────
async function runAudit() {
  // Parse comma-separated inputs
  const rawPreds   = document.getElementById("predictions").value.trim();
  const rawTruths  = document.getElementById("ground_truth").value.trim();
  const rawAttrs   = document.getElementById("protected_values").value.trim();

  if (!rawPreds || !rawTruths || !rawAttrs) {
    alert("Please fill in predictions, ground truth, and protected values — or use a demo button.");
    return;
  }

  const predictions      = rawPreds.split(",").map(v => parseInt(v.trim(), 10));
  const ground_truth     = rawTruths.split(",").map(v => parseInt(v.trim(), 10));
  const protected_values = rawAttrs.split(",").map(v => v.trim());

  // Validate
  if (predictions.some(isNaN) || ground_truth.some(isNaN)) {
    alert("Predictions and ground truth must contain only 0s and 1s.");
    return;
  }
  if (predictions.length < 10) {
    alert("Please provide at least 10 samples for a meaningful audit.");
    return;
  }

  const payload = {
    domain:              document.getElementById("domain").value,
    protected_attribute: document.getElementById("protected_attr").value,
    predictions,
    ground_truth,
    protected_values,
    include_remediation: document.getElementById("include_remediation").checked,
    include_compliance:  document.getElementById("include_compliance").checked,
  };

  showLoading();
  try {
    const res = await fetch("/api/audit", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || "Audit failed");
    }
    const data = await res.json();
    lastAuditResult = data;
    renderResults(data);
  } catch (err) {
    showError(err.message);
  }
}

// ── Loading state ─────────────────────────────────────────────────────────────
function showLoading() {
  document.getElementById("placeholder").classList.add("hidden");
  document.getElementById("resultsContent").classList.add("hidden");
  document.getElementById("loadingState").classList.remove("hidden");
  document.getElementById("auditBtn").disabled = true;

  // Animate loading steps
  const steps = ["step1","step2","step3","step4"];
  steps.forEach(id => {
    document.getElementById(id).classList.remove("active","done");
  });
  let i = 0;
  const interval = setInterval(() => {
    if (i > 0) document.getElementById(steps[i-1]).classList.replace("active","done");
    if (i < steps.length) {
      document.getElementById(steps[i]).classList.add("active");
      i++;
    } else {
      clearInterval(interval);
    }
  }, 600);
}

function hideLoading() {
  document.getElementById("loadingState").classList.add("hidden");
  document.getElementById("auditBtn").disabled = false;
}

function showError(msg) {
  hideLoading();
  document.getElementById("placeholder").classList.add("hidden");
  document.getElementById("resultsContent").classList.remove("hidden");
  document.getElementById("resultsContent").innerHTML = `
    <div class="info-card" style="border-left:4px solid var(--red)">
      <h3>❌ Audit Error</h3>
      <p style="color:var(--red)">${escapeHtml(msg)}</p>
    </div>`;
}

// ── Main render function ──────────────────────────────────────────────────────
function renderResults(data) {
  hideLoading();
  document.getElementById("placeholder").classList.add("hidden");
  const container = document.getElementById("resultsContent");
  container.classList.remove("hidden");

  const { fairness, explanation, counterfactuals, compliance, remediation, domain, protected_attr } = data;
  const fs = fairness.fairness_score;

  // Score colour
  const scoreColor = fs >= 80 ? "var(--green)" : fs >= 60 ? "var(--orange)" : "var(--red)";
  const scoreLabel = fs >= 80 ? "✅ Good" : fs >= 60 ? "⚠️ At Risk" : "❌ Critical";

  let html = "";

  // ── Demo note ──────────────────────────────────────────────────────
  if (data.note) {
    html += `<div class="info-card" style="border-left:4px solid var(--blue);margin-bottom:1rem">
      <h3>ℹ️ Demo Mode</h3><p>${escapeHtml(data.note)}</p></div>`;
  }

  // ── Score banner ───────────────────────────────────────────────────
  html += `
  <div class="score-banner">
    <div class="big-score" style="color:${scoreColor}">${fs}</div>
    <div class="score-context">
      <h2>${scoreLabel} — Fairness Score</h2>
      <p>Domain: <strong>${capitalize(domain)}</strong> · 
         Attribute: <strong>${protected_attr.replace("_"," ")}</strong> · 
         Samples: <strong>${data.sample_count}</strong></p>
      <p style="margin-top:.3rem;font-size:.85rem;color:var(--grey-500)">
        ${fairness.metrics_passed}/${fairness.metrics_total} metrics passed</p>
    </div>
  </div>`;

  // ── Fairness metrics ───────────────────────────────────────────────
  html += `<div class="metrics-grid">`;
  for (const [name, m] of Object.entries(fairness.metrics)) {
    const cls = m.pass ? "pass" : "fail";
    const icon = m.pass ? "✅" : "❌";
    html += `
    <div class="metric-card ${cls}">
      <div class="metric-name">${name.replace(/_/g," ")}</div>
      <div class="metric-value">${m.value}</div>
      <div class="metric-threshold">Threshold: ${m.threshold}</div>
      <div class="metric-status">${icon} ${m.pass ? "PASS" : "FAIL"}</div>
    </div>`;
  }
  html += `</div>`;

  // Group stats
  if (fairness.group_stats) {
    html += `<div class="info-card">
      <h3>👥 Group Statistics</h3>
      <table style="width:100%;border-collapse:collapse;font-size:.85rem">
        <tr style="border-bottom:2px solid var(--grey-200)">
          <th style="text-align:left;padding:.4rem">Group</th>
          <th>Size</th><th>Positive Rate</th><th>TPR</th><th>Accuracy</th>
        </tr>`;
    for (const [g, s] of Object.entries(fairness.group_stats)) {
      html += `<tr style="border-bottom:1px solid var(--grey-100)">
        <td style="padding:.4rem;font-weight:600">${g}</td>
        <td style="text-align:center">${s.size}</td>
        <td style="text-align:center">${(s.positive_rate*100).toFixed(1)}%</td>
        <td style="text-align:center">${(s.tpr*100).toFixed(1)}%</td>
        <td style="text-align:center">${(s.accuracy*100).toFixed(1)}%</td>
      </tr>`;
    }
    html += `</table></div>`;
  }

  // Issues
  if (fairness.issues && fairness.issues.length) {
    html += `<div class="info-card" style="border-left:4px solid var(--red)">
      <h3>⚠️ Detected Violations</h3>`;
    for (const issue of fairness.issues) {
      html += `<p style="margin-bottom:.4rem">• ${escapeHtml(issue)}</p>`;
    }
    html += `</div>`;
  }

  // ── Gemini explanation ─────────────────────────────────────────────
  html += `<div class="info-card">
    <h3>🤖 AI-Generated Explanation</h3>
    <p>${escapeHtml(explanation)}</p>
  </div>`;

  // ── Counterfactuals ────────────────────────────────────────────────
  if (counterfactuals && counterfactuals.length) {
    html += `<div class="info-card"><h3>🔄 Counterfactual Analysis</h3>`;
    for (const cf of counterfactuals) {
      html += `<div class="counterfactual-item">
        <div class="cf-badge">Bias Detected</div>
        <p>${escapeHtml(cf.explanation)}</p>
      </div>`;
    }
    html += `</div>`;
  }

  // ── Compliance ─────────────────────────────────────────────────────
  if (compliance) {
    const cl = compliance.compliance_level;
    const cc = cl === "COMPLIANT" ? "var(--green)" : cl === "PARTIALLY COMPLIANT" ? "var(--orange)" : "var(--red)";
    html += `<div class="info-card"><h3>📋 Compliance Assessment</h3>
      <p style="font-weight:600;color:${cc};margin-bottom:.5rem">${cl} (${compliance.compliance_score}/100)</p>
      <p style="margin-bottom:1rem">${compliance.compliance_message}</p>
      <div class="compliance-checks">`;

    const allChecks = [...(compliance.eu_ai_act||[]), ...(compliance.eeoc||[]), ...(compliance.iso_42001||[])];
    for (const c of allChecks) {
      html += `<div class="check-row">
        <span class="check-icon">${c.pass ? "✅" : "❌"}</span>
        <div>
          <div class="check-article">${escapeHtml(c.article)}</div>
          <div class="check-desc">${escapeHtml(c.description)}</div>
          ${c.remediation ? `<div style="color:var(--red);font-size:.8rem;margin-top:.2rem">⚡ ${escapeHtml(c.remediation)}</div>` : ""}
        </div>
      </div>`;
    }
    html += `</div></div>`;
  }

  // ── Remediation ────────────────────────────────────────────────────
  if (remediation && remediation.steps) {
    html += `<div class="info-card"><h3>🛠️ Remediation Plan</h3>
      <p style="margin-bottom:1rem;color:var(--grey-700)">${escapeHtml(remediation.summary || "")}</p>
      ${remediation.priority_action ? `<p style="background:var(--blue-light);padding:.7rem;border-radius:6px;font-weight:600;color:var(--blue);margin-bottom:1rem">
        ⭐ Priority: ${escapeHtml(remediation.priority_action)}</p>` : ""}
      <div class="remediation-steps">`;
    for (const step of remediation.steps) {
      const effortCls = `effort-${step.effort || "medium"}`;
      html += `<div class="remed-step">
        <div class="step-num">${step.step_number}</div>
        <div class="step-content">
          <h4>${escapeHtml(step.title)}</h4>
          <span class="effort-badge ${effortCls}">Effort: ${step.effort}</span>
          <span class="effort-badge ${`effort-${step.impact||"medium"}`}">Impact: ${step.impact}</span>
          <p style="margin-top:.4rem">${escapeHtml(step.description)}</p>
          ${step.code_snippet ? `<div class="code-block">${escapeHtml(step.code_snippet)}</div>` : ""}
        </div>
      </div>`;
    }
    html += `</div>`;
    if (remediation.estimated_score_after) {
      html += `<p style="margin-top:1rem;font-weight:600;color:var(--green)">
        📈 Estimated score after remediation: ${remediation.estimated_score_after}/100
      </p>`;
    }
    html += `</div>`;
  }

  // ── Action buttons ─────────────────────────────────────────────────
  html += `<div class="actions-bar">
    <button class="btn btn-primary" onclick="downloadPDF()">📄 Download PDF Report</button>
    <a href="/dashboard" class="btn btn-secondary">📊 View Dashboard</a>
  </div>`;

  container.innerHTML = html;
  container.scrollTop = 0;
}

// ── PDF download ──────────────────────────────────────────────────────────────
async function downloadPDF() {
  if (!lastAuditResult) return;
  try {
    const res = await fetch("/api/report/pdf", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ audit_result: lastAuditResult }),
    });
    if (!res.ok) throw new Error("PDF generation failed");
    const blob = await res.blob();
    const url  = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `fairmind_audit_${Date.now()}.pdf`;
    a.click();
    URL.revokeObjectURL(url);
  } catch (err) {
    alert("PDF download failed: " + err.message);
  }
}

// ── Utils ─────────────────────────────────────────────────────────────────────
function escapeHtml(str) {
  if (!str) return "";
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function capitalize(s) {
  return s ? s.charAt(0).toUpperCase() + s.slice(1) : "";
}
