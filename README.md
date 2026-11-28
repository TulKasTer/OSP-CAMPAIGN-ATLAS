# OSP Campaign Atlas

**Organizational Spear Phishing (OSP) & Business Email Compromise (BEC) Research Corpus, Coding & Inter-Rater Reliability Workbench, LLM Coding Microservice, and Reproducible Canonical Template Analysis Platform.**

![Python](https://img.shields.io/badge/Python-%3E%3D3.14.7-3776AB?logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-6.1%2B-092E20?logo=django&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-009688?logo=fastapi&logoColor=white)
![uv](https://img.shields.io/badge/Package%20Manager-uv-DE5FE9)
![Coding Scheme](https://img.shields.io/badge/Coding%20Scheme-V2.1-6D28D9)
![Frozen Dataset](https://img.shields.io/badge/Frozen%20Dataset-N%20%3D%2069-0F766E)

[GitHub Repository](https://github.com/TulKasTer/OSP-CAMPAIGN-ATLAS) · [Coding Scheme V2.1](docs/FREEZE%20CODING%20SCHEME%20V2.1%20-%20OSP%20CAMPAIGN%20ATLAS.md) · [Dataset Schema V2.1](docs/DATASET%20SCHEMA%20V2.1%20-%20OSP%20CAMPAIGN%20ATLAS.md) · [Canonical Templates](templates/README.md) · [Decision Log](log/decision_log.md)

---

## Table of Contents

- [Overview & Research Questions](#overview--research-questions)
- [Corpus Summary, Empirical Highlights & Visual Atlas](#corpus-summary-empirical-highlights--visual-atlas)
- [Coding Methodology & Eligibility Protocol (Schema V2.1)](#coding-methodology--eligibility-protocol-schema-v21)
- [System Architecture](#system-architecture)
- [Web Workbench Features & Role-Based Access Control (RBAC)](#web-workbench-features--role-based-access-control-rbac)
- [LLM Coding Microservice API (`src/llm-api`)](#llm-coding-microservice-api-srcllm-api)
- [Repository Structure](#repository-structure)
- [Getting Started (Local & Docker Compose)](#getting-started-local--docker-compose)
- [Environment Configuration](#environment-configuration)
- [Reproducible Analysis Pipeline](#reproducible-analysis-pipeline)
- [Testing & Verification](#testing--verification)
- [Documentation Index](#documentation-index)
- [Ethical & Defensive Scope, Licensing, Contributors & Citation](#ethical--defensive-scope-licensing-contributors--citation)

---

## Overview & Research Questions

**OSP Campaign Atlas** is an end-to-end empirical cybersecurity research platform designed to collect, screen, code, audit, and synthesize publicly reported **Organizational Spear Phishing (OSP)** and **Business Email Compromise (BEC)** campaigns.

Under [Coding Scheme V2.1](docs/FREEZE%20CODING%20SCHEME%20V2.1%20-%20OSP%20CAMPAIGN%20ATLAS.md):

- **Organizational Spear Phishing (OSP)** refers to incidents in which an attacker selects a specific organization, group, or role and uses tailored deceptive communication—typically involving impersonation of a trusted person, role, organization, or service—to induce a member of the organization to transfer funds, disclose credentials or data, execute a payload, or grant access through an identifiable sequence of events.
- **Business Email Compromise (BEC)** is a subtype of OSP aimed at financial or confidential-information fraud via impersonation of vendors, suppliers, or internal personnel.
- **Aggregate Reports** compile macroeconomic and statistical OSP/BEC figures (incident volume and cumulative financial losses) over defined time periods and geographic scopes, stored separately from individual campaign rows.

The corpus and analysis pipeline directly address two core research questions:

- **RQ1:** *Which persuasion principles predominate in OSP campaigns, and how do they vary by classification (`Pure BEC`, `Pure Spear Phishing`, `Hybrid`)?*
- **RQ2:** *Which tactics appear most frequently, and how do they combine within a single campaign?*

To support rigorous and reproducible research, the repository integrates four core pillars:

1. **Curated & Frozen Corpus (`data/`):** Versioned JSON datasets of in-scope campaigns, aggregate reports, and an audited Exclusion Log, plus an immutable read-only frozen CSV snapshot (`data/dataset_v1_FROZEN.csv`).
2. **Django Coding & Agreement Workbench (`src/myproject/`):** A role-based web application for manual coding, LLM candidate verification, blind secondary coding, judge adjudication, multi-format dataset exports, and interactive template browsing.
3. **FastAPI LLM Coding Microservice (`src/llm-api/`):** A structured extraction service powered by Instructor and LiteLLM (defaulting to local Ollama `qwen3.5:9b`, compatible with cloud providers) implementing 2-phase Gate #1–#3 screening, URL metadata/SHA-256 ingestion, and Cohen's κ agreement calculations.
4. **Reproducible Canonical Template Pipeline (`analysis/`, `templates/`, `figures/`, `writing/`):** Deterministic dataset freezing, 5-variable behavioral signature homologation, `T1`–`T6` defensive template extraction, SVG figure generation, and draft reporting.

---

## Corpus Summary, Empirical Highlights & Visual Atlas

### Corpus Metrics

| Artifact / Stage | Count / Value | Details & Provenance |
| --- | ---: | --- |
| **Candidate Campaign Links Screened** | `94` | `20` manual + `68` (Claude Sonnet 5.5) + `16` (Gemini 4 Argon) → `54` unique validated campaign links and `50` links logged in exclusion |
| **Aggregate Report Sources** | `12` | `11` manual + `1` (Claude) → `12` validated report sources (including FBI IC3 2015–2025) |
| **In-Scope Campaigns (`campaigns-dataset.json`)** | `69` | Published 2021–2026 (`65/69` security vendors, `94.2%`; `4/69` government advisories, `5.8%`) |
| **Aggregate Reports (`reports-dataset.json`)** | `12` | Multi-year statistical threat-intelligence summaries (`REP-0001`–`REP-0012`) |
| **Excluded Campaigns (`exclusion-log.json`)** | `63` | `0` ID overlap with in-scope campaigns (`9` aggregate URLs appear in both files with distinct records separated under Decision Rule #8) |
| **Frozen Analysis Snapshot (`dataset_v1_FROZEN.csv`)** | `N = 69` | Read-only (`0o444`), SHA-256: `07d49ea72da442e971ff266deac3f612c4a985dd307db0e1e05c99acf774e249` |

> [!NOTE]
> `data/dataset_v1_FROZEN.csv` preserves the 2026-11-22 human-coded snapshot (`coder = "Human coded"` across all 69 rows) used as the constant denominator for Week 11 canonical template analysis. Subsequently, `data/dataset/campaigns-dataset.json` updated only `coder` and `agreement_rate` on the `4` directly matched dual-coded records (`CMP-0001`, `CMP-0002`, `CMP-0003`, `CMP-0011`), with pre-update backups preserved in [`data/backups/pre-dual-coded-2026-11-26/`](data/backups/pre-dual-coded-2026-11-26/).

### Key Empirical Findings (`N = 69`)

- **Attack Classification Family:**
  - `Pure Spear Phishing (Targeted lure + Impersonation)`: **`31 / 69` (`44.9%`)**
  - `Pure BEC (Impersonation + Fraud)`: **`19 / 69` (`27.5%`)**
  - `Hybrid Campaign (Targeting + Impersonation + Technical Compromise/AiTM)`: **`19 / 69` (`27.5%`)**
- **Channel Transitions:** Symmetric split between `Multiple transitions` (**`34 / 69`**, `49.3%`) and `None (single channel throughout)` (**`32 / 69`**, `46.4%`), alongside `Different email thread/domain` (`2 / 69`, `2.9%`) and `Other (Messaging app > Corporate email)` (`1 / 69`, `1.4%`).
- **RQ1 — Persuasion Principles (`114` exploded tags, `1.65` per campaign):**
  - `Authority` dominates globally (**`58 / 69`**, `84.1%`), followed by `Urgency` (**`30 / 69`**, `43.5%`), `Liking` (`8 / 69`, `11.6%`), and `Social Proof` (`5 / 69`, `7.2%`).
  - `Pure BEC` relies almost exclusively on `Authority` (`94.7%`) and `Urgency` (`63.2%`), whereas `Pure Spear Phishing` reduces `Urgency` to `25.8%` and elevates rapport-oriented principles (`Liking`: `19.4%`, `Social Proof`: `9.7%`). `Authority + Urgency` is the modal pair (`24 / 69`, `34.8%`).
- **RQ2 — Tactics & Co-occurrence (`189` normalized exploded tags, `2.74` per campaign):**
  - **`63 / 69` (`91.3%`)** campaigns combine **two or more tactics** within a single incident (modal class: `k = 2` tactics at `40.6%`; `k = 3` at `27.5%`; `k = 4` at `15.9%`), with mean tactic density rising from `2.11` (`Pure BEC`) to `2.77` (`Pure Spear Phishing`) and `3.32` (`Hybrid`).
  - Top individual tactics: `Display - name spoofing` (`43.5%`), `Malicious attachment` (`37.7%`), `Malicious link / redirect` (`34.8%`), `Typosquatting / lookalike domain` (`30.4%`), `Compromised legitimate account (ATO)` (`23.2%`), and `Fake login / credential-collection page` (`20.3%`).

### Canonical Defensive Templates (`T1`–`T6`)

Each campaign is encoded into a 5-variable behavioral signature:

`Initial Channel -> Next Channel(s) -> Impersonated Role -> Pretext -> Request`

Raw narrative strings produce `69` unique raw signatures; deterministic homologation rules in [`analysis/canonical_analysis.py`](analysis/canonical_analysis.py) (documented in [`log/decision_log.md`](log/decision_log.md)) reduce the corpus to `40` unique homologated signatures. Applying the pre-registered minimum threshold of **`n ≥ 3` campaigns** yields **6 canonical templates (`T1`–`T6`)** covering **`30 / 69` (`43.5%`)** campaigns, while **`39 / 69` (`56.5%`)** remain non-template outliers (`5` near-miss pairs at `n = 2` and `29` single-campaign variants):

| ID | Abstract Template Title | Count (`n / 69`) | % | Dominant Classification | Sheet |
| --- | --- | ---: | ---: | --- | --- |
| **T1** | B2B Payment Redirection & Vendor Banking Change (Single-Channel BEC) | `12 / 69` | `17.4%` | Pure BEC (`9`) / Hybrid ATO (`3`) | [`T1_vendor_payment_redirection.md`](templates/T1_vendor_payment_redirection.md) |
| **T2** | Internal Executive Payroll / Direct Deposit Redirection | `5 / 69` | `7.2%` | Pure BEC (`5`) | [`T2_executive_payroll_redirection.md`](templates/T2_executive_payroll_redirection.md) |
| **T3** | Dual-Persona (Executive + Vendor) Forwarded Invoice Fraud | `4 / 69` | `5.8%` | Pure BEC (`2`) / Hybrid ATO (`2`) | [`T3_dual_impersonation_invoice_fraud.md`](templates/T3_dual_impersonation_invoice_fraud.md) |
| **T4** | Authority Consultation / Event Quishing (QR-to-Portal Session/Credential Capture) | `3 / 69` | `4.3%` | Pure Spear Phishing (`3`) | [`T4_authority_quishing_consultation.md`](templates/T4_authority_quishing_consultation.md) |
| **T5** | Vendor Shared-Document Lure to Fake Login / AiTM Credential Harvest | `3 / 69` | `4.3%` | Hybrid Compromise + AiTM (`3`) | [`T5_vendor_shared_document_credential_harvest.md`](templates/T5_vendor_shared_document_credential_harvest.md) |
| **T6** | Diplomatic / Policy Consultation Lure to Fake Login / AiTM Credential Harvest | `3 / 69` | `4.3%` | Pure Spear Phishing (`3`) | [`T6_authority_consultation_credential_harvest.md`](templates/T6_authority_consultation_credential_harvest.md) |

### Inter-Rater Agreement Summary

Detailed comparisons between the primary (`JFBV`) and secondary (`SBS`) coding worksheets across `22` analytical campaign variables are documented in [`docs/AGREEMENT RESULTS.md`](docs/AGREEMENT%20RESULTS.md):

- **Matched Campaign Pairs (`4` pairs: `CMP-0001`, `CMP-0002`, `CMP-0003`, `CMP-0011`):**
  - Normalized exact agreement: **`38 / 88` (`43.18%`)**
  - Conservative semantic review: **`68 / 88` (`77.27%`)** (`CMP-0001` reached `81.82%`, stored as `82%`; `CMP-0002` and `CMP-0003` at `77%`; `CMP-0011` at `73%`)
  - Attack classification agreement: **`3 / 4` (`75%`)**, **Cohen's κ = `0.60`** (meets the protocol's `κ ≥ 0.60` criterion)
- **Matched Exclusion-Log Pairs (`4` sources: Breeze Comet, TA2900, TA4903, TA542):** **`4 / 4` (`100%`)** exclusion-rule agreement.

### Visual Atlas Figures

All reproducible SVG visualizations are stored in [`figures/`](figures/):

- [`fig0_prisma_2020_flow.svg`](figures/fig0_prisma_2020_flow.svg) — PRISMA 2020 identification, Gates #1–#3 screening, and inclusion flow
- [`fig1_attack_classifications.svg`](figures/fig1_attack_classifications.svg) — Distribution of Attack Classification families (`N = 69`)
- [`fig2_tactics_persuasion_exploded.svg`](figures/fig2_tactics_persuasion_exploded.svg) — Exploded multi-label prevalence of tactics and persuasion principles (`N = 69`)
- [`fig3_canonical_templates_coverage.svg`](figures/fig3_canonical_templates_coverage.svg) — Canonical template (`T1`–`T6`) coverage vs. outlier campaigns (`n < 3`)

<details>
<summary>Preview Visual Atlas Figures (PRISMA Flow, Classifications, Exploded Tactics/Persuasion, Canonical Coverage)</summary>

![PRISMA 2020 Flow Diagram](figures/fig0_prisma_2020_flow.svg)

![Attack Classifications Distribution](figures/fig1_attack_classifications.svg)

![Exploded Tactics and Persuasion Principles](figures/fig2_tactics_persuasion_exploded.svg)

![Canonical Templates T1-T6 Coverage](figures/fig3_canonical_templates_coverage.svg)

</details>

---

## Coding Methodology & Eligibility Protocol (Schema V2.1)

Every candidate threat-intelligence disclosure follows the mandatory sequential evaluation flow defined in [`docs/CODING ORDER V1.0.md`](docs/CODING%20ORDER%20V1.0.md) and [`docs/FREEZE CODING SCHEME V2.1 - OSP CAMPAIGN ATLAS.md`](docs/FREEZE%20CODING%20SCHEME%20V2.1%20-%20OSP%20CAMPAIGN%20ATLAS.md):

1. **Gate #1 — `attack_classification` (`Rule #1`, evaluated first):** Must exhibit explicit evidence of deliberate target selection (*Test for targeting*) **and** impersonation in the attack path. Mass/opportunistic campaigns (`No target selection (OUT OF SCOPE)`) or attacks without impersonation (`Impersonation unnecessary (OUT OF SCOPE)`) are immediately excluded and logged under `Rule #1`.
2. **Gate #2 — `case_source_type` (`Rule #2`, evaluated second):** Must document a real-life incident (`Standalone campaign report` or `Illustrative case within aggregate report`). Synthetic or non-real cases are excluded under `Rule #2`.
3. **Gate #3 — `campaign_specificity` (`Rule #3`, evaluated third):** Must isolate a single, distinguishable campaign with an identifiable sequence of Channel, Impersonated Role, and Pretext (`Single campaign`). Generalized multi-campaign trends without isolable events are excluded under `Rule #3`.

Once all three gates pass, coding proceeds across **8 logical phases (`28` variables)** for Campaigns, **4 logical phases (`17` variables)** for Aggregate Reports, or **8 variables** (`EXC-XXXX`) for Exclusion Log records:

- **Strict Zero-Inference Rule:** Channels, roles, pretexts, and timing must never be fabricated or inferred (`Not specified in the report` when absent).
- **Evidence-Grounded Persuasion Exception:** `persuasion_principles` may be latently inferred *only* when anchored directly to explicit pretext or request text (e.g., `Authority` when impersonating an executive; `Urgency` when enforcing a strict deadline).
- **Provenance & Independence (Decision Rules #11–#12):** `coder` tracks provenance (`Human coded`, `LLM assisted`, `Human verified`, `Dual coded`). `agreement_rate` remains `"N/A"` unless `coder == "Dual coded"`, which strictly requires independent coding without access to the primary coder's or LLM's values prior to comparison.
- **Pre-Registered Governance:** All schema refinements and threshold decisions (`n ≥ 3` templates, License variable removal rationale, `explode()` handling) are timestamped in [`log/decision_log.md`](log/decision_log.md).

---

## System Architecture

```mermaid
flowchart LR
  Sources["Threat-Intel Sources & JSON Datasets (data/, schemas/)"] --> Django["Django 6.1 Web Workbench (src/myproject/, :8000)"]
  Django --> SQLite["SQLite Store (db.sqlite3 / django_data volume)"]
  Django <-->|"HTTP JSON Bridge (LLM_API_URL)"| FastAPI["FastAPI LLM Microservice (src/llm-api/, :5000)"]
  FastAPI <-->|"Instructor + LiteLLM"| Ollama["Ollama Local Runner (:11434, e.g. qwen3.5:9b) or Cloud LLM"]
  Sources --> Freeze["freeze_dataset.py"]
  Freeze --> FrozenCSV["Read-Only Frozen CSV (data/dataset_v1_FROZEN.csv, 0o444)"]
  FrozenCSV --> Analysis["canonical_analysis.py"]
  Analysis --> Outputs["Outputs, Figures & Sheets (analysis/outputs/, figures/, templates/, writing/)"]
  Django --> Analysis
```

- **`src/myproject/` (Django 6.1+):** Modular domain views (`myapp/views/`), cohesive services (`myapp/services/`), RBAC engine (`myapp/roles.py`), centralized constants (`myapp/constants.py`), SQLite persistence, and bilingual (`en` / `es`) UI.
- **`src/llm-api/` (FastAPI + Instructor + LiteLLM):** Stateless HTTP microservice performing 2-phase structured campaign coding, 17-variable report coding, URL scraping/SHA-256 hashing, schema normalization, and row/dataset agreement computation.
- **`analysis/`:** Reproducible CLI and workbench-callable pipeline (`freeze_dataset.py`, `canonical_analysis.py`) enforcing V2.1 scope integrity and producing CSV, JSON, Markdown, and SVG outputs.
- **`schemas/`:** Canonical JSON templates for campaigns, reports, source metadata, and exclusion logs.
- **`templates/` & `writing/`:** Six defensive canonical template sheets (`T1`–`T6`) and the Week 11 empirical analysis draft.

---

## Web Workbench Features & Role-Based Access Control (RBAC)

### Core Capabilities

- **Verified Catalogs (`/campaigns/`, `/reports/`, `/excluded_campaigns/`):** Full CRUD (role-gated), search, multi-facet filtering, pagination, record-level lock indicators, and an interactive Coding Scheme V2.1 cheatsheet.
- **LLM Candidate Queue (`/llm-candidates/`):** Submit URLs or raw report text to the FastAPI service, inspect Gate #1–#3 decisions and proposed 28/17/8-field JSON payloads, and promote verified candidates into the main datasets or reject them.
- **Blind Secondary Coding (`/secondary-coding/`) & Agreement Engine (`/agreement/`):** Manage `DoubleCodingSet` cohorts (`in_progress` → `secondary_locked` → `judge_review` → `complete`), execute blind independent secondary coding, inspect field-by-field normalized/exact diffs (`/agreement/diff/...`), compute row percentage agreement and Cohen's κ, record Judge adjudication comments (`CodingComment`), and track every action in an immutable `CodingAuditLog`.
- **Multi-Format Dataset Exports (`/datasets/export-unified/` & `/datasets/export/`):** Bundle Campaigns, Reports, and Exclusion Log into a single downloadable artifact across **8 formats**: `XLSX` (multi-sheet workbook), `CSV` (unified UTF-8 BOM), `JSON`, `TSV`, `JSONL` (NDJSON), `XML`, `YAML`, and `Markdown`.
- **Interactive Canonical Templates & Visual Atlas:** Browse `T1`–`T6` sheets (`/canonical-templates/<id>/`), inspect outlier singletons/pairs (`/canonical-analysis/outliers/`), view SVGs, download analysis CSVs/JSONs, or trigger `canonical_analysis.py` from the dashboard.
- **Bilingual UI & Admin Operations Console:** English/Spanish switching via Django `i18n`, participant/role management (`/participants/`), LLM health monitor (`/llm-service-status/`), and an allowlisted Admin Console (`/console/` supporting `check`, `showmigrations`, `create_roles`, and `import_atlas_data --if-empty`).

### RBAC Permissions Matrix

Roles are defined in [`src/myproject/myapp/roles.py`](src/myproject/myapp/roles.py) and synchronized via `python manage.py create_roles` (or automatically on `migrate`):

| Capability | `Admin` | `Primary coder` | `Secondary coder` | `Judge` | `Guest / Anonymous` |
| --- | :---: | :---: | :---: | :---: | :---: |
| View verified catalogs & export individual datasets | Yes | Yes | Blind-locked while sets incomplete | Yes | Yes |
| Export unified multi-format bundles (8 formats) | Yes | Yes | No | No | No |
| Create, edit, or delete verified catalog records | Yes | Yes | No | No | No |
| Log exclusions (`ExcludedCampaign`) | Yes | Yes | Yes | No | No |
| Submit & verify LLM candidates / use LLM API | Yes | Yes | No | No | No |
| Import main datasets (`data/dataset/`) | Yes | Yes | Yes | Yes | No |
| Import external datasets & run canonical analysis | Yes | Yes | No | No | No |
| Manage `DoubleCodingSet` cohorts & resolve agreement | Yes | Yes | No | No | No |
| Submit blind secondary codings | Yes | No (primary role) | Yes | No | No |
| Add/edit/delete adjudication comments (`CodingComment`) | Yes | Add/View | Add/View | Yes | No |
| Unlock locked secondary/dual-coded records & reopen sets | Yes | No | No | No | No |
| Manage users, view LLM status, access Admin Console | Yes | No | No | No | No |

> [!IMPORTANT]
> **Blind-Mode Protection:** While a `Secondary coder` has any incomplete `DoubleCodingSet` or unlocked double-coding assignment (`secondary_has_incomplete_sets`), catalog views (`campaigns`, `reports`, `excluded_campaigns`) and primary coding values are automatically locked to uphold Decision Rule #12 independence.

---

## LLM Coding Microservice API (`src/llm-api`)

Interactive OpenAPI documentation is available at `/docs` (Swagger UI) and `/redoc` when the service is running on port `5000`. See also [`src/llm-api/README.md`](src/llm-api/README.md).

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/health` | Service status, active LLM model, sampling settings, RAM/VRAM parameters, and schema references |
| `GET` | `/api/v1/schemas` | Canonical JSON templates from `schemas/` and frozen V2.1 taxonomies |
| `GET` | `/docs` | Interactive Swagger UI documentation |
| `GET` | `/redoc` | ReDoc OpenAPI reference |
| `POST` | `/api/v1/campaigns/evaluate-gates` | Stage 1 Gate #1–#3 eligibility evaluation & Target identification (returns `ExclusionLogRecord` if excluded) |
| `POST` | `/api/v1/campaigns/code` | 2-phase Campaign coding (Gates #1–#3 → all `28` variables in `campaign-schema.json` format) |
| `POST` | `/api/v1/reports/code` | Aggregate Report coding (`17` variables across 4 logical phases) |
| `POST` | `/api/v1/sources/metadata` | URL fetch, Markdown/HTML extraction, `metadata-schema.json` normalization, and SHA-256 hashing |
| `POST` | `/api/v1/agreement/row` | Row-level percentage agreement (`0%`–`100%`) between two independent codings |
| `POST` | `/api/v1/agreement/dataset` | Dataset-level Cohen's κ and percentage agreement across dual-coded campaigns |
| `POST` | `/api/v1/validate` | Validate and normalize a Campaign, Report, or Exclusion Log JSON payload against V2.1 rules |

---

## Repository Structure

```text
OSP-CAMPAIGN-ATLAS/
├── analysis/                      # Reproducible dataset freeze & Week 11 canonical template scripts
│   ├── outputs/                   # Generated CSV, JSON, and Markdown analytical summaries
│   ├── canonical_analysis.py      # 5-variable signature homologation, T1–T6 clustering, RQ1/RQ2 & SVGs
│   └── freeze_dataset.py          # V2.1 gate validation & read-only CSV snapshot generator
├── data/                          # Curated corpus, backups, interim codings, and raw metadata
│   ├── backups/                   # Pre-dual-coded JSON snapshots (2026-11-26)
│   ├── dataset/                   # Active JSON datasets (campaigns, reports, exclusion-log)
│   ├── interim/                   # Human-coded per-case JSONs and working datasets
│   ├── processed/                 # Processed output folders
│   ├── raw/                       # Source metadata JSONs and source registries (PDFs gitignored)
│   └── dataset_v1_FROZEN.csv      # Immutable (0o444) N=69 frozen dataset snapshot
├── docs/                          # Methodological specifications, protocol & results
│   ├── dry-run-agreement/         # Dry-run human verification JSON files (campaigns & reports)
│   ├── dual-coded/                # Independent JFBV & SBS Excel coding worksheets
│   ├── image/                     # PRISMA flow PNG reference
│   ├── legacy/                    # Superseded V1 pilot codes, scope memo, search & registered protocol
│   ├── AGREEMENT RESULTS.md       # Inter-rater comparison & Cohen's κ analysis
│   ├── CODING ORDER V1.0.md       # Logical phase-by-phase variable ordering
│   ├── DATASET SCHEMA V2.1 - OSP CAMPAIGN ATLAS.md
│   ├── DOCS CHECKLIST.md
│   ├── FREEZE CODING SCHEME V2.1 - OSP CAMPAIGN ATLAS.md
│   ├── FROZEN DATASET V1 - OSP CAMPAIGN ATLAS.md
│   ├── P01_BEC_Campaign_Atlas_Student_Guide.pdf
│   ├── REPORT SET.md              # Initial screened URL corpus & citations
│   └── SCHEMA DOCS V1.0.md
├── figures/                       # Publication-ready SVG figures (fig0–fig3)
├── log/
│   └── decision_log.md            # Pre-registered methodological & threshold decisions
├── schemas/                       # Canonical JSON schema templates (campaigns, reports, metadata)
├── scripts/                       # Helper script workspace
├── src/
│   ├── llm-api/                   # FastAPI + Instructor + LiteLLM coding & agreement microservice
│   └── myproject/                 # Django 6.1+ web workbench (myproject/ + myapp/)
├── templates/                     # Defensive canonical template sheets (T1–T6) & README
├── tests/                         # FastAPI LLM API unit test suite (test_llm_api.py)
├── writing/                       # Week 11 canonical patterns draft report
├── .dockerignore
├── .env.example                   # Complete environment configuration template
├── .gitignore
├── .python-version                # Python 3.14.7
├── Dockerfile                     # Multi-purpose uv-based container image
├── docker-compose.yml             # Profiled orchestration: `web` (:8000) and `llm` (:5000 + :11434)
├── pyproject.toml                 # Project metadata & PEP 621 dependencies
├── README.md
└── uv.lock                        # Locked dependency graph
```

---

## Getting Started (Local & Docker Compose)

### Prerequisites

- **Python `>= 3.14.7`** (pinned in [`.python-version`](.python-version))
- **[`uv`](https://docs.astral.sh/uv/)** package and environment manager
- **Optional (Docker deployment):** Docker & Docker Compose (plus NVIDIA Container Toolkit if running GPU-accelerated Ollama)
- **Optional (LLM coding):** Local [Ollama](https://ollama.com/) instance (default model `ollama/qwen3.5:9b`) or any LiteLLM-supported API provider key

### Option A — Local Setup with `uv`

1. **Clone the repository and create your `.env` file:**

   ```bash
   git clone https://github.com/TulKasTer/OSP-CAMPAIGN-ATLAS.git
   cd OSP-CAMPAIGN-ATLAS
   cp .env.example .env
   ```

   On Windows PowerShell:

   ```powershell
   Copy-Item .env.example .env
   ```

2. **Install dependencies and initialize the Django database:**

   ```bash
   uv sync
   uv run python src/myproject/manage.py migrate
   uv run python src/myproject/manage.py create_roles
   uv run python src/myproject/manage.py import_atlas_data --if-empty
   uv run python src/myproject/manage.py createsuperuser
   ```

   > [!TIP]
   > `migrate` automatically runs `post_migrate` hooks that create application roles and import initial datasets when `ATLAS_AUTO_IMPORT_ON_STARTUP=true`. Running `create_roles` and `import_atlas_data --if-empty` explicitly ensures idempotent setup in any environment.

3. **Start the Django Web Workbench (`http://localhost:8000`):**

   ```bash
   uv run python src/myproject/manage.py runserver
   ```

4. *(Optional)* **Start the FastAPI LLM Coding Microservice (`http://localhost:5000`):**

   In a second terminal (with Ollama running locally on `:11434` or a cloud provider configured in `.env`):

   ```bash
   uv run uvicorn app.main:app --app-dir src/llm-api --host 0.0.0.0 --port 5000
   ```

### Option B — Docker Compose Profiles

[`docker-compose.yml`](docker-compose.yml) defines two profiles (`web` and `llm`) backed by [`Dockerfile`](Dockerfile):

1. **Prepare environment configuration:**

   ```bash
   cp .env.example .env
   ```

2. **Start the Web Workbench only (`web` profile):**

   ```bash
   docker compose --profile web up -d --build
   ```

   The container automatically runs `migrate`, executes `import_atlas_data --if-empty`, persists SQLite in the `django_data` volume, and serves Django on `http://localhost:8000`.

3. **Start the LLM Stack (`llm` profile — Ollama + FastAPI):**

   ```bash
   docker compose --profile llm up -d --build
   docker exec -it OSP-CAMPAIGN-ATLAS_OLLAMA ollama pull qwen3.5:9b
   ```

   > [!NOTE]
   > The `ollama` service in `docker-compose.yml` configures `gpus: all` and memory limits via `.env`. Inside Compose, `web` reaches `llm_api` at `http://llm_api:5000`, and `llm_api` reaches Ollama at `http://ollama:11434`.

4. **Start both stacks together and create an admin user:**

   ```bash
   docker compose --profile web --profile llm up -d --build
   docker exec -it OSP-CAMPAIGN-ATLAS_WEB python manage.py createsuperuser
   ```

---

## Environment Configuration

All runtime settings are centralized in `.env` (see [`.env.example`](.env.example)):

| Group | Key Variables | Purpose & Defaults |
| --- | --- | --- |
| **Django Web Core** | `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_TRUSTED_ORIGINS`, `DJANGO_TIME_ZONE`, `DJANGO_DB_PATH` | Core security, host/CSRF allowlists, timezone (`UTC`), and optional explicit SQLite path (defaults locally to `src/myproject/db.sqlite3`). |
| **Atlas Tuning & Paths** | `ATLAS_AUTO_IMPORT_ON_STARTUP`, `ATLAS_DEFAULT_PAGE_SIZE`, `ATLAS_MAX_PAGE_SIZE`, `ATLAS_TEMPLATE_THRESHOLD`, `ATLAS_DATA_DIR`, `ATLAS_FROZEN_CSV_PATH`, `ATLAS_SOURCE_MAX_CHARS`, `ATLAS_SOURCE_FETCH_TIMEOUT` | Startup auto-seeding (`true`), pagination (`15` / `100`), canonical template threshold (`3`), source fetch limits (`24000` chars / `20s`), and custom data paths. |
| **Django ↔ LLM Bridge** | `LLM_API_URL`, `LLM_STATUS_TIMEOUT` | Bridge URL (`http://localhost:5000` locally; `http://llm_api:5000` in Docker) and health probe timeout (`2.5s`). |
| **FastAPI LLM Service** | `LLM_API_HOST`, `LLM_API_PORT`, `LLM_MODEL`, `LLM_API_KEY`, `LLM_API_BASE`, `LLM_LOCAL_API_BASE`, `LLM_TEMPERATURE`, `LLM_GATES_TEMPERATURE`, `LLM_CODING_TEMPERATURE`, `LLM_MAX_TOKENS`, `LLM_SEED`, `LLM_TIMEOUT_SECONDS`, `LLM_MAX_RETRIES` | Model selection (`ollama/qwen3.5:9b`), provider endpoints, deterministic sampling (`0.0` temperature, seed `42`, `4096` max tokens), and retry policy. |
| **Ollama Hardware & Container** | `LLM_NUM_CTX`, `LLM_NUM_GPU`, `LLM_LOW_VRAM`, `OLLAMA_MEM_LIMIT`, `OLLAMA_KV_CACHE_TYPE`, `OLLAMA_FLASH_ATTENTION` | Context window (`16384`), GPU offloading (`-1` all layers), quantized KV cache (`q8_0`), Flash Attention (`1`), and container memory limits (`16g`). |

> [!WARNING]
> Never commit `.env` or `secrets/` to version control (both are gitignored). For any non-local deployment, replace `DJANGO_SECRET_KEY` with a strong random secret and set `DJANGO_DEBUG=false`.

---

## Reproducible Analysis Pipeline

The Week 11 empirical pipeline operates strictly deterministically from the JSON datasets to the read-only frozen CSV and downstream deliverables:

1. **Freeze the In-Scope Dataset (`analysis/freeze_dataset.py`):**

   Validates all `69` campaigns against `exclusion-log.json` (`0` ID overlap, `campaign_specificity == "Single campaign"`, valid `case_source_type`), writes pipe-delimited multi-value columns to `data/dataset_v1_FROZEN.csv`, sets file permissions to `0o444` (read-only), and prints the SHA-256 digest:

   ```bash
   uv run python analysis/freeze_dataset.py
   # Optional flags:
   #   --force               Regenerate data/dataset_v1_FROZEN.csv even if it exists
   #   --frozen-csv PATH     Write to a custom CSV path
   ```

2. **Run Canonical Template & RQ1/RQ2 Analysis (`analysis/canonical_analysis.py`):**

   Reads `data/dataset_v1_FROZEN.csv` in read-only mode, applies `explode_multivalue()` to `tactics` and `persuasion_principles`, computes the 5-variable raw and homologated behavioral signatures, clusters templates at `n ≥ 3` (`T1`–`T6`), and regenerates all artifacts in `analysis/outputs/` and `figures/`:

   ```bash
   uv run python analysis/canonical_analysis.py
   # Optional flags:
   #   --threshold N         Minimum cluster size for canonical templates (default: 3 / ATLAS_TEMPLATE_THRESHOLD)
   #   --frozen-csv PATH     Custom input frozen CSV path
   #   --outputs-dir DIR     Output directory for CSV/JSON/MD tables (default: analysis/outputs)
   #   --figures-dir DIR     Output directory for SVG figures (default: figures)
   ```

### Generated Analytical Artifacts

| Output File | Description |
| --- | --- |
| [`analysis/outputs/basic_counts.csv`](analysis/outputs/basic_counts.csv) | Univariate frequency counts (`n / 69` and `%`) across single-value variables |
| [`analysis/outputs/multivalue_counts.csv`](analysis/outputs/multivalue_counts.csv) | Exploded `tactics` and `persuasion_principles` prevalence (`N = 69`) |
| [`analysis/outputs/rq1_persuasion_by_classification.csv`](analysis/outputs/rq1_persuasion_by_classification.csv) | RQ1 cross-tabulation of persuasion principles across Pure BEC, Pure Spear Phishing, and Hybrid |
| [`analysis/outputs/rq2_tactic_combinations.csv`](analysis/outputs/rq2_tactic_combinations.csv) | RQ2 tactic co-occurrence pairs, triples, and per-campaign tactic density |
| [`analysis/outputs/signature_frequencies_raw.csv`](analysis/outputs/signature_frequencies_raw.csv) | Unhomologated 5-variable signature frequencies (`69` unique strings) |
| [`analysis/outputs/signature_frequencies_homologated.csv`](analysis/outputs/signature_frequencies_homologated.csv) | Homologated 5-variable signatures (`40` unique signatures) |
| [`analysis/outputs/campaigns_with_signatures.csv`](analysis/outputs/campaigns_with_signatures.csv) | Full `69`-campaign table annotated with template IDs (`T1`–`T6` or `OUTLIER`) |
| [`analysis/outputs/outliers_non_template_campaigns.csv`](analysis/outputs/outliers_non_template_campaigns.csv) | Audit table of the `39` non-template campaigns (`5` `n = 2` pairs + `29` singletons) |
| [`analysis/outputs/01_basic_counts_summary.md`](analysis/outputs/01_basic_counts_summary.md) | Formatted univariate and multi-value descriptive summary |
| [`analysis/outputs/02_signatures_and_grouping.md`](analysis/outputs/02_signatures_and_grouping.md) | Canonical signature clustering and outlier breakdown |
| [`analysis/outputs/week11_summary.json`](analysis/outputs/week11_summary.json) | Machine-readable aggregate snapshot consumed by the Django workbench |

---

## Testing & Verification

Run Django checks, the Django workbench test suite, the FastAPI LLM API test suite, and the reproducible analysis scripts:

```bash
# Django system check & workbench tests (34 tests: models, RBAC, blind-mode guards, views, agreement, exports)
uv run python src/myproject/manage.py check
uv run python src/myproject/manage.py test myapp

# FastAPI LLM API unit tests (4 tests: 2-phase gate/coding workflow, validation, row & dataset Cohen's kappa)
uv run python -m unittest discover -s tests -p "test_*.py" -v

# Reproducible dataset integrity & canonical analysis verification
uv run python analysis/freeze_dataset.py
uv run python analysis/canonical_analysis.py
```

---

## Documentation Index

| Document | Purpose |
| --- | --- |
| [`docs/FREEZE CODING SCHEME V2.1 - OSP CAMPAIGN ATLAS.md`](docs/FREEZE%20CODING%20SCHEME%20V2.1%20-%20OSP%20CAMPAIGN%20ATLAS.md) | Normative variable definitions, scope boundaries, exclusion rules, persuasion & tactic taxonomies |
| [`docs/DATASET SCHEMA V2.1 - OSP CAMPAIGN ATLAS.md`](docs/DATASET%20SCHEMA%20V2.1%20-%20OSP%20CAMPAIGN%20ATLAS.md) | Field types, allowed values, mandatory flags, and JSON structures |
| [`docs/CODING ORDER V1.0.md`](docs/CODING%20ORDER%20V1.0.md) | Logical 8-phase (Campaign) and 4-phase (Report) coding sequence |
| [`docs/SCHEMA DOCS V1.0.md`](docs/SCHEMA%20DOCS%20V1.0.md) | Directory and structural specification for all `schemas/` JSON templates |
| [`docs/FROZEN DATASET V1 - OSP CAMPAIGN ATLAS.md`](docs/FROZEN%20DATASET%20V1%20-%20OSP%20CAMPAIGN%20ATLAS.md) | Frozen dataset provenance summary and PRISMA acquisition overview |
| [`docs/AGREEMENT RESULTS.md`](docs/AGREEMENT%20RESULTS.md) | Inter-rater comparison (`JFBV` vs. `SBS`), semantic review, and Cohen's κ results |
| [`docs/REPORT SET.md`](docs/REPORT%20SET.md) | Initial screened URL set and bibliographic references |
| [`docs/DOCS CHECKLIST.md`](docs/DOCS%20CHECKLIST.md) | Research deliverable completion checklist |
| [`log/decision_log.md`](log/decision_log.md) | Timestamped pre-registered protocol & analytical decisions |
| [`templates/README.md`](templates/README.md) | Index of defensive canonical template sheets (`T1`–`T6`) |
| [`writing/week11_canonical_patterns_draft.md`](writing/week11_canonical_patterns_draft.md) | Week 11 empirical findings and defensive implications report |
| [`src/llm-api/README.md`](src/llm-api/README.md) | Dedicated quick reference for the FastAPI LLM microservice |
| [`docs/legacy/`](docs/legacy/) | Archived V1 pilot codes, scope memo, search protocol, and legacy registered protocol |

---

## Ethical & Defensive Scope, Licensing, Contributors & Citation

### Defensive Research Ethics

All canonical templates (`T1`–`T6`) and analytical deliverables adhere strictly to defensive abstraction principles ([`templates/README.md`](templates/README.md)):

- **No PII or Live Indicators:** Template sheets exclude real victim names, target company names, real domains, financial amounts, and actionable threat indicators.
- **No Actionable Lure Scripts:** No copy-paste phishing emails or social-engineering message drafts are published; every artifact documents abstract behavioral sequences, psychological mechanisms, and verifiable enterprise detection/mitigation controls.

### Source Attribution & Fair Use

The coded records synthesize publicly available threat-intelligence disclosures and government advisories (including Microsoft Threat Intelligence, Proofpoint, Mandiant, Abnormal, Cofense, FBI IC3, and APWG). All rights to the original source publications remain with their respective publishers and are cited for academic research and fair-use analysis. Raw source PDFs under `data/raw/**/*.pdf` are excluded from version control via `.gitignore`.

### Repository License

No standalone `LICENSE` file is currently included in the repository. Unless an explicit open-source license file is added by the repository owner, all original code, schemas, and documentation are reserved for academic and research review.

### Contributors

- **TulKasTer (`JFBV`)** — Project author, architecture & workbench engineering, primary corpus coding ([`pyproject.toml`](pyproject.toml))
- **Secondary Coder (`SBS` / `SSGV`)** — Independent secondary coding for inter-rater reliability ([`docs/AGREEMENT RESULTS.md`](docs/AGREEMENT%20RESULTS.md), [`docs/legacy/REGISTERED PROTOCOL - Legacy.md`](docs/legacy/REGISTERED%20PROTOCOL%20-%20Legacy.md))

### Citation

```bibtex
@misc{osp_campaign_atlas_2026,
  author       = {TulKasTer},
  title        = {OSP Campaign Atlas: Organizational Spear Phishing Campaign Corpus, Coding Workbench, and Canonical Template Analysis},
  year         = {2026},
  howpublished = {\url{https://github.com/TulKasTer/OSP-CAMPAIGN-ATLAS}},
  note         = {Coding Scheme V2.1; Frozen Dataset V1 (N = 69)}
}
```
