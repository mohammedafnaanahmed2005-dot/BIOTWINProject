# BioTwin AI — System Architecture

## 1. High-Level Architecture

```
+-------------------------------------------------------------------+
|                     Streamlit Frontend (app.py)                   |
|  Auth Gate & Consent | Sidebar Nav (7 Pages) | Dark Navy/Cyan UI  |
+-------------------------------------------------------------------+
        |                 |                  |                |
        v                 v                  v                v
+---------------+ +---------------+ +---------------+ +-------------+
|  3D Twin &    | | Health Record | |  AI Agent     | | Analytics & |
|  Organ        | | Ingestion     | |  Orchestrator | | Time        |
|  Registry     | | (PyMuPDF/CSV) | |  (Gemini API) | | Machine     |
+---------------+ +---------------+ +---------------+ +-------------+
        |                 |                  |                |
        +-----------------+------------------+----------------+
                                  |
                                  v
+-------------------------------------------------------------------+
|               Data Access & Security Layer (services/db.py)       |
|   User-Scoped Queries | PBKDF2 Auth | Consent | Export | Delete   |
+-------------------------------------------------------------------+
                                  |
                                  v
+-------------------------------------------------------------------+
|          SQLAlchemy 2.0 ORM (SQLite MVP / PostgreSQL Prod)        |
| Users | Profiles | ConsentRecords | HealthRecords | Biomarkers    |
| WearableMetrics | AgentInsights | EvidenceSources | WellnessGoals |
| TimelineEvents                                                    |
+-------------------------------------------------------------------+
```

---

## 2. Directory Structure

```
d:\ro\
├── app.py                          # Main Streamlit entry point & st.navigation
├── requirements.txt                # Python dependencies
├── .gitignore                      # Ignore .env, secrets, local DBs, caches
├── .env.example                    # Example environment variables
├── README.md                       # Setup & Streamlit Cloud deployment guide
├── PROJECT_PLAN.md                 # Phased project plan
├── ARCHITECTURE.md                 # System architecture (this file)
├── TASKS.md                        # Granular task checklist
├── .streamlit/
│   └── config.toml                 # Dark navy / cyan theme configuration
├── src/
│   ├── __init__.py
│   ├── config.py                   # App config, secrets/env loader, constants
│   ├── database/
│   │   ├── __init__.py
│   │   ├── engine.py               # SQLAlchemy engine & session factory
│   │   ├── models.py               # 10 SQLAlchemy ORM models
│   │   ├── repository.py           # User-isolated CRUD, export, deletion
│   │   └── seed_demo.py            # Synthetic DEMO DATA generator
│   ├── auth/
│   │   ├── __init__.py
│   │   └── security.py             # PBKDF2 password hashing, auth & consent checks
│   ├── ingestion/
│   │   ├── __init__.py
│   │   ├── validator.py            # File type/size validation & date/value checks
│   │   ├── parser.py               # PyMuPDF PDF & CSV biomarker extraction
│   │   └── normalizer.py           # Unit normalization & reference preservation
│   ├── twin3d/
│   │   ├── __init__.py
│   │   ├── organ_registry.py       # Modular 7-organ registry & biomarker mapping
│   │   ├── plotly_twin.py          # Interactive Plotly 3D human & organ meshes
│   │   └── threejs_viewer.py       # Optional GLB Three.js viewer with fallback
│   ├── agents/
│   │   ├── __init__.py
│   │   ├── schemas.py              # Pydantic v2 structured output schemas
│   │   ├── gemini_client.py        # Google Gemini API wrapper & safe fallback
│   │   ├── specialized.py          # 7 specialized wellness agents
│   │   └── orchestrator.py         # Routing, evidence/safety check, persistence
│   ├── analytics/
│   │   ├── __init__.py
│   │   ├── time_machine.py         # Two-date comparison & organ delta mapping
│   │   └── simulator.py            # Illustrative non-diagnostic What-If engine
│   └── ui/
│       ├── __init__.py
│       ├── theme.py                # Futuristic dark navy/cyan CSS & styling
│       └── components.py           # Reusable cards, badges, charts, disclaimers
├── pages/
│   ├── 1_BioTwin_Dashboard.py
│   ├── 2_3D_Digital_Twin.py
│   ├── 3_Health_Records.py
│   ├── 4_AI_Health_Agents.py
│   ├── 5_Healthspan_Analytics.py
│   ├── 6_BioTwin_Time_Machine.py
│   └── 7_Privacy_Center.py
└── tests/
    ├── __init__.py
    ├── test_database_and_auth.py
    ├── test_ingestion.py
    ├── test_twin3d.py
    ├── test_agents.py
    └── test_analytics.py
```

---

## 3. Data Model (10 SQLAlchemy Tables)

1. **`users`**: `id`, `email`, `username`, `password_hash`, `is_demo`, `created_at`
2. **`profiles`**: `id`, `user_id` (FK), `full_name`, `age`, `biological_sex`, `height_cm`, `weight_kg`, `activity_level`, `updated_at`
3. **`consent_records`**: `id`, `user_id` (FK), `consent_type`, `accepted`, `version`, `timestamp`
4. **`health_records`**: `id`, `user_id` (FK), `source_filename`, `file_type`, `upload_date`, `record_date`, `raw_text_excerpt`, `status`, `is_demo`
5. **`biomarkers`**: `id`, `user_id` (FK), `health_record_id` (FK), `name`, `canonical_name`, `value`, `unit`, `original_value`, `original_unit`, `ref_low`, `ref_high`, `ref_text`, `measured_at`, `organ_system`, `confidence`, `confirmed`, `is_demo`
6. **`wearable_metrics`**: `id`, `user_id` (FK), `recorded_date`, `resting_hr`, `hrv_ms`, `sleep_hours`, `steps`, `hydration_liters`, `active_minutes`, `is_demo`
7. **`agent_insights`**: `id`, `user_id` (FK), `question`, `agents_invoked`, `summary`, `structured_payload`, `uncertainty_note`, `safety_disclaimer`, `created_at`
8. **`evidence_sources`**: `id`, `insight_id` (FK), `title`, `source_type`, `url_or_ref`, `evidence_level`
9. **`wellness_goals`**: `id`, `user_id` (FK), `title`, `category`, `target_value`, `current_value`, `unit`, `status`, `updated_at`
10. **`timeline_events`**: `id`, `user_id` (FK), `event_date`, `event_type`, `title`, `description`, `organ_system`, `is_demo`

---

## 4. Security & Privacy Design
- **Authentication:** PBKDF2-HMAC-SHA256 with per-user random 16-byte salt.
- **Session vs Persistence:** `st.session_state` holds only the authenticated `user_id` token for the current session; all records are persisted in SQLAlchemy and queried with mandatory `user_id == current_user_id` filters.
- **Secrets Management:** `st.secrets["GEMINI_API_KEY"]` with `os.getenv("GEMINI_API_KEY")` fallback; never rendered in UI or logs.
- **Cloud Readiness:** No hardcoded local absolute paths; database URL configurable via `st.secrets["DATABASE_URL"]` or `DATABASE_URL` env var (defaults to relative `sqlite:///biotwin.db` for local MVP).
- **AI Guardrails:** Agents only receive read-only serialized summaries of confirmed records; no write path exists from AI outputs to `biomarkers` or `health_records`.
