# 🇮🇳 Saral Niti
### Government Schemes Discovery Platform

**Bridging the gap between citizens and government welfare schemes through a fast, transparent, and voice-enabled discovery platform.**

[![Run Tests](https://github.com/somyamaheshwari2612/Saral-Niti/actions/workflows/test.yml/badge.svg)](https://github.com/somyamaheshwari2612/Saral-Niti/actions/workflows/test.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=for-the-badge)](LICENSE)

[![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Flask-000000?style=flat-square&logo=flask&logoColor=white)](https://flask.palletsprojects.com/)
[![SQLite](https://img.shields.io/badge/SQLite-003B57?style=flat-square&logo=sqlite&logoColor=white)](https://www.sqlite.org/)
[![Vercel](https://img.shields.io/badge/Vercel-000000?style=flat-square&logo=vercel&logoColor=white)](https://vercel.com/)
[![Render](https://img.shields.io/badge/Render-46E3B7?style=flat-square&logo=render&logoColor=white)](https://render.com/)
[![Gemini](https://img.shields.io/badge/Google%20Gemini-4285F4?style=flat-square&logo=google&logoColor=white)](https://aistudio.google.com/)

Built with ❤️ by a team of 4 - GLA University, Mathura

---

## 📑 Table of Contents

- [About the Project](#-about-the-project)
- [Key Features](#-key-features)
- [Data Sources & Attribution](#-data-sources--attribution)
- [Tech Stack](#️-tech-stack)
- [Architecture & Deployment](#-architecture--deployment)
- [Project Structure](#-project-structure)
- [API Endpoints](#-api-endpoints)
- [Getting Started Locally](#-getting-started-locally)
- [Testing](#-testing)
- [Roadmap](#-roadmap)
- [License](#-license)

---

## 📖 About the Project

India provides thousands of central and state government welfare schemes - yet millions of eligible citizens miss out on critical benefits because official portals can be fragmented and complex to navigate.

**Saral Niti** (Hindi for *"Simple Policy"*) solves this challenge by providing:
- A searchable database of **4,808 active catalogued schemes** (deduplicated from 4,847; 2,930 text fields cleaned) across all 28 States & 8 Union Territories
- An above-the-fold **State/UT & Multi-Dimensional Filter Engine** spanning demographics, geography, socio-economic standing, education, trades, benefit types, and small businesses
- A **Multilingual Voice-Enabled Chatbot** with a **12-language reply picker**, safe Markdown rendering, garbage/off-topic guards, BM25 SQLite FTS5 grounding, and a bounded TTL response cache
- An **8-Language Site UI Selector** (`English`, `हिन्दी`, `मराठी`, `বাংলা`, `தமிழ்`, `తెలుగు`, `ગુજરાતી`, `ಕನ್ನಡ`) with spoken Hindustani & plain-English copy
- A standalone **Citizen Passbook Drawer** with card bookmarks and auto-deduplicated document checklists (plus the multi-member Family Welfare Passbook)
- A rules-first **Check If You Qualify** calculator with strict ration-card & reserved-category exclusions and 24-card pagination
- A **Scam Checker** combining instant (`<5ms`) deterministic URL/SMS rules with Google Gemini fallback

---

## ✨ Key Features

| Feature | Description |
|---|---|
| 🔍 **High-Speed Scheme Explorer** | Sub-millisecond keyword search (SQLite FTS5) with seamless 24-batch infinite scrolling (auto-loads at 18th scheme, re-arms on language switch) |
| 🎛️ **State & Multi-Dimensional Filters** | Visible all-India (28 States + 8 UTs) dropdown plus 6-card drawer filtering age, social categories, vulnerabilities, ration card, education, and trades |
| 🌐 **8-Language UI & Plain Copy** | Site selector for EN, HI, MR, BN, TA, TE, GU, KN with spoken Hindustani & plain-English copy and 27 pre-translated Page-1 Hindi flagship cards |
| 🎙️ **Multilingual Voice Chatbot** | 12-language reply picker, safe Markdown renderer, scroll-to-top-of-reply, Indic-aware TTS, garbage/off-topic guards, BM25 FTS5 RAG & **Upstash Redis cross-instance 15-min TTL cache** (L1 in-memory fallback) |
| 🎯 **Check If You Qualify Calculator** | Multi-factor questionnaire with strict ration-card & reserved-category exclusions, transparent reasons, and 24-card pagination |
| 🛡️ **Last-Mile Pre-Flight Audit** | Proactive diagnostic engine preventing departmental failure traps (Aadhaar-NPCI bank mapping, passbook spelling discrepancies, expired certificates, statutory tax exclusions) |
| 🛡️ **Scam & Fake Scheme Checker** | Instant (`<5ms`) deterministic URL (exact TLD validation) & SMS/WhatsApp hoax rules plus Gemini (`gemini-3.5-flash-lite`) fallback for ambiguous inputs |
| 🎙️ **Voice-First Vernacular STT** | 3-tier cascading Speech-to-Text (`whisper-large-v3-turbo` → `whisper-large-v3` → Web Speech API) with individual **9 RPM / 100 RPD** guards per Groq model & anti-hallucination query normalizer |
| 📑 **Citizen Passbook & Family Vault** | Standalone slide-over **Passbook** drawer (bookmark schemes on cards, consolidated printable document checklist) plus multi-member **Family Welfare Passbook** |
| 📲 **PWA Offline Mode & Service Worker** | Installable mobile web app (`manifest.json` & `sw.js v2.6`), network-first with offline cache fallback, 12 embedded starter schemes & `localStorage` cache (up to 350 schemes) |
| 🌙 **Theme & Accessibility** | Dark mode with persistent session state and zero flash of unstyled content (FOUC) |
| 🚀 **All-in-One Vercel Deployment** | Static frontend + Flask Python serverless API (`/api/index.py`) on a single Vercel domain with read-only SQLite FTS5 & Upstash Redis rate limiting (Render blueprint still included as legacy option) |

---

## 🏛️ Data Sources & Attribution

Saral Niti consolidates all civic and governmental datasets into a unified directory (`data/`), attributing all official authorities, civic researchers, and open data contributors:

### 1. Official Platform & System of Record
* **[myScheme Portal (myscheme.gov.in)](https://www.myscheme.gov.in/)**: The national citizen welfare discovery platform developed by the **National e-Governance Division (NeGD)**, **Digital India Corporation (DIC)**, and the **Ministry of Electronics and Information Technology (MeitY)**, Government of India.
* **[data.gov.in (Open Government Data)](https://www.data.gov.in/)**: Supplementary datasets and APIs aligned with the **Government Open Data License – India (GODL-India)**.

### 2. Verified Datasets & Retrieval Corpora (`data/`)
* **[Indian Government Schemes Data – July 2026](https://www.kaggle.com/datasets/ojaashampiholi/indian-government-schemes-data)** (`data/structured.csv`):
  * **Curator**: Ojaas Hampiholi (Kaggle)
  * **Scope**: 3,534 schemes (488 central, 3,046 state/UT) with 19 structured columns including section-wise eligibility, benefits, application process, documents, references, and FAQs. Current as of July 27, 2026.
* **[BharatSchemes v1](https://huggingface.co/datasets/Banothuarpitha/bharatschemes-v1)** (`data/train.jsonl`):
  * **Curator**: Banothu Arpitha (Hugging Face)
  * **Scope**: 2,029 persona-driven, instruction-following citizen Q&A pairs used for few-shot prompt tuning, vernacular conversational evaluation, and RAG answer quality benchmarks.
* **[MyScheme Welfare Schemes & FAQs](https://www.kaggle.com/datasets/elchemist/myscheme-india-govt-welfare-schemes)** (`data/schemes.csv` & `data/schemes_faqs.csv`):
  * **Curator**: Elchemist (Kaggle)
  * **Scope**: 4,670 central and state welfare schemes plus 51,435 official FAQ question-answer pairs for deep question-to-scheme retrieval.
* **[gov-myscheme-dataset](https://github.com/Aryan-Pardeshi/gov-myscheme-dataset)** (`data/gov_myscheme_data.csv`):
  * **Curator**: Aryan Pardeshi (GitHub)
  * **Scope**: Cleaned dataset of 2,066 schemes used for cross-dataset schema reconciliation and URL verification.
* **Canonical Production Seed** (`data/schemes.json`):
  * Deduplicated, normalized master dataset of **4,847 verified schemes** powering the local SQLite + FTS5 database engine.

### 3. Legal Compliance & Terms of Use
* In strict adherence with [myScheme's Terms of Use](https://www.myscheme.gov.in/terms-of-use), Saral Niti does not employ automated recurring scrapers or unauthorized crawling. All data is managed through verified open snapshots, attributed to official sources, and accompanied by direct official `.gov.in` / `.nic.in` application links.
* *Saral Niti is an independent civic-tech portal for informational discovery. It does not collect sensitive citizen Aadhaar information, charge fees, or claim guaranteed eligibility approvals.*

---

## 🛠️ Tech Stack

* **Frontend**: HTML5, Modular CSS3, Vanilla JavaScript (ES6+), Web Speech API (`SpeechRecognition` & `speechSynthesis`)
* **Backend**: Python 3.11+, Flask, Flask-CORS, Requests, PDFPlumber (Gunicorn optional for Render)
* **Database & Search**: SQLite3 with FTS5 Full-Text Search (17.2 MB, opened read-only `?mode=ro` on Vercel, sub-millisecond queries)
* **Rate Limiting**: Upstash Redis REST API (free tier: 500k commands/mo, global RPM/RPD across serverless instances) with local SQLite fallback for dev & unit tests
* **AI & Grounding**: Google Gemini REST API (`gemini-3.5-flash-lite` with automatic `gemini-3.1-flash-lite` fallback on `429`/`503`; **13 RPM / 500 RPD**) + Groq Whisper STT (individual **9 RPM / 100 RPD** per model; Cloudflare Workers AI noted as backup)
* **Hosting**: **Vercel** all-in-one (`vercel.json` + `api/index.py` + `frontend/`) - <1s cold starts, zero CORS split. Legacy Render config (`render.yaml`) remains in repo.

---

## 🌐 Architecture & Deployment

Saral Niti runs **all-in-one on Vercel** so the static frontend and Flask `/api/*` endpoints share one domain (zero CORS setup and <1s cold starts instead of Render's ~50s sleep):

```
+----------------------------------------------------------------------+
|                          VERCEL (Single Domain)                      |
|  - /           -> Static frontend/ (HTML, CSS, JS, PWA sw.js)        |
|  - /api/*      -> api/index.py (Flask WSGI Python Serverless)        |
|  - Search DB   -> /tmp/schemes.db (auto-seeded from data/schemes.json) |
|  - Rate Limits -> Upstash Redis REST API (global RPM / RPD caps)     |
+----------------------------------------------------------------------+
```

### Deploy All-in-One on Vercel (Recommended)
1. Import the repository into Vercel with **Root Directory = `.` (repo root)** so `vercel.json`, `api/index.py`, `backend/`, `frontend/`, and `data/schemes.json` are all included.
2. Create a free Redis database at **[Upstash Console](https://console.upstash.com/)** (no credit card required; 500k commands/mo free).
3. Add these **Environment Variables** in **Vercel → Project Settings → Environment Variables**:
   * `GEMINI_API_KEY`: Primary Google Gemini API key
   * `GEMINI_API_KEY_SP`: *(Optional)* Secondary Gemini key for Household Synthesis (if omitted, shares `GEMINI_API_KEY`'s 13 RPM / 500 RPD bucket)
   * `GEMINI_MODEL`: `gemini-3.5-flash-lite` *(auto-falls back to `gemini-3.1-flash-lite` on `429`/`503`)*
   * `GROQ_API_KEY`: Groq API key for Whisper STT *(individual 9 RPM / 100 RPD per model)*
   * `UPSTASH_REDIS_REST_URL`: Your Upstash Redis REST URL
   * `UPSTASH_REDIS_REST_TOKEN`: Your Upstash Redis REST token
4. Deploy! Vercel serves `frontend/` via its global edge CDN and routes `/api/*` to `api/index.py`.

> **Rate-Limit Edge Case:** If Upstash Redis is ever unreachable or exhausted, `acquire_rate_limit_slot()` **fails closed** cleanly so Gemini/Groq remain protected and the app falls back to its offline rulebook chatbot & browser Web Speech API. If Upstash env vars are omitted on Vercel, rate limits fall back to per-instance `/tmp/saral_niti_rate_limits.db`.

### Legacy Option: Render Backend (`render.yaml`)
The existing `render.yaml` Blueprint is kept if you ever prefer a persistent server. Set Root Directory to **`backend`** and configure the same env vars above (Upstash Redis is optional on a single-instance Render server).

---

## 📁 Project Structure

```
Saral-Niti/
├── .github/
│   └── workflows/
│       └── test.yml           # GitHub Actions CI automated testing
├── backend/
│   ├── data/
│   │   ├── schemes.json       # Canonical dataset (4,847 verified schemes)
│   │   └── schemes.db         # Local SQLite + FTS5 search index (auto-generated)
│   ├── routes/
│   │   ├── chatbot.py         # Vernacular NLU, Speech RAG & Gemini synthesizer
│   │   ├── detector.py        # Fraud & scam detector (Gemini 3.5 Flash Lite)
│   │   ├── filter.py          # Multi-dimensional 6-category filtering engine
│   │   ├── recommend.py       # Deterministic rules-first eligibility & Household Matrix engine
│   │   ├── pre_audit.py       # Last-mile pre-flight diagnostic checklist & traps
│   │   ├── voice.py           # 3-tier cascading Whisper STT & query normalizer
│   │   └── schemes.py         # Scheme lookup and search endpoints
│   ├── scripts/
│   │   ├── audit_and_clean_dataset.py # Full-dataset dedup, pipe/entity cleanup & jargon audit
│   │   ├── build_frontend.py  # Synchronizes standalone frontend distribution
│   │   ├── hygiene_batch_b.py # Idempotent dataset hygiene (closed/renamed/jargon cleanup)
│   │   └── seed_db.py         # Fast database seeder
│   ├── static/                # Monolithic assets (CSS, JS)
│   ├── templates/             # Jinja2 templates (Schemes explorer, Modals)
│   ├── tests/
│   │   └── test_api.py        # Comprehensive test suite (49 unit tests, 100% passing)
│   ├── app.py                 # Flask REST application entry point
│   ├── database.py            # SQLite FTS5 thread-local database manager
│   └── requirements.txt       # Production dependencies (pure Flask, no MongoDB)
├── frontend/                  # Standalone decoupled frontend (for Vercel)
│   ├── css/                   # Modular CSS stylesheets
│   ├── js/                    # Main client & voice chatbot scripts
│   ├── index.html             # Production-ready static client
│   └── vercel.json            # Vercel deployment and routing configuration
├── data/                      # Unified data repository (schemes, FAQs, instruction sets)
│   ├── schemes.json           # Canonical master dataset (4,847 verified schemes)
│   ├── structured.csv         # July 2026 Kaggle dataset (3,534 schemes with section fields)
│   ├── train.jsonl            # BharatSchemes v1 instruction dataset (2,029 Q&A pairs)
│   ├── schemes_faqs.csv       # MyScheme 51,435 official question-answer pairs
│   ├── gov_myscheme_data.csv  # Curated secondary dataset (2,066 schemes)
│   └── README.md              # Dataset catalog and schema dictionary
├── docs/                      # Documentation
├── render.yaml                # Render Blueprint deployment configuration
├── .env.example               # Environment variables template
├── .gitignore
├── LICENSE
└── README.md
```

---

## 📡 API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/schemes` | Returns active verified schemes |
| `GET` | `/api/schemes/:id` | Returns single scheme record by ID or slug |
| `GET` | `/api/search?q=` | High-speed SQLite FTS5 keyword search (<5ms) |
| `GET` | `/api/filter` | Category or query-param filtering with pagination |
| `POST` | `/api/filter` | Multi-dimensional filtering across all 6 categories |
| `POST` | `/api/recommend` | Personalized multi-factor eligibility evaluation |
| `POST` | `/api/chatbot` | Vernacular code-mixed NLU & RAG welfare assistant |
| `GET` | `/api/schemes/:id/last-mile-audit` | Departmental failure modes, audit traps, and verification checkpoints |
| `POST` | `/api/pre-audit` | Last-mile citizen diagnostic scoring readiness (0–100%) and clearance slip |
| `POST` | `/api/detect-url` | Scam URL detection (Google Gemini Flash Lite) |
| `POST` | `/api/detect-file` | Document validator (PDF/TXT) |

---

## 🚀 Getting Started Locally

**1. Clone the repository**
```bash
git clone https://github.com/somyamaheshwari2612/Saral-Niti.git
cd Saral-Niti
```

**2. Create and activate a virtual environment**
```bash
python -m venv backend/venv
# Windows:
backend\venv\Scripts\activate
# Linux/macOS:
source backend/venv/bin/activate
```

**3. Install dependencies**
```bash
pip install -r backend/requirements.txt
```

**4. Set up environment variables**
Copy `.env.example` to `backend/.env`:
```env
GEMINI_API_KEY="your_google_gemini_api_key_here"
GEMINI_MODEL="gemini-3.5-flash-lite"
```

**5. Start the application**
```bash
python backend/app.py
```
Open **`http://127.0.0.1:5000`** in your browser. The database auto-seeds in under 1 second!

---

## 🧪 Testing

The automated test suite runs completely offline without external cloud dependencies:

```bash
python backend/tests/test_api.py
```

All **49 unit tests** verify API routes, input sanitization, multi-dimensional filters, Hinglish & regional code-mixed NLU, plain-language simplifier, PWA manifest/SW, offline UI resilience, last-mile pre-verification diagnostics, and eligibility evaluation.

---

## 🗺️ Roadmap

- [x] Merge Kaggle & GitHub datasets into 4,847 verified schemes
- [x] Migrate to high-speed local SQLite FTS5 search
- [x] Implement multi-dimensional 6-category filtering engine
- [x] Build voice-enabled vernacular RAG chatbot (Web Speech API + Gemini 3.5 Flash Lite)
- [x] Last-Mile Pre-Flight Verification & Diagnostic Engine (NPCI bank mapping, name concordance, certificate freshness)
- [x] Decouple frontend for independent Vercel hosting
- [x] Add conversational accessibility co-pilot mode with quick-tap slot chips (`chatCopilotBtn` / `copilotSlotBar`)
- [x] Direct WhatsApp bot webhook interface for rural citizen outreach (/api/whatsapp/webhook)

---

## 📄 License

This project is licensed under the **MIT License** - see the [LICENSE](LICENSE) file for details.

---

**Made with 🧡 for the citizens of India 🇮🇳**
