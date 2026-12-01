# Intelligent Analytics Platform

Upload a CSV or Excel file and get a complete analysis in one run: a data profile, automated cleaning, statistics, trained and compared ML models, clusters, anomalies, ranked findings and, optionally, a short AI-written business brief.

Built with FastAPI, scikit-learn, pandas and Streamlit.

---

## What it does

One request to `POST /analysis/run` runs every stage. Each stage adds its output to a shared `KnowledgeContext`, so later stages build on earlier ones.

```text
Upload ─► ETL ─► Cleaning ─► Analytics ─► Machine Learning ─► Clustering
                                                                  │
   Dashboard ◄─ Business Brief ◄─ Insight Candidates ◄─ Anomaly Detection
```

| Stage | What happens |
|---|---|
| **ETL** | Loads CSV/Excel, infers column types, profiles missing values, duplicates and outliers, scores data quality. |
| **Cleaning** | Removes duplicates, fills missing values, caps outliers, drops columns that are more than 50% missing, then re-scores quality. Every action is recorded. |
| **Analytics** | Summary statistics, KPIs, correlations (Pearson/Spearman/Kendall), trends over time, segmentation and rule-based insights. |
| **Machine Learning** | Picks a target column, detects regression vs. classification, engineers features, trains linear, random forest, extra trees and gradient boosting models, and keeps the best one. Feature importance explains what drives the target. |
| **Clustering** | K-Means over 2–6 clusters, picked by silhouette score. Weak clusterings (silhouette below 0.25) are not reported as findings. |
| **Anomaly Detection** | Isolation Forest, flagging rows whose scores fall below Q1 − 3×IQR, so clean data is not forced to contain anomalies. |
| **Insight Candidates** | Turns the outputs above into a ranked list of findings, each with its evidence. Leads with **target drivers**: how the target differs between groups, e.g. *"median price is 1,492,000 when brand is mg, vs 298,500 when it is datsun (+400%)"*. Text columns compare their highest and lowest group; numeric columns compare the top and bottom quarter. A driver is kept only when both groups have 30+ rows, the gap is at least 10% (5 points for class rates) and a Mann-Whitney test gives p < 0.01. |
| **Business Brief** *(optional)* | Google Gemini rewrites the findings as a short brief, guided by the user's goal. Every number in the brief is checked against the findings' evidence, and statements that don't match are removed. Skipped when no API key is set. |
| **Dashboard** | Chart-ready data for the frontend. |

The Streamlit app shows the results across seven pages: Overview, Data Profile, Cleaning, Data Quality, Analytics, Machine Learning and Business Insights. The Analytics page charts each column's distribution and the strongest correlations (blue for positive, red for negative); Business Insights leads with the target drivers.

More detail: [knowledge pipeline](docs/architecture/knowledge_pipeline.md) · [technical debt](docs/technical_debt.md)

---

## Running locally

Requires Python 3.12 and [uv](https://docs.astral.sh/uv/). Run both commands from the repository root, since the Streamlit theme in `.streamlit/config.toml` is only picked up from there:

```bash
uv sync
uv run uvicorn app.main:app --reload
uv run streamlit run frontend/app.py
```

- API docs: http://127.0.0.1:8000/docs
- App: http://localhost:8501. The frontend calls the API at `http://127.0.0.1:8000`; set `API_URL` to change it.

Results are written under `workspaces/`, one folder per analysis.

### Optional: AI business brief

Copy `.env.example` to `.env` and add a free key from [Google AI Studio](https://aistudio.google.com/apikey):

```env
GEMINI_API_KEY=your-key
LLM_MODEL=gemini-3.8-flash
```

Only column names, summary statistics and findings are sent to Google, never raw rows. On Gemini's free tier, Google may use what you send to improve its products, so don't enable this for confidential data. Without a key, everything else runs as normal.

---

## Tests

```bash
uv run pytest tests/unit tests/integration -q
```

The Gemini call is replaced by a fake client in tests, and `tests/conftest.py` clears `GEMINI_API_KEY`, so tests never make network calls.

On machines where local Python packages are blocked (for example by Windows Smart App Control), run them in Docker instead:

```bash
docker run --rm -v "$PWD:/app" -w /app \
  -e UV_PROJECT_ENVIRONMENT=/tmp/venv -e UV_LINK_MODE=copy \
  ghcr.io/astral-sh/uv:python3.12-bookworm-slim \
  sh -c "uv sync --frozen -q && uv run --frozen pytest tests/unit tests/integration -q -p no:cacheprovider"
```

---

## API

| Endpoint | Purpose |
|---|---|
| `POST /analysis/run` | Upload a file (plus optional `target_column` and `objective`) and run everything. This is what the app uses. |
| `POST /workspaces/`, `POST /datasets/upload` | Create a workspace and upload a dataset into it for step-by-step runs. |
| `POST /etl/run`, `/analytics/run`, `/ml/run` | Run a single stage on a registered dataset. |
| `POST /pipeline/run` | Run the full pipeline on a registered dataset. |

---

## Project layout

```text
app/
  api/            FastAPI routers and response serialisers
  core/           constants, enums, settings, error handlers
  schemas/        Pydantic models for every stage's input and output
  services/       one package per stage (etl, cleaning, analytics, ml, unsupervised,
                  anomaly_detection, explainability, insight_candidates,
                  business_brief, dashboard) plus pipeline/ to run them in order
  repositories/   reading and writing workspaces, datasets, models and artifacts
frontend/
  app.py          Streamlit entry point
  views/          one module per results page
  components/     shared UI pieces
tests/
  unit/           per-service tests
  integration/    full pipeline and API tests
```

---

## Known limitations

- A full run takes about 3–5 minutes for 3,000 rows, mostly in model training. The app waits up to 10 minutes.
- Target drivers are associations, not causes: one column's effect can stand in for another's (diesel cars may also be newer or larger).
- Trends are shown only as a table, not a chart.
- The target column is chosen automatically unless `target_column` is passed to the API; the app has no field for it yet.
