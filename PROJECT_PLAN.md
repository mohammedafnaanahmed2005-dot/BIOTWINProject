# BioTwin AI — Project Plan

## 1. Product Vision & Scope
**BioTwin AI** is a startup-quality preventive wellness and healthspan intelligence platform built with Python and Streamlit. It creates an interactive 3D digital twin representation of a user's health information using structured health records, AI-powered explanations (via Google Gemini), and longitudinal analytics.

> **Important Disclaimer:** BioTwin AI is a **preventive wellness and health-information platform**, NOT a medical diagnosis, treatment, or clinical decision-support system. All AI insights, organ highlights, and what-if simulations are informational only.

---

## 2. Target Environment & Stack
- **Language:** Python 3.11+ (verified on Python 3.13.2)
- **Framework:** Streamlit (native multipage navigation via `st.navigation` / `st.Page`)
- **Visualization:** Plotly (3D anatomical meshes + interactive charts), optional Three.js GLB viewer with automatic Plotly 3D fallback
- **Data & Validation:** Pandas, NumPy, Pydantic v2
- **Document Parsing:** PyMuPDF (`pymupdf`) for PDF lab reports + CSV parser
- **AI Engine:** Google Gemini API (`google-genai`) with structured Pydantic JSON schemas
- **Database:** SQLAlchemy 2.0 (SQLite for local MVP, PostgreSQL-compatible via `DATABASE_URL`)
- **Deployment:** Streamlit Community Cloud (`app.py`, `requirements.txt`, `.streamlit/config.toml`, `.env.example`, `.gitignore`, `README.md`)

---

## 3. Phased Delivery Plan

### Phase 1: Project Planning & Environment Setup
- Inspect workspace and Python environment (`Python 3.13.2`).
- Create `PROJECT_PLAN.md`, `ARCHITECTURE.md`, and `TASKS.md`.
- Define `requirements.txt`, `.gitignore`, `.env.example`, `.streamlit/config.toml`, and project directory structure.
- Install and verify all Python dependencies.

### Phase 2: Database Layer, Authentication & Synthetic Demo Data
- Implement SQLAlchemy models (`Users`, `Profiles`, `ConsentRecords`, `HealthRecords`, `Biomarkers`, `WearableMetrics`, `AgentInsights`, `EvidenceSources`, `WellnessGoals`, `TimelineEvents`).
- Implement secure password hashing (`pbkdf2_hmac`), user-scoped repository queries, explicit consent tracking, data export, and account/data deletion.
- Create a deterministic synthetic demo data seeder clearly labelled `DEMO DATA`.
- Write unit tests for DB models, auth, and user data isolation.

### Phase 3: Health Records Ingestion & Validation Pipeline
- Implement file validation (extension, MIME/magic bytes, max size).
- Implement PyMuPDF PDF text extraction and CSV parsing.
- Implement regex/structured parser for supported biomarkers:
  - Glucose, Total Cholesterol, HDL, LDL, Triglycerides, Creatinine, ALT, AST, Hemoglobin
- Implement unit normalization (preserving original unit, source, date, and reference ranges without inventing missing ranges).
- Implement uncertain extraction flagging & user confirmation workflow before DB persistence.
- Write unit tests for PDF/CSV extraction, unit normalization, and validation.

### Phase 4: Modular 3D Digital Twin & Organ Registry
- Build a modular `OrganRegistry` mapping 7 organ systems (`Brain`, `Heart`, `Lungs`, `Liver`, `Kidneys`, `Stomach`, `Musculoskeletal`) to validated biomarker and wearable categories.
- Build interactive Plotly 3D anatomical visualization with:
  - 3D rotation, zoom, front/back view presets, reset camera
  - Selectable organ regions synced with organ information panels, related measurements, and historical trend charts
  - Optional Three.js GLB viewer support with automatic Plotly 3D fallback when no GLB asset is present
  - Clear non-diagnostic disclaimer on organ highlighting.

### Phase 5: Multi-Agent Gemini AI System
- Build Gemini API service reading `st.secrets["GEMINI_API_KEY"]` (with env fallback and safe missing-key degradation).
- Implement Pydantic schemas for structured agent outputs.
- Implement 7 specialized agents + Orchestrator:
  1. `BioProfile Agent`
  2. `Biomarker Agent`
  3. `Lifestyle Agent`
  4. `Trend Agent`
  5. `Evidence Agent`
  6. `Wellness Coach Agent`
  7. `Safety Agent`
- Enforce guardrails: read-only access to validated measurements, no fabricated citations, explicit uncertainty & safety notices.

### Phase 6: UI Theme, Reusable Components & All 7 Pages
- Design dark navy + cyan/turquoise futuristic health-tech CSS theme and reusable UI components.
- Implement all 7 Streamlit pages:
  1. **BioTwin Dashboard**
  2. **3D Digital Twin**
  3. **Health Records**
  4. **AI Health Agents**
  5. **Healthspan Analytics** (including illustrative What-If Simulator)
  6. **BioTwin Time Machine** (two-date comparison + organ panel updates)
  7. **Privacy Center** (consent, export, deletion, security status)

### Phase 7: End-to-End Testing & Deployment Readiness
- Run automated test suite (`pytest`) covering startup, navigation, 3D registry/model, PDF/CSV extraction, validation, AI agents (mocked & missing-key), time machine, and user isolation.
- Launch `streamlit run app.py` and verify runtime behavior across pages.
- Finalize `README.md` with Streamlit Community Cloud deployment and secrets instructions.
