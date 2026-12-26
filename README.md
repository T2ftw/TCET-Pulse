# TCET Pulse — Intelligent Campus Brain

A full-stack campus intelligence platform built with **Python (Flask)**, **SQLite**, **HTML/CSS/JavaScript**, **Chart.js**, and **Lucide Icons**. It unifies campus announcements, event registrations, interactive facility navigation, AI-assisted grievance triage, data-driven intelligence dashboards, and a database-grounded campus assistant into a single cohesive web application.

## Features & Modules

| Module | Route | Highlights |
| --- | --- | --- |
| **Unified Dashboard** | `/` | Live KPIs, period-switchable Chart.js activity trends (7d / 4w / 6m), pinned announcements, upcoming events, and priority grievance queue. |
| **Campus Connect** | `/connect` | Announcements bulletin, searchable & category-filterable events, real SQLite-persisted seat registrations, and Admin publish/delete modals. |
| **Campus Navigator** | `/navigator` | Interactive SVG campus wing map with 18 mapped locations, floor/type/search filters, live status & utilization bars, and server-side walking directions (`navigator/service.py`). |
| **Smart Grievance** | `/grievance` | Live Python NLP auto-classification preview while typing (`intelligence/classifier.py`), urgency score (0–100), department routing, SLA estimation, unique tracking IDs (`TCET-XXX`), and Admin resolution panel. |
| **Campus Intelligence** | `/intelligence` | 4 interactive Chart.js visualizations (category doughnut, priority bar, reported-vs-resolved trend, facility utilization), recurring hotspot rankings, department SLA workload, automated Python insights, and CSV export. |
| **TCET AI Assistant** | `/assistant` | Conversational campus assistant backed by `POST /api/assistant` querying live SQLite tables (`facilities`, `events`, `announcements`, `complaints`, `faqs`) with source badges and deep links. |

## Project Structure

```text
TCET-Pulse/
├── app.py                     # Main Flask application factory & page routes
├── requirements.txt           # Python dependencies (Flask, Werkzeug)
├── backend/
│   ├── database.py            # SQLite schema initialization & realistic TCET seed data
│   ├── auth.py                # Password hashing, cookie sessions & role decorators
│   └── routes.py              # All REST API Blueprints (/api/*)
├── intelligence/
│   ├── classifier.py          # Rule-based NLP grievance classifier & SLA estimator
│   └── analytics.py           # KPI aggregation, hotspots, insights & CSV export
├── campus_connect/
│   └── service.py             # Announcements, events & atomic RSVP logic
├── navigator/
│   └── service.py             # Searchable campus directory & walking route generator
├── frontend/
│   ├── index.html             # Unified Dashboard
│   ├── pages/                 # connect.html, navigator.html, grievance.html, intelligence.html, assistant.html
│   ├── css/                   # style.css, dashboard.css, modules.css, connect.css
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
| `GET` | `/api/facilities/directions?from=&to=` | Generate walking directions |
| `POST` | `/api/complaints/classify` | Real-time Python NLP preview |
| `GET / POST` | `/api/complaints` | List/filter or submit complaints |
| `PATCH / DELETE` | `/api/complaints/<id>` | Update status/resolution note or delete (Admin) |
| `GET` | `/api/analytics` | Complete intelligence dashboard payload |
| `GET` | `/api/analytics/export` | Download complaints CSV report |
| `POST` | `/api/assistant` | Ask the live database-grounded campus assistant |

## Documentation

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the database ER schema, NLP classification pipeline, request flow diagrams, and key concepts explained.
