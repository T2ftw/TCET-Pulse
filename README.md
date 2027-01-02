# TCET Pulse — Intelligent Campus Brain & SafeRoute

[![Live Demo](https://img.shields.io/badge/Live%20Demo-tcet--pulse.vercel.app-000000?style=for-the-badge&logo=vercel&logoColor=white)](https://tcet-pulse.vercel.app)

> **Live Website:** [https://tcet-pulse.vercel.app](https://tcet-pulse.vercel.app)

A full-stack campus intelligence and emergency evacuation platform built with **Python (Flask)**, **SQLite**, **HTML/CSS/JavaScript**, **Chart.js**, and **Lucide Icons**. It unifies campus announcements, event registrations, interactive facility navigation, **SafeRoute** hazard-aware Dijkstra evacuation & crowd simulation, AI-assisted grievance triage, data-driven intelligence dashboards with bulk CSV/JSON ingestion, and a database-grounded campus assistant into a single cohesive web application.

## Features & Modules

| Module | Route | Highlights |
| --- | --- | --- |
| **Unified Dashboard** | `/` | Live KPIs, period-switchable Chart.js activity trends (7d / 4w / 6m), pinned announcements, upcoming events, and priority grievance queue. |
| **Campus Connect** | `/connect` | Announcements bulletin, searchable & category-filterable events, real SQLite-persisted seat registrations, and Admin publish/delete modals. |
| **Campus Navigator & SafeRoute** | `/navigator` | Interactive SVG campus wing map with 18 mapped locations, 4 emergency exits, floor/type/search filters, walking directions (`navigator/service.py`), hazard-aware Dijkstra evacuation routing & crowd simulation (`navigator/saferoute.py`), and Admin hazard triggers. |
| **Smart Grievance** | `/grievance` | Live Python NLP auto-classification preview while typing (`intelligence/classifier.py`), urgency score (0–100), department routing, SLA estimation, unique tracking IDs (`TCET-XXX`), and Admin resolution panel. |
| **Campus Intelligence** | `/intelligence` | 4 interactive Chart.js visualizations (category doughnut, priority bar, reported-vs-resolved trend, facility utilization), recurring hotspot rankings, department SLA workload, automated Python insights, CSV export, and **Admin Data Studio** (bulk CSV/JSON import + Facilities/FAQ manager). |
| **TCET AI Assistant** | `/assistant` | Conversational campus assistant backed by `POST /api/assistant` querying live SQLite tables (`facilities`, `events`, `announcements`, `complaints`, `faqs`) with source badges and deep links. |

## Technology Stack

![Python](https://img.shields.io/badge/Python-3-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-%3E%3D3.1.0-000000?logo=flask&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-Embedded-003B57?logo=sqlite&logoColor=white)
![HTML5](https://img.shields.io/badge/HTML5-E34F26?logo=html5&logoColor=white)
![CSS3](https://img.shields.io/badge/CSS3-1572B6?logo=css3&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-ES6%2B-F7DF1E?logo=javascript&logoColor=black)
![Chart.js](https://img.shields.io/badge/Chart.js-FF6384?logo=chartdotjs&logoColor=white)
![Lucide Icons](https://img.shields.io/badge/Lucide-Icons-F56565)

| Layer | Technology | Usage |
| --- | --- | --- |
| **Backend** | Python 3, Flask (`>=3.1.0`) | Application factory (`create_app()`), REST API Blueprints (`/api/*`), static page routing, and modular domain services. |
| **Security & Auth** | Werkzeug (`>=3.1.0`), Flask Sessions | Salted password hashing (`generate_password_hash` / `check_password_hash`), `HttpOnly` + `SameSite=Lax` cookies, and `@login_required` / `@admin_required` RBAC decorators. |
| **Database** | SQLite (`instance/campus.db`) | Relational schema with foreign keys, `UNIQUE` constraints, parameterized queries, and auto-seeded TCET demo data. |
| **Frontend** | HTML5, CSS3, Vanilla JavaScript (ES6+) | Multi-page responsive UI, modular stylesheets, browser Fetch API client (`api.js`), debounced previews, and XSS-safe rendering. |
| **Maps & Visualization** | Inline SVG, Chart.js | Interactive campus wing map with coordinate-driven pins & route overlays, plus dynamic line, bar, and doughnut charts. |
| **UI Assets** | Lucide Icons, Google Fonts | Lightweight iconography (`unpkg` CDN) with `DM Sans` and `Plus Jakarta Sans` typography. |
| **Intelligence & Analytics** | Python (`re`, `collections`, `csv`, `io`) | Rule-based NLP grievance classifier with safety overrides & SLA estimation, hotspot insights, CSV report export, and DB-grounded campus assistant. |
| **Launcher / Tooling** | Windows Batch (`start.bat`) | Interactive one-click launcher for dependency checks, app startup, direct module access, and DB resets. |

## Project Structure

```text
TCET-Pulse/
├── app.py                     # Main Flask application factory & page routes
├── requirements.txt           # Python dependencies (Flask, Werkzeug)
├── backend/
│   ├── database.py            # SQLite schema initialization & realistic TCET seed data
│   ├── auth.py                # Password hashing, cookie sessions & role decorators
│   ├── importer.py            # Bulk CSV/JSON dataset importer & template generator
│   └── routes.py              # All REST API Blueprints (/api/*)
├── intelligence/
│   ├── classifier.py          # Rule-based NLP grievance classifier & SLA estimator
│   └── analytics.py           # KPI aggregation, hotspots, insights & CSV export
├── campus_connect/
│   └── service.py             # Announcements, events & atomic RSVP logic
├── navigator/
│   ├── service.py             # Searchable campus directory & walking route generator
│   └── saferoute.py           # Hazard-aware Dijkstra evacuation & crowd simulation
├── frontend/
│   ├── index.html             # Unified Dashboard
│   ├── pages/                 # connect.html, navigator.html, grievance.html, intelligence.html, assistant.html
│   ├── css/                   # style.css, dashboard.css, modules.css, connect.css, halftone.css (Dark/Light)
│   └── js/                    # api.js, script.js, dashboard.js, connect.js, navigator.js, grievance.js, intelligence.js, assistant.js
├── docs/
│   └── ARCHITECTURE.md        # System architecture, ER schema, API contract & key concepts
└── instance/                  # Auto-generated SQLite DB (campus.db, gitignored)
```

## Quick Start

### Option A — One-Click Interactive Launcher (Windows)
Double-click **`start.bat`** inside the project folder. It automatically detects Python, checks Flask, and gives you an interactive menu to:
1. Launch the full app and auto-open your browser to `http://127.0.0.1:5000`
2. Jump straight to a specific module (`Connect`, `Navigator`, `Grievance`, `Intelligence`, `AI Assistant`)
3. Install/update dependencies from `requirements.txt`
4. Reset SQLite (`instance/campus.db`) back to fresh demo data
5. Run a quick environment check and view demo credentials

### Option B — Command Line (Any OS)
```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run the Flask server (auto-creates & seeds instance/campus.db)
python app.py

# 3. Open in your browser
http://127.0.0.1:5000
```

## Demo Accounts (One-Click Inside the Sign In Modal)

| Role | Email | Password | Capabilities |
| --- | --- | --- | --- |
| **Student** | `student@tcetpulse.edu` | `Student@2026` | Register/cancel events, submit & track complaints, use Navigator & AI Assistant. |
| **Admin** | `admin@tcetpulse.edu` | `Admin@2026` | All student features + publish/delete announcements, create events, update/resolve/delete complaints. |

## Core REST API Endpoints

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/api/health` | Health check |
| `POST` | `/api/auth/register` | Create student account & start session |
| `POST` | `/api/auth/login` | Sign in with hashed password verification |
| `POST` | `/api/auth/logout` | Clear session |
| `GET` | `/api/dashboard?period=7d\|4w\|6m` | Unified dashboard KPIs, activity series & previews |
| `GET / POST` | `/api/announcements` | List or publish (Admin) announcements |
| `DELETE` | `/api/announcements/<id>` | Delete announcement (Admin) |
| `GET / POST` | `/api/events` | Filter events or create (Admin) |
| `POST` | `/api/events/<id>/register` | Toggle seat RSVP (authenticated users) |
| `GET` | `/api/facilities` | Search/filter campus rooms, labs & departments |
| `POST / PATCH / DELETE` | `/api/facilities` | Add, update, or delete campus facilities (Admin) |
| `GET` | `/api/facilities/directions?from=&to=` | Generate walking directions |
| `GET` | `/api/saferoute/status` | Active hazards, emergency exits & alert status |
| `GET` | `/api/saferoute/evacuate?from=` | Hazard-aware Dijkstra safest exit route |
| `GET` | `/api/saferoute/evacuate-all` | Batch evacuation routes for crowd simulation |
| `POST / PATCH / DELETE` | `/api/saferoute/hazards` | Trigger, toggle, or clear campus hazards (Admin) |
| `POST` | `/api/complaints/classify` | Real-time Python NLP preview |
| `GET / POST` | `/api/complaints` | List/filter or submit complaints |
| `PATCH / DELETE` | `/api/complaints/<id>` | Update status/resolution note or delete (Admin) |
| `GET` | `/api/analytics` | Complete intelligence dashboard payload |
| `GET` | `/api/analytics/export` | Download complaints CSV report |
| `GET` | `/api/admin/import/template/<entity>` | Download CSV import template (Admin) |
| `POST` | `/api/admin/import` | Bulk import `.csv` / `.json` datasets (Admin) |
| `GET / POST / PATCH / DELETE` | `/api/faqs` | List or manage AI Assistant FAQs (Admin) |
| `POST` | `/api/assistant` | Ask the live database-grounded campus assistant |

## Deployment (Vercel)

Live at **[https://tcet-pulse.vercel.app](https://tcet-pulse.vercel.app)** — automatically deployed from `main` using Vercel's native Python Flask runtime ([vercel.json](vercel.json)).

To deploy your own copy:
1. Visit [vercel.com/new](https://vercel.com/new) and import `T2ftw/TCET-Pulse`.
2. Add an environment variable `TCET_SECRET_KEY` (any random secret string) so session cookies stay consistent across serverless invocations.
3. Click **Deploy** — Vercel detects `app.py`, installs `requirements.txt`, and serves the full Flask app automatically.

> **Note:** On Vercel's read-only serverless filesystem, SQLite automatically runs from `/tmp/campus.db` and re-seeds on cold starts. Connect a managed database (e.g., Neon/Postgres or Turso) if you need long-term persistent writes across deployments.

## Documentation

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the database ER schema, NLP classification pipeline, request flow diagrams, and key concepts explained.
