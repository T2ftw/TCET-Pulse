"""REST API Blueprints connecting all TCET Pulse modules to SQLite and Python intelligence."""

import re
from datetime import datetime
from typing import Any
from flask import Blueprint, Response, jsonify, request, session

from backend.auth import admin_required, get_current_user, hash_password, login_required, verify_password
from backend.database import get_connection
from backend.importer import IMPORT_SCHEMAS, generate_template_csv, import_dataset, parse_rows
from campus_connect.service import (
    create_announcement,
    create_event,
    delete_announcement,
    list_announcements,
    list_events,
    toggle_event_registration,
)
from intelligence.analytics import export_complaints_csv, generate_analytics
from intelligence.classifier import classify_complaint
from navigator.saferoute import find_all_evacuation_routes, find_safest_evacuation_route, get_saferoute_status
from navigator.service import build_directions, list_facilities

api_bp = Blueprint("api", __name__, url_prefix="/api")

VALID_STATUSES = {"Pending", "In Progress", "Resolved"}
VALID_PRIORITIES = {"Low", "Medium", "High", "Critical"}


def _clean(value: Any) -> str:
    return str(value or "").strip()


# ---------------------------------------------------------------------------
# Health & Auth Routes
# ---------------------------------------------------------------------------

@api_bp.get("/health")
def health():
    return jsonify({"status": "ok", "service": "TCET Pulse API", "timestamp": datetime.now().isoformat()})


@api_bp.get("/auth/me")
def auth_me():
    user = get_current_user()
    return jsonify({"authenticated": bool(user), "user": user})


@api_bp.post("/auth/register")
def auth_register():
    data = request.get_json(silent=True) or {}
    name = _clean(data.get("name"))
    email = _clean(data.get("email")).lower()
    password = str(data.get("password") or "")
    department = _clean(data.get("department")) or "Computer Engineering"
    year = _clean(data.get("year")) or "SE"

    if not name or not email or len(password) < 6:
        return jsonify({"error": "Name, valid email, and password (min 6 characters) are required."}), 400
    if "@" not in email or "." not in email:
        return jsonify({"error": "Please enter a valid email address."}), 400

    with get_connection() as conn:
        exists = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
        if exists:
            return jsonify({"error": "An account with this email already exists."}), 409

        cur = conn.execute(
            """
            INSERT INTO users (name, email, password_hash, role, department, year)
            VALUES (?, ?, ?, 'student', ?, ?)
            """,
            (name, email, hash_password(password), department, year),
        )
        user_id = cur.lastrowid
        user = dict(
            conn.execute(
                "SELECT id, name, email, role, department, year, created_at FROM users WHERE id = ?",
                (user_id,),
            ).fetchone()
        )

    session["user_id"] = user_id
    return jsonify({"user": user, "message": f"Welcome to TCET Pulse, {user['name']}!"}), 201


@api_bp.post("/auth/login")
def auth_login():
    data = request.get_json(silent=True) or {}
    email = _clean(data.get("email")).lower()
    password = str(data.get("password") or "")

    if not email or not password:
        return jsonify({"error": "Email and password are required."}), 400

    with get_connection() as conn:
        row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()

    if not row or not verify_password(password, row["password_hash"]):
        return jsonify({"error": "Invalid email or password."}), 401

    session["user_id"] = row["id"]
    user = {
        "id": row["id"],
        "name": row["name"],
        "email": row["email"],
        "role": row["role"],
        "department": row["department"],
        "year": row["year"],
    }
    return jsonify({"user": user, "message": f"Signed in as {user['name']} ({user['role'].title()})."})


@api_bp.post("/auth/logout")
def auth_logout():
    session.pop("user_id", None)
    return jsonify({"message": "Signed out successfully."})


# ---------------------------------------------------------------------------
# Unified Dashboard Endpoint
# ---------------------------------------------------------------------------

@api_bp.get("/dashboard")
def get_dashboard():
    period = request.args.get("period", "7d")
    if period not in {"7d", "4w", "6m"}:
        period = "7d"

    user = get_current_user()
    analytics = generate_analytics()

    with get_connection() as conn:
        activity_rows = conn.execute(
            "SELECT label, events_count, engagement_score FROM activity_logs WHERE period_key = ? ORDER BY sort_order ASC",
            (period,),
        ).fetchall()
        announcements = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM announcements ORDER BY is_pinned DESC, event_date DESC, id DESC LIMIT 4"
            ).fetchall()
        ]
        events = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM events ORDER BY event_date ASC, id ASC LIMIT 4"
            ).fetchall()
        ]
        urgent_complaints = [
            dict(r)
            for r in conn.execute(
                """
                SELECT tracking_code, title, location, category, priority, urgency_score, status, created_at
                FROM complaints
                WHERE status != 'Resolved'
                ORDER BY urgency_score DESC, id DESC
                LIMIT 4
                """
            ).fetchall()
        ]

    return jsonify({
        "user": user,
        "kpis": analytics["kpis"],
        "activity": {
            "period": period,
            "labels": [r["label"] for r in activity_rows],
            "events": [r["events_count"] for r in activity_rows],
            "engagement": [r["engagement_score"] for r in activity_rows],
        },
        "announcements": announcements,
        "upcoming_events": events,
        "urgent_complaints": urgent_complaints,
        "insights": analytics["insights"][:2],
    })


# ---------------------------------------------------------------------------
# Campus Connect: Announcements & Events
# ---------------------------------------------------------------------------

@api_bp.get("/announcements")
def api_list_announcements():
    category = _clean(request.args.get("category"))
    query = _clean(request.args.get("q"))
    return jsonify({"announcements": list_announcements(category=category, query=query)})


@api_bp.post("/announcements")
@admin_required
def api_create_announcement():
    data = request.get_json(silent=True) or {}
    title = _clean(data.get("title"))
    description = _clean(data.get("description"))
    category = _clean(data.get("category")) or "General"
    priority = _clean(data.get("priority")) or "Normal"
    is_pinned = bool(data.get("is_pinned", False))

    if not title or not description:
        return jsonify({"error": "Title and description are required."}), 400

    user = get_current_user()
    item = create_announcement(title, description, category, priority, is_pinned, user["id"] if user else None)
    return jsonify({"announcement": item, "message": "Announcement published."}), 201


@api_bp.delete("/announcements/<int:announcement_id>")
@admin_required
def api_delete_announcement(announcement_id: int):
    if not delete_announcement(announcement_id):
        return jsonify({"error": "Announcement not found."}), 404
    return jsonify({"message": "Announcement removed."})


@api_bp.get("/events")
def api_list_events():
    category = _clean(request.args.get("category"))
    query = _clean(request.args.get("q"))
    user = get_current_user()
    events = list_events(category=category, query=query, user_id=user["id"] if user else None)
    return jsonify({"events": events})


@api_bp.post("/events")
@admin_required
def api_create_event():
    data = request.get_json(silent=True) or {}
    required_fields = ["title", "category", "description", "event_date", "event_time", "venue", "organizer"]
    missing = [f for f in required_fields if not _clean(data.get(f))]
    if missing:
        return jsonify({"error": f"Missing fields: {', '.join(missing)}"}), 400

    try:
        capacity = max(10, min(1000, int(data.get("capacity", 100))))
    except (TypeError, ValueError):
        return jsonify({"error": "Capacity must be a valid number."}), 400

    event = create_event({
        "title": _clean(data["title"]),
        "category": _clean(data["category"]),
        "description": _clean(data["description"]),
        "event_date": _clean(data["event_date"]),
        "event_time": _clean(data["event_time"]),
        "venue": _clean(data["venue"]),
        "organizer": _clean(data["organizer"]),
        "capacity": capacity,
    })
    return jsonify({"event": event, "message": "Event created successfully."}), 201


@api_bp.post("/events/<int:event_id>/register")
@login_required
def api_toggle_event_registration(event_id: int):
    user = get_current_user()
    try:
        updated = toggle_event_registration(event_id, user["id"])
    except LookupError as exc:
        return jsonify({"error": str(exc)}), 404
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 409

    msg = "Seat reserved! See you at the event." if updated["is_registered"] else "Registration cancelled."
    return jsonify({"event": updated, "message": msg})


# ---------------------------------------------------------------------------
# Campus Navigator: Facilities & Route Directions
# ---------------------------------------------------------------------------

@api_bp.get("/facilities")
def api_list_facilities():
    query = _clean(request.args.get("q"))
    facility_type = _clean(request.args.get("type"))
    floor = _clean(request.args.get("floor"))
    zone = _clean(request.args.get("zone"))
    return jsonify({"facilities": list_facilities(query=query, facility_type=facility_type, floor=floor, zone=zone)})


@api_bp.get("/facilities/directions")
def api_directions():
    from_code = _clean(request.args.get("from"))
    to_code = _clean(request.args.get("to"))
    if not from_code or not to_code:
        return jsonify({"error": "Both 'from' and 'to' facility codes are required."}), 400
    try:
        route = build_directions(from_code, to_code)
    except LookupError as exc:
        return jsonify({"error": str(exc)}), 404
    return jsonify({"route": route})


@api_bp.post("/facilities")
@admin_required
def api_create_facility():
    data = request.get_json(silent=True) or {}
    code = _clean(data.get("code")).upper()
    name = _clean(data.get("name"))
    ftype = _clean(data.get("type"))
    department = _clean(data.get("department")) or "General"
    building = _clean(data.get("building"))
    floor = _clean(data.get("floor"))
    room_number = _clean(data.get("room_number"))
    status = _clean(data.get("status")) or "Open"
    timings = _clean(data.get("timings")) or "8:30 AM - 5:30 PM"
    description = _clean(data.get("description")) or f"{name} ({building})"
    zone = _clean(data.get("zone")) or "Main Campus"

    if not code or not name or not ftype or not building or not floor or not room_number:
        return jsonify({"error": "Code, name, type, building, floor, and room number are required."}), 400

    try:
        capacity = max(1, int(data.get("capacity") or 40))
        map_x = float(data.get("map_x") if data.get("map_x") not in (None, "") else 260)
        map_y = float(data.get("map_y") if data.get("map_y") not in (None, "") else 200)
        usage_score = max(0, min(100, int(data.get("usage_score") or 65)))
    except (ValueError, TypeError):
        return jsonify({"error": "Capacity, coordinates, and usage score must be valid numbers."}), 400

    with get_connection() as conn:
        if conn.execute("SELECT id FROM facilities WHERE code = ?", (code,)).fetchone():
            return jsonify({"error": f"Facility code '{code}' already exists."}), 409
        cur = conn.execute(
            """
            INSERT INTO facilities
                (code, name, type, department, building, floor, room_number, status,
                 timings, capacity, description, map_x, map_y, zone, usage_score)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (code, name, ftype, department, building, floor, room_number, status,
             timings, capacity, description, map_x, map_y, zone, usage_score),
        )
        created = dict(conn.execute("SELECT * FROM facilities WHERE id = ?", (cur.lastrowid,)).fetchone())
    return jsonify({"facility": created, "message": f"Facility {created['code']} added."}), 201


@api_bp.patch("/facilities/<int:facility_id>")
@admin_required
def api_update_facility(facility_id: int):
    data = request.get_json(silent=True) or {}
    with get_connection() as conn:
        existing = conn.execute("SELECT * FROM facilities WHERE id = ?", (facility_id,)).fetchone()
        if not existing:
            return jsonify({"error": "Facility not found."}), 404
        row = dict(existing)
        fields = {
            "name": _clean(data.get("name")) or row["name"],
            "type": _clean(data.get("type")) or row["type"],
            "department": _clean(data.get("department")) or row["department"],
            "building": _clean(data.get("building")) or row["building"],
            "floor": _clean(data.get("floor")) or row["floor"],
            "room_number": _clean(data.get("room_number")) or row["room_number"],
            "status": _clean(data.get("status")) or row["status"],
            "timings": _clean(data.get("timings")) or row["timings"],
            "description": _clean(data.get("description")) or row["description"],
            "zone": _clean(data.get("zone")) or row["zone"],
            "capacity": max(1, int(data.get("capacity") if data.get("capacity") not in (None, "") else row["capacity"])),
            "map_x": float(data.get("map_x") if data.get("map_x") not in (None, "") else row["map_x"]),
            "map_y": float(data.get("map_y") if data.get("map_y") not in (None, "") else row["map_y"]),
            "usage_score": max(0, min(100, int(data.get("usage_score") if data.get("usage_score") not in (None, "") else row["usage_score"]))),
        }
        conn.execute(
            """
            UPDATE facilities
            SET name = ?, type = ?, department = ?, building = ?, floor = ?, room_number = ?,
                status = ?, timings = ?, description = ?, zone = ?, capacity = ?, map_x = ?,
                map_y = ?, usage_score = ?
            WHERE id = ?
            """,
            (*fields.values(), facility_id),
        )
        updated = dict(conn.execute("SELECT * FROM facilities WHERE id = ?", (facility_id,)).fetchone())
    return jsonify({"facility": updated, "message": f"Facility {updated['code']} updated."})


@api_bp.delete("/facilities/<int:facility_id>")
@admin_required
def api_delete_facility(facility_id: int):
    with get_connection() as conn:
        cur = conn.execute("DELETE FROM facilities WHERE id = ?", (facility_id,))
    if cur.rowcount == 0:
        return jsonify({"error": "Facility not found."}), 404
    return jsonify({"message": "Facility deleted."})


# ---------------------------------------------------------------------------
# SafeRoute — Intelligent Emergency Evacuation System
# ---------------------------------------------------------------------------

@api_bp.get("/saferoute/status")
def api_saferoute_status():
    return jsonify(get_saferoute_status())


@api_bp.get("/saferoute/evacuate")
def api_saferoute_evacuate():
    from_code = _clean(request.args.get("from"))
    if not from_code:
        return jsonify({"error": "Starting facility 'from' code is required."}), 400
    try:
        route = find_safest_evacuation_route(from_code)
    except LookupError as exc:
        return jsonify({"error": str(exc)}), 404
    return jsonify({"evacuation": route})


@api_bp.get("/saferoute/evacuate-all")
def api_saferoute_evacuate_all():
    return jsonify({"routes": find_all_evacuation_routes()})


@api_bp.post("/saferoute/hazards")
@admin_required
def api_create_hazard():
    user = get_current_user()
    data = request.get_json(silent=True) or {}
    zone_or_code = _clean(data.get("zone_or_code"))
    title = _clean(data.get("title"))
    hazard_type = _clean(data.get("hazard_type")) or "Fire / Smoke"
    severity = _clean(data.get("severity")) or "Critical"
    if severity not in {"Warning", "Critical"}:
        severity = "Critical"

    if not zone_or_code or not title:
        return jsonify({"error": "Location/code and hazard title are required."}), 400

    with get_connection() as conn:
        fac = conn.execute("SELECT * FROM facilities WHERE code = ?", (zone_or_code,)).fetchone()
        if fac:
            map_x = float(fac["map_x"])
            map_y = float(fac["map_y"])
            loc_label = f"{fac['name']} ({fac['room_number']})"
        else:
            map_x = float(data.get("map_x") if data.get("map_x") not in (None, "") else 362.0)
            map_y = float(data.get("map_y") if data.get("map_y") not in (None, "") else 245.0)
            loc_label = zone_or_code

        radius = max(35.0, min(140.0, float(data.get("radius") or 68.0)))
        cur = conn.execute(
            """
            INSERT INTO hazards (zone_or_code, title, severity, hazard_type, map_x, map_y, radius, is_active, reported_by)
            VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?)
            """,
            (loc_label, title, severity, hazard_type, map_x, map_y, radius, user["name"]),
        )
        created = dict(conn.execute("SELECT * FROM hazards WHERE id = ?", (cur.lastrowid,)).fetchone())

    return jsonify({"hazard": created, "message": f"SafeRoute alert triggered: {created['title']}"}), 201


@api_bp.patch("/saferoute/hazards/<int:hazard_id>")
@admin_required
def api_toggle_hazard(hazard_id: int):
    data = request.get_json(silent=True) or {}
    is_active = 1 if bool(data.get("is_active", False)) else 0
    with get_connection() as conn:
        cur = conn.execute("UPDATE hazards SET is_active = ? WHERE id = ?", (is_active, hazard_id))
        if cur.rowcount == 0:
            return jsonify({"error": "Hazard not found."}), 404
        updated = dict(conn.execute("SELECT * FROM hazards WHERE id = ?", (hazard_id,)).fetchone())
    return jsonify({"hazard": updated, "message": "Hazard status updated."})


@api_bp.delete("/saferoute/hazards/<int:hazard_id>")
@admin_required
def api_delete_hazard(hazard_id: int):
    with get_connection() as conn:
        cur = conn.execute("DELETE FROM hazards WHERE id = ?", (hazard_id,))
    if cur.rowcount == 0:
        return jsonify({"error": "Hazard not found."}), 404
    return jsonify({"message": "Hazard cleared."})


# ---------------------------------------------------------------------------
# Smart Grievance System + Python NLP Classifier
# ---------------------------------------------------------------------------

@api_bp.post("/complaints/classify")
def api_classify_preview():
    data = request.get_json(silent=True) or {}
    title = _clean(data.get("title"))
    description = _clean(data.get("description"))
    location = _clean(data.get("location"))

    if not title and not description:
        return jsonify({"error": "Provide a title or description to classify."}), 400

    prediction = classify_complaint(title, description, location)
    return jsonify({"prediction": prediction})


@api_bp.get("/complaints")
def api_list_complaints():
    status = _clean(request.args.get("status"))
    priority = _clean(request.args.get("priority"))
    category = _clean(request.args.get("category"))
    query = _clean(request.args.get("q"))
    mine_only = request.args.get("mine") == "1"

    sql = "SELECT * FROM complaints WHERE 1=1"
    params: list[Any] = []

    if status and status != "All":
        sql += " AND status = ?"
        params.append(status)
    if priority and priority != "All":
        sql += " AND priority = ?"
        params.append(priority)
    if category and category != "All":
        sql += " AND category = ?"
        params.append(category)
    if query:
        sql += " AND (LOWER(title) LIKE ? OR LOWER(description) LIKE ? OR LOWER(location) LIKE ? OR LOWER(tracking_code) LIKE ?)"
        like = f"%{query.lower()}%"
        params.extend([like, like, like, like])
    if mine_only:
        user = get_current_user()
        if not user:
            return jsonify({"complaints": []})
        sql += " AND user_id = ?"
        params.append(user["id"])

    sql += " ORDER BY CASE status WHEN 'Pending' THEN 1 WHEN 'In Progress' THEN 2 ELSE 3 END, urgency_score DESC, id DESC"
    with get_connection() as conn:
        rows = [dict(r) for r in conn.execute(sql, params).fetchall()]
    return jsonify({"complaints": rows})


@api_bp.post("/complaints")
def api_create_complaint():
    data = request.get_json(silent=True) or {}
    title = _clean(data.get("title"))
    description = _clean(data.get("description"))
    location = _clean(data.get("location"))

    if len(title) < 4 or len(description) < 10 or not location:
        return jsonify({
            "error": "Please provide a clear title (4+ chars), description (10+ chars), and campus location."
        }), 400

    user = get_current_user()
    reporter_name = user["name"] if user else (_clean(data.get("reporter_name")) or "Anonymous Student")
    prediction = classify_complaint(title, description, location)
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with get_connection() as conn:
        next_num = (conn.execute("SELECT COALESCE(MAX(id), 0) FROM complaints").fetchone()[0]) + 101
        tracking_code = f"TCET-{next_num}"
        cur = conn.execute(
            """
            INSERT INTO complaints (
                tracking_code, user_id, reporter_name, title, description, location,
                category, priority, urgency_score, assigned_department, sla_hours,
                matched_keywords, status, resolution_note, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Pending', '', ?, ?)
            """,
            (
                tracking_code,
                user["id"] if user else None,
                reporter_name,
                title,
                description,
                location,
                prediction["category"],
                prediction["priority"],
                prediction["urgency_score"],
                prediction["assigned_department"],
                prediction["sla_hours"],
                ", ".join(prediction["matched_keywords"]),
                now_str,
                now_str,
            ),
        )
        complaint = dict(conn.execute("SELECT * FROM complaints WHERE id = ?", (cur.lastrowid,)).fetchone())

    return jsonify({
        "complaint": complaint,
        "prediction": prediction,
        "message": f"Complaint logged as {tracking_code} ({prediction['category']} · {prediction['priority']} Priority).",
    }), 201


@api_bp.patch("/complaints/<int:complaint_id>")
@admin_required
def api_update_complaint(complaint_id: int):
    data = request.get_json(silent=True) or {}
    new_status = _clean(data.get("status"))
    new_priority = _clean(data.get("priority"))
    resolution_note = _clean(data.get("resolution_note"))

    with get_connection() as conn:
        existing = conn.execute("SELECT * FROM complaints WHERE id = ?", (complaint_id,)).fetchone()
        if not existing:
            return jsonify({"error": "Complaint not found."}), 404

        status_val = new_status if new_status in VALID_STATUSES else existing["status"]
        priority_val = new_priority if new_priority in VALID_PRIORITIES else existing["priority"]
        note_val = resolution_note if "resolution_note" in data else existing["resolution_note"]
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        conn.execute(
            """
            UPDATE complaints
            SET status = ?, priority = ?, resolution_note = ?, updated_at = ?
            WHERE id = ?
            """,
            (status_val, priority_val, note_val, now_str, complaint_id),
        )
        updated = dict(conn.execute("SELECT * FROM complaints WHERE id = ?", (complaint_id,)).fetchone())

    return jsonify({"complaint": updated, "message": f"{updated['tracking_code']} updated to {status_val}."})


@api_bp.delete("/complaints/<int:complaint_id>")
@admin_required
def api_delete_complaint(complaint_id: int):
    with get_connection() as conn:
        cur = conn.execute("DELETE FROM complaints WHERE id = ?", (complaint_id,))
    if cur.rowcount == 0:
        return jsonify({"error": "Complaint not found."}), 404
    return jsonify({"message": "Complaint deleted."})


# ---------------------------------------------------------------------------
# Campus Intelligence Analytics & CSV Export
# ---------------------------------------------------------------------------

@api_bp.get("/analytics")
def api_analytics():
    return jsonify(generate_analytics())


@api_bp.get("/analytics/export")
def api_export_analytics():
    csv_text = export_complaints_csv()
    filename = f"tcet-pulse-complaints-{datetime.now().strftime('%Y%m%d')}.csv"
    return Response(
        csv_text,
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


# ---------------------------------------------------------------------------
# TCET AI Assistant (Database-backed Intelligent FAQ + Live Query Engine)
# ---------------------------------------------------------------------------

def _tokenize(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", text.lower()))


@api_bp.post("/assistant")
def api_assistant():
    data = request.get_json(silent=True) or {}
    message = _clean(data.get("message"))
    if not message:
        return jsonify({"error": "Please ask a question."}), 400

    lower = message.lower()
    tokens = _tokenize(message)

    with get_connection() as conn:
        facilities = [dict(r) for r in conn.execute("SELECT * FROM facilities").fetchall()]
        events = [dict(r) for r in conn.execute("SELECT * FROM events ORDER BY event_date ASC").fetchall()]
        announcements = [dict(r) for r in conn.execute("SELECT * FROM announcements ORDER BY is_pinned DESC, event_date DESC").fetchall()]
        faqs = [dict(r) for r in conn.execute("SELECT * FROM faqs").fetchall()]

    # 1. Live grievance / analytics queries
    if any(k in lower for k in ["complaint", "grievance", "pending", "resolved", "resolution rate", "critical", "urgent issue", "status"]):
        if any(k in lower for k in ["how do i report", "how to report", "submit a", "broken projector"]):
            pass  # Let FAQ answer procedural questions
        else:
            stats = generate_analytics()["kpis"]
            top_hotspots = generate_analytics()["hotspots"]
            hotspot_line = (
                f"Top hotspot: {top_hotspots[0]['location']} ({top_hotspots[0]['open']} open)."
                if top_hotspots else ""
            )
            return jsonify({
                "reply": (
                    f"Right now TCET Pulse tracks {stats['total_complaints']} total grievances: "
                    f"{stats['pending_complaints']} Pending, {stats['in_progress_complaints']} In Progress, "
                    f"and {stats['resolved_complaints']} Resolved ({stats['resolution_rate']}% resolution rate). "
                    f"There are {stats['critical_high_count']} Critical/High-priority issues flagged. {hotspot_line}"
                ),
                "source": "Live Analytics Engine",
                "confidence": 96,
                "action": {"label": "Open Intelligence Dashboard", "href": "/intelligence"},
                "suggestions": [
                    "Where is the AI & GPU Innovation Lab?",
                    "What events are happening soon?",
                    "How do I report a broken projector?",
                ],
            })

    # 2. Available labs query (check before generic "upcoming" events so "upcoming labs" returns labs)
    if any(k in lower for k in ["which lab", "available lab", "list lab", "laboratories", "all lab", "labs"]):
        labs = [f for f in facilities if f["type"] in ("Lab", "Laboratory")]
        dept_matches = [
            lab for lab in labs
            if any(t in f"{lab['name']} {lab['department']}".lower() for t in tokens if len(t) > 2 and t not in {"lab", "labs", "what", "are", "for", "the", "upcoming", "available", "department"})
        ]
        shown = dept_matches or labs
        lines = [
            f"• {lab['name']} ({lab['department']}) — {lab['building']}, {lab['floor']}, Room {lab['room_number']} (Status: {lab['status']}, {lab['timings']})"
            for lab in shown
        ]
        return jsonify({
            "reply": "Here are the matching laboratories from the Campus Navigator database:\n" + "\n".join(lines),
            "source": "Campus Navigator DB",
            "confidence": 95,
            "action": {"label": "Open Campus Navigator", "href": "/navigator"},
            "suggestions": [
                "Where is the Computer Engineering department?",
                "What events are happening soon?",
                "How do I report a broken projector?",
            ],
        })

    # 3. Live events queries
    if any(k in lower for k in ["event", "hackathon", "workshop", "fest", "cultural", "sports", "happening", "this week", "upcoming"]):
        if events:
            preview = events[:4]
            lines = [f"• {e['title']} ({e['category']}) — {e['event_date']} at {e['event_time']} · {e['venue']}" for e in preview]
            return jsonify({
                "reply": "Here are the upcoming campus events from the live database:\n" + "\n".join(lines),
                "source": "Campus Connect DB",
                "confidence": 95,
                "action": {"label": "Browse & Register Events", "href": "/connect"},
                "suggestions": [
                    "Latest campus announcements",
                    "Where is Seminar Hall A?",
                    "Show grievance statistics",
                ],
            })

    # 4. Live announcements queries
    if any(k in lower for k in ["announcement", "notice", "update", "news", "exam schedule", "timetable"]):
        top_news = announcements[:3]
        lines = [f"• [{a['category']}] {a['title']} — {a['description']}" for a in top_news]
        return jsonify({
            "reply": "Latest official campus announcements:\n" + "\n".join(lines),
            "source": "Campus Announcements DB",
            "confidence": 94,
            "action": {"label": "View All Announcements", "href": "/connect"},
            "suggestions": [
                "What events are happening soon?",
                "What are the Central Library timings?",
                "Where is the Examination Cell?",
            ],
        })

    # 5. Match specific campus location / department
    location_intent = any(k in lower for k in ["where", "find", "locate", "location", "room", "floor", "direction", "timing", "department", "hall", "canteen", "library", "lab", "office"])
    best_fac = None
    best_fac_score = 0
    for fac in facilities:
        fac_tokens = _tokenize(f"{fac['name']} {fac['department']} {fac['room_number']} {fac['type']} {fac['building']}")
        overlap = len(tokens & fac_tokens)
        if "computer" in tokens and "computer" in fac["name"].lower():
            overlap += 3
        if "ai" in tokens and "ai" in fac["name"].lower():
            overlap += 3
        if "library" in tokens and "library" in fac["name"].lower():
            overlap += 4
        if "canteen" in tokens and "canteen" in fac["name"].lower():
            overlap += 4
        if "auditorium" in tokens and "auditorium" in fac["name"].lower():
            overlap += 4
        if "exam" in tokens and "exam" in fac["name"].lower():
            overlap += 4
        if "cyber" in tokens and "cyber" in fac["name"].lower():
            overlap += 4
        if "innovation" in tokens and "innovation" in fac["name"].lower():
            overlap += 3
        if overlap > best_fac_score:
            best_fac_score = overlap
            best_fac = fac

    if best_fac and (best_fac_score >= 3 or (location_intent and best_fac_score >= 2)):
        return jsonify({
            "reply": (
                f"{best_fac['name']} ({best_fac['type']}) is located in {best_fac['building']}, "
                f"{best_fac['floor']}, Room {best_fac['room_number']} ({best_fac['zone']}).\n"
                f"• Status: {best_fac['status']} · Timings: {best_fac['timings']}\n"
                f"• Capacity: ~{best_fac['capacity']} · Usage load: {best_fac['usage_score']}%\n"
                f"• About: {best_fac['description']}"
            ),
            "source": "Campus Navigator DB",
            "confidence": min(97, 72 + best_fac_score * 5),
            "action": {"label": "Show on Interactive Map", "href": f"/navigator?focus={best_fac['code']}"},
            "suggestions": [
                "Which laboratories are available?",
                "What events are happening soon?",
                "Show current grievance summary",
            ],
        })

    # 6. Match FAQ knowledge base
    best_faq = None
    best_faq_score = 0
    for faq in faqs:
        kw_tokens = _tokenize(f"{faq['question']} {faq['keywords']} {faq['category']}")
        overlap = len(tokens & kw_tokens)
        if overlap > best_faq_score:
            best_faq_score = overlap
            best_faq = faq

    if best_faq and best_faq_score >= 2:
        return jsonify({
            "reply": best_faq["answer"],
            "source": f"Campus FAQ ({best_faq['category']})",
            "confidence": min(95, 65 + best_faq_score * 6),
            "action": {"label": "Go to Related Module", "href": best_faq["related_page"]},
            "suggestions": [
                "Where is the Computer Engineering department?",
                "What events are happening soon?",
                "Show current grievance summary",
            ],
        })

    # 7. Friendly fallback with live guidance
    return jsonify({
        "reply": (
            "I couldn't find an exact match for that yet, but I can answer live questions about "
            "campus departments & labs, upcoming events, announcements, grievance statistics, "
            "and how to submit or resolve complaints. Try one of the quick prompts below!"
        ),
        "source": "TCET Pulse Assistant",
        "confidence": 45,
        "action": {"label": "Explore Campus Dashboard", "href": "/"},
        "suggestions": [
            "Where is the Computer Engineering department?",
            "Which laboratories are available?",
            "What events are happening soon?",
            "How many complaints are pending?",
        ],
    })


# ---------------------------------------------------------------------------
# Admin FAQ Management & Bulk CSV/JSON Data Import
# ---------------------------------------------------------------------------

@api_bp.get("/faqs")
def api_list_faqs():
    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM faqs ORDER BY id DESC").fetchall()
    return jsonify({"faqs": [dict(r) for r in rows]})


@api_bp.post("/faqs")
@admin_required
def api_create_faq():
    data = request.get_json(silent=True) or {}
    question = _clean(data.get("question"))
    answer = _clean(data.get("answer"))
    keywords = _clean(data.get("keywords"))
    category = _clean(data.get("category")) or "General"
    related_page = _clean(data.get("related_page")) or "/assistant"

    if not question or not answer or not keywords:
        return jsonify({"error": "Question, answer, and keywords are required."}), 400

    with get_connection() as conn:
        cur = conn.execute(
            "INSERT INTO faqs (question, answer, keywords, category, related_page) VALUES (?, ?, ?, ?, ?)",
            (question, answer, keywords, category, related_page),
        )
        created = dict(conn.execute("SELECT * FROM faqs WHERE id = ?", (cur.lastrowid,)).fetchone())
    return jsonify({"faq": created, "message": "FAQ added to Assistant knowledge base."}), 201


@api_bp.patch("/faqs/<int:faq_id>")
@admin_required
def api_update_faq(faq_id: int):
    data = request.get_json(silent=True) or {}
    with get_connection() as conn:
        existing = conn.execute("SELECT * FROM faqs WHERE id = ?", (faq_id,)).fetchone()
        if not existing:
            return jsonify({"error": "FAQ not found."}), 404
        row = dict(existing)
        conn.execute(
            """
            UPDATE faqs
            SET question = ?, answer = ?, keywords = ?, category = ?, related_page = ?
            WHERE id = ?
            """,
            (
                _clean(data.get("question")) or row["question"],
                _clean(data.get("answer")) or row["answer"],
                _clean(data.get("keywords")) or row["keywords"],
                _clean(data.get("category")) or row["category"],
                _clean(data.get("related_page")) or row["related_page"],
                faq_id,
            ),
        )
        updated = dict(conn.execute("SELECT * FROM faqs WHERE id = ?", (faq_id,)).fetchone())
    return jsonify({"faq": updated, "message": "FAQ updated."})


@api_bp.delete("/faqs/<int:faq_id>")
@admin_required
def api_delete_faq(faq_id: int):
    with get_connection() as conn:
        cur = conn.execute("DELETE FROM faqs WHERE id = ?", (faq_id,))
    if cur.rowcount == 0:
        return jsonify({"error": "FAQ not found."}), 404
    return jsonify({"message": "FAQ deleted."})


@api_bp.get("/admin/import/schemas")
@admin_required
def api_import_schemas():
    return jsonify({"schemas": IMPORT_SCHEMAS})


@api_bp.get("/admin/import/template/<entity>")
@admin_required
def api_import_template(entity: str):
    try:
        csv_text = generate_template_csv(entity)
    except KeyError as exc:
        return jsonify({"error": str(exc)}), 404
    return Response(
        csv_text,
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename=tcet-pulse-{entity}-template.csv"},
    )


@api_bp.post("/admin/import")
@admin_required
def api_admin_import():
    user = get_current_user()
    if request.files.get("file"):
        uploaded = request.files["file"]
        entity = _clean(request.form.get("entity"))
        mode = _clean(request.form.get("mode")) or "upsert"
        filename = (uploaded.filename or "").lower()
        fmt = "json" if filename.endswith(".json") else "csv"
        raw_data = uploaded.read().decode("utf-8-sig", errors="replace")
    else:
        data = request.get_json(silent=True) or {}
        entity = _clean(data.get("entity"))
        mode = _clean(data.get("mode")) or "upsert"
        fmt = _clean(data.get("format"))
        raw_data = data.get("data")

    if not entity:
        return jsonify({"error": "Target dataset 'entity' is required."}), 400

    try:
        rows = parse_rows(fmt, raw_data)
        summary = import_dataset(entity, rows, mode=mode, user_id=user["id"])
    except KeyError as exc:
        return jsonify({"error": str(exc)}), 404
    except (ValueError, Exception) as exc:
        return jsonify({"error": f"Import failed: {exc}"}), 400

    return jsonify({
        "summary": summary,
        "message": f"Imported {summary['inserted']} new and updated {summary['updated']} {entity} record(s).",
    })
