# ⚖️ FairMind AI — Bias Detection & Fairness Platform

> **Google Solution Challenge 2026 · Team FairMind AI**  
> Detect, explain, and mitigate bias in AI decision-making systems.

---

## 🗂️ Folder Structure

```
fairmind-ai/
├── backend/
│   ├── main.py                  ← FastAPI app entry point
│   ├── routes/
│   │   ├── audit.py             ← POST /api/audit (bias audit endpoint)
│   │   ├── dashboard.py         ← GET /api/dashboard/stats
│   │   └── report.py            ← POST /api/report/pdf (PDF generation)
│   └── services/
│       ├── bias_engine.py       ← Fairness metrics + counterfactuals (Fairlearn)
│       ├── gemini_service.py    ← LLM explanations via Anthropic Claude / Gemini
│       └── compliance.py        ← EU AI Act / EEOC / ISO 42001 rules engine
├── frontend/
│   ├── templates/
│   │   ├── index.html           ← Landing page
│   │   ├── audit.html           ← Audit UI
│   │   └── dashboard.html       ← Analytics dashboard
│   └── static/
│       ├── css/main.css         ← Complete stylesheet
│       └── js/
│           ├── audit.js         ← Audit page logic
│           └── dashboard.js     ← Dashboard charts (Chart.js)
├── requirements.txt
├── .env.example
└── README.md
```

---

## 🚀 Quick Setup

### 1. Clone / download the project

```bash
cd fairmind-ai
```

### 2. Create a virtual environment

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure API key (optional — app works in demo mode without it)

```bash
cp .env.example .env
# Edit .env and add your ANTHROPIC_API_KEY
```

> Without an API key the app works fully — fairness metrics, counterfactuals, compliance  
> checks, and PDF reports all function. The AI explanation will show a demo placeholder  
> instead of a live LLM response.

### 5. Run the application

```bash
cd backend
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### 6. Open in browser

```
http://localhost:8000
```

---

## 🧪 Using the App

### Option A — Demo Mode (No data needed)
1. Go to **Run Audit** page
2. Click any demo button:
   - `Hiring / Gender (Medium Bias)` — classic hiring bias scenario
   - `Lending / Race (High Bias)` — loan approval disparity
   - `Healthcare / Age (Low Bias)` — age-based diagnostic bias

### Option B — Your Own Data
Paste comma-separated values into the three text areas:
- **Predictions**: your model's output labels `1,0,1,0,1,1,0,...`
- **Ground Truth**: actual correct labels `1,1,0,1,0,1,0,...`
- **Protected Values**: attribute per sample `male,female,male,...`

### Dashboard
Visit `/dashboard` for aggregated fairness metrics, compliance overview, and recent audit history.

---

## 📡 API Reference

### `POST /api/audit`
Full bias audit pipeline.

**Request body:**
```json
{
  "domain": "hiring",
  "protected_attribute": "gender",
  "predictions": [1, 0, 1, 1, 0],
  "ground_truth": [1, 1, 0, 1, 0],
  "protected_values": ["male", "female", "male", "female", "male"],
  "include_remediation": true,
  "include_compliance": true
}
```

**Response includes:**
- `fairness_score` (0–100)
- `metrics` (demographic parity, equalized odds, disparate impact, FPR parity, accuracy parity)
- `group_stats` (per-group positive rate, TPR, accuracy)
- `explanation` (AI-generated natural language report)
- `counterfactuals` (what-if scenarios)
- `compliance` (EU AI Act, EEOC, ISO 42001 checks)
- `remediation` (step-by-step fix plan with code)

---

### `POST /api/audit/sample`
Run a demo audit on synthetic data.

**Query params:** `domain`, `protected_attr`, `bias_level` (low/medium/high)

---

### `POST /api/report/pdf`
Generate a downloadable PDF compliance report.

**Request body:** `{ "audit_result": <audit response object> }`

---

### `GET /api/dashboard/stats`
Returns aggregated dashboard statistics.

---

## 🔬 Fairness Metrics Explained

| Metric | Description | Threshold |
|--------|-------------|-----------|
| Demographic Parity Difference | Gap in positive prediction rates | ≤ 0.10 |
| Equalized Odds (TPR) | Gap in true positive rates | ≤ 0.10 |
| Disparate Impact Ratio | Ratio of positive rates (EEOC 80% rule) | ≥ 0.80 |
| FPR Parity | Gap in false positive rates | ≤ 0.10 |
| Accuracy Parity | Gap in accuracy across groups | ≤ 0.05 |

---

## 🏗️ Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend API | Python · FastAPI · Uvicorn |
| Fairness Metrics | Fairlearn (Microsoft) |
| AI Explanations | Anthropic Claude / Google Gemini |
| PDF Reports | ReportLab |
| Frontend | HTML5 · CSS3 · Vanilla JS |
| Charts | Chart.js |
| Data | Pandas · NumPy · scikit-learn |

---

## 📋 Compliance Standards

- **EU AI Act** — Articles 9, 10, 13, 14 (risk management, data governance, transparency, oversight)
- **EEOC Uniform Guidelines** — Disparate impact (80% rule), equal opportunity
- **ISO/IEC 42001:2023** — AI Management System (6.1 risk assessment, 8.4 responsible AI)

---

## 🌩️ Production Deployment (Google Cloud)

```bash
# Build Docker image
docker build -t fairmind-ai .

# Deploy to Cloud Run
gcloud run deploy fairmind-ai \
  --image fairmind-ai \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated
```

See architecture diagram in the presentation for full Google Cloud setup with:
Vertex AI · Gemini 1.5 Pro · BigQuery · Cloud DLP · Looker Studio · Firebase Hosting

---

## 🤝 Team

**Team FairMind AI** · Google Solution Challenge 2026  
Problem Statement: Unbiased AI Decision-Making

---

*Built with ❤️ for equitable AI*
