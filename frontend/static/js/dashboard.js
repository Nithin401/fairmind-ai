/**
 * dashboard.js
 * Fetches aggregated stats from /api/dashboard/stats and renders:
 *   - KPI cards
 *   - Bar charts (domain scores + attribute scores)
 *   - Recent audits table
 *   - Compliance progress bars
 */

document.addEventListener("DOMContentLoaded", loadDashboard);

async function loadDashboard() {
  try {
    const res = await fetch("/api/dashboard/stats");
    if (!res.ok) throw new Error("Failed to load stats");
    const data = await res.json();
    renderDashboard(data);
  } catch (err) {
    document.getElementById("dashLoading").innerHTML =
      `<p style="color:var(--red)">Error: ${err.message}</p>`;
  }
}

function renderDashboard(d) {
  document.getElementById("dashLoading").classList.add("hidden");
  document.getElementById("dashContent").classList.remove("hidden");
  document.getElementById("lastAuditLabel").textContent = `Last audit: ${d.last_audit}`;

  // ── KPI Cards ────────────────────────────────────────────────────────────
  const fs = d.overall_fairness_score;
  const kpiColor = fs >= 80 ? "good" : fs >= 60 ? "warn" : "alert";
  document.getElementById("kpiGrid").innerHTML = `
    <div class="kpi-card ${kpiColor}">
      <div class="kpi-label">Overall Fairness Score</div>
      <div class="kpi-value">${fs}<span style="font-size:1.2rem;font-weight:400">/100</span></div>
      <div class="kpi-sub">Across all domains</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">Total Audits</div>
      <div class="kpi-value">${d.total_audits.toLocaleString()}</div>
      <div class="kpi-sub">Lifetime</div>
    </div>
    <div class="kpi-card alert">
      <div class="kpi-label">Critical Alerts</div>
      <div class="kpi-value" style="color:var(--red)">${d.critical_alerts}</div>
      <div class="kpi-sub">Require attention</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">Domains Monitored</div>
      <div class="kpi-value">${Object.keys(d.domains).length}</div>
      <div class="kpi-sub">Active pipelines</div>
    </div>`;

  // ── Domain Chart (bar) ────────────────────────────────────────────────────
  const domainLabels = Object.keys(d.domains).map(k => capitalize(k));
  const domainScores = Object.values(d.domains).map(v => v.avg_score);
  const domainColors = domainScores.map(s => s >= 80 ? "#34a853" : s >= 60 ? "#fbbc04" : "#ea4335");

  new Chart(document.getElementById("domainChart"), {
    type: "bar",
    data: {
      labels: domainLabels,
      datasets: [{
        label: "Avg Fairness Score",
        data: domainScores,
        backgroundColor: domainColors,
        borderRadius: 8,
        borderSkipped: false,
      }],
    },
    options: {
      responsive: true,
      plugins: { legend: { display: false } },
      scales: {
        y: {
          min: 0, max: 100,
          grid: { color: "#f1f3f4" },
          ticks: { font: { family: "Inter" } },
        },
        x: { grid: { display: false }, ticks: { font: { family: "Inter" } } },
      },
    },
  });

  // ── Attribute Chart (doughnut) ────────────────────────────────────────────
  new Chart(document.getElementById("attrChart"), {
    type: "doughnut",
    data: {
      labels: Object.keys(d.attribute_scores).map(capitalize),
      datasets: [{
        data: Object.values(d.attribute_scores),
        backgroundColor: ["#1a73e8", "#ea4335", "#fbbc04", "#34a853"],
        borderWidth: 2,
        borderColor: "#fff",
      }],
    },
    options: {
      responsive: true,
      cutout: "60%",
      plugins: {
        legend: {
          position: "bottom",
          labels: { font: { family: "Inter" }, padding: 16 },
        },
        tooltip: {
          callbacks: {
            label: ctx => ` ${ctx.label}: ${ctx.raw}/100`,
          },
        },
      },
    },
  });

  // ── Recent Audits Table ───────────────────────────────────────────────────
  const tbody = document.getElementById("recentTableBody");
  tbody.innerHTML = d.recent_audits.map(audit => `
    <tr>
      <td><code style="font-size:.8rem;color:var(--blue)">${audit.id}</code></td>
      <td>${capitalize(audit.domain)}</td>
      <td><strong style="color:${audit.score>=80?"var(--green)":audit.score>=60?"var(--orange)":"var(--red)"}">${audit.score}</strong></td>
      <td><span class="status-badge status-${audit.status}">${audit.status}</span></td>
      <td style="color:var(--grey-500);font-size:.85rem">${audit.time}</td>
    </tr>`).join("");

  // ── Compliance Bars ───────────────────────────────────────────────────────
  const comp = d.compliance_summary;
  const standards = [
    { key: "eu_ai_act", name: "EU AI Act" },
    { key: "eeoc",      name: "EEOC"      },
    { key: "iso_42001", name: "ISO 42001" },
  ];
  document.getElementById("complianceBars").innerHTML = standards.map(std => {
    const s = comp[std.key];
    const color = s.score >= 80 ? "#34a853" : s.score >= 60 ? "#fbbc04" : "#ea4335";
    const levelColor = s.level === "COMPLIANT" ? "var(--green)" : "var(--orange)";
    return `<div class="comp-bar-item">
      <div class="comp-bar-label">
        <span class="comp-bar-name">${std.name}</span>
        <span class="comp-bar-score">${s.score}/100</span>
      </div>
      <div class="comp-bar-track">
        <div class="comp-bar-fill" style="width:${s.score}%;background:${color}"></div>
      </div>
      <div class="comp-bar-level" style="color:${levelColor}">${s.level}</div>
    </div>`;
  }).join("");
}

function capitalize(s) {
  return s ? s.charAt(0).toUpperCase() + s.slice(1) : "";
}
