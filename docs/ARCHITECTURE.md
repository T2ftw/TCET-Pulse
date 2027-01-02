# TCET Pulse — System Architecture & Concepts

## 1. High-Level Architecture

```mermaid
flowchart LR
    UI["Frontend (HTML/CSS/JS + Chart.js + Lucide)"] -->|"Fetch API (JSON)"| API["Flask REST API (backend/routes.py)"]
    API --> AUTH["Session & RBAC (backend/auth.py)"]
    API --> CC["Campus Connect (campus_connect/service.py)"]
    API --> NAV["Campus Navigator (navigator/service.py)"]
    API --> SR["SafeRoute Dijkstra (navigator/saferoute.py)"]
    API --> IMP["Bulk CSV/JSON Importer (backend/importer.py)"]
    API --> NLP["Python NLP Classifier (intelligence/classifier.py)"]
    API --> ANA["Intelligence Engine (intelligence/analytics.py)"]
    CC --> DB[("SQLite (instance/campus.db)")]
    NAV --> DB
    SR --> DB
    IMP --> DB
    NLP --> DB
    ANA --> DB
    AUTH --> DB
```

## 2. Database Schema (ER Overview)

```mermaid
erDiagram
    users ||--o{ event_registrations : registers
    events ||--o{ event_registrations : receives
    users ||--o{ announcements : authors
    users ||--o{ complaints : submits

    users {
        int id PK
        text name
        text email UK
        text password_hash
        text role
        text department
        text year
    }
    announcements {
        int id PK
        text title
        text description
        text category
        text priority
        int is_pinned
        text event_date
    }
    events {
        int id PK
        text title
        text category
        text event_date
        text venue
        int capacity
        int registrations_count
    }
    facilities {
        int id PK
        text code UK
        text name
        text type
        text building
        text floor
        text room_number
        text status
        real map_x
        real map_y
        int usage_score
    }
    complaints {
        int id PK
        text tracking_code UK
        text title
        text location
        text category
        text priority
        int urgency_score
        text assigned_department
        int sla_hours
        text status
        text resolution_note
    }
    faqs {
        int id PK
        text question
        text answer
        text keywords
        text category
    }
    hazards {
        int id PK
        text zone_or_code
        text title
        text severity
        text hazard_type
        real map_x
        real map_y
        real radius
        int is_active
    }
```

## 3. Smart Grievance Classification Pipeline

1. **Text Normalization** — Lowercases and collapses whitespace across `title + description + location`.
2. **Weighted Keyword Matching** — Uses regex word-boundary matching (`(?<!\w)phrase(?!\w)`) against 8 campus categories (`Safety`, `IT & Equipment`, `Network & Wi-Fi`, `Electrical`, `Water & Sanitation`, `Cleanliness`, `Infrastructure`, `Canteen & Food`).
3. **Safety Override** — High-risk safety signals (`spark`, `short circuit`, `fire`, `smoke`, `exposed wire`) always escalate category to `Safety`.
4. **Urgency Boosters** — Context terms (`urgent`, `exam`, `practical`, `auditorium`, `overheat`, `dangerous`) increase the numeric `urgency_score` (capped 20–99).
5. **Priority & SLA Mapping**:
   - Score ≥ 88 → **Critical** (4-hour SLA)
   - Score ≥ 70 → **High** (12-hour SLA)
   - Score ≥ 50 → **Medium** (24-hour SLA)
   - Score < 50 → **Low** (72-hour SLA)

## 4. SafeRoute Emergency Evacuation Pipeline (`navigator/saferoute.py`)

1. **Corridor Graph** — Models campus wings, walkways, and 4 emergency exits (`EXIT-NORTH`, `EXIT-WEST`, `EXIT-EAST`, `EXIT-SOUTH`) on the 800×440 SVG coordinate space.
2. **Hazard Collision Detection** — Checks point-to-segment distance against every active row in `hazards` (`is_active = 1`). Any corridor segment passing within `hazard.radius` is marked blocked.
3. **Dijkstra Shortest-Safe-Path** — Computes the shortest unobstructed path from any starting facility to all 4 exits, automatically rerouting around blocked zones (with a high-cost fallback only if every exit is surrounded).
4. **Crowd Simulation & Cross-Page Alerting** — `GET /api/saferoute/evacuate-all` computes evacuation paths for all 18 locations simultaneously to animate crowd movement on `/navigator`, while `script.js` polls `/api/saferoute/status` to show a global evacuation banner across all pages.

## 5. Key Concepts Demonstrated

- **Flask Application Factory Pattern** (`create_app()`) with **Blueprints** (`api_bp`).
- **Relational Database Design** in SQLite with foreign keys, `UNIQUE` constraints, and parameterized queries (SQL injection prevention).
- **Secure Session Authentication & RBAC** using Werkzeug password hashing (`generate_password_hash` / `check_password_hash`), `HttpOnly` session cookies, and `@login_required` / `@admin_required` decorators.
- **Modular Service Layer** separating HTTP routes from domain logic (`campus_connect/`, `navigator/`, `intelligence/`).
- **Asynchronous Frontend Integration** using the browser Fetch API, debounced real-time NLP previews, dynamic Chart.js rendering, and XSS-safe HTML escaping (`escapeHtml`).
- **Interactive SVG Data Visualization** mapping database `(map_x, map_y)` coordinates directly to clickable campus wing pins with dynamic route overlays.
