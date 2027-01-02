"""Bulk CSV/JSON import and template generation for TCET Pulse datasets."""

import csv
import io
import json
import uuid
from datetime import datetime
from typing import Any

from backend.database import get_connection
from intelligence.classifier import classify_complaint

VALID_FACILITY_STATUSES = {"Open", "Busy", "Closed", "Maintenance"}
VALID_PRIORITIES = {"Low", "Medium", "High", "Critical"}
VALID_STATUSES = {"Pending", "In Progress", "Resolved"}

IMPORT_SCHEMAS: dict[str, dict[str, Any]] = {
    "facilities": {
        "label": "Campus Facilities & Map Pins",
        "columns": [
            "code", "name", "type", "department", "building", "floor",
            "room_number", "status", "timings", "capacity", "description",
            "map_x", "map_y", "zone", "usage_score",
        ],
        "required": ["code", "name", "type", "building", "floor", "room_number"],
        "example": {
            "code": "COMP-LAB-5",
            "name": "AI & ML Research Lab",
            "type": "Laboratory",
            "department": "AI & DS",
            "building": "Main Block",
            "floor": "Floor 4",
            "room_number": "408",
            "status": "Open",
            "timings": "8:30 AM - 6:00 PM",
            "capacity": 60,
            "description": "GPU workstations for deep learning and NLP projects.",
            "map_x": 310,
            "map_y": 130,
            "zone": "North Wing",
            "usage_score": 78,
        },
    },
    "events": {
        "label": "Campus Events",
        "columns": [
            "title", "category", "description", "event_date", "event_time",
            "venue", "organizer", "capacity",
        ],
        "required": ["title", "category", "event_date", "venue"],
        "example": {
            "title": "TCET Cloud & DevOps Bootcamp",
            "category": "Technical",
            "description": "Hands-on Docker and Kubernetes workshop for SE/TE students.",
            "event_date": "2027-02-14",
            "event_time": "10:00 AM - 4:00 PM",
            "venue": "Main Auditorium",
            "organizer": "CSI-TCET Chapter",
            "capacity": 180,
        },
    },
    "announcements": {
        "label": "Announcements & Notices",
        "columns": ["title", "description", "category", "priority", "is_pinned", "event_date"],
        "required": ["title", "description"],
        "example": {
            "title": "End-Semester Practical Schedule Released",
            "description": "Check department notice boards and lab batches for exact slot timings.",
            "category": "Academic",
            "priority": "High",
            "is_pinned": 1,
            "event_date": "2027-02-01",
        },
    },
    "complaints": {
        "label": "Grievances / Complaints (Auto-NLP Classified)",
        "columns": [
            "title", "description", "location", "reporter_name",
            "status", "priority", "category", "resolution_note",
        ],
        "required": ["title", "description", "location"],
        "example": {
            "title": "Projector flickering in Room 304",
            "description": "HDMI port loose and lamp dims every 5 minutes during lecture.",
            "location": "Room 304, Floor 3",
            "reporter_name": "Rohan Kulkarni",
            "status": "Pending",
            "priority": "",
            "category": "",
            "resolution_note": "",
        },
    },
    "faqs": {
        "label": "AI Assistant FAQs",
        "columns": ["question", "answer", "keywords", "category", "related_page"],
        "required": ["question", "answer", "keywords"],
        "example": {
            "question": "Where do I collect my bonafide certificate?",
            "answer": "Visit the Student Section on the Ground Floor (Room 102) between 10:00 AM and 4:00 PM.",
            "keywords": "bonafide certificate student section office document",
            "category": "Administration",
            "related_page": "/navigator",
        },
    },
    "activity_logs": {
        "label": "Dashboard Activity Series",
        "columns": ["period_key", "label", "events_count", "engagement_score", "sort_order"],
        "required": ["period_key", "label", "events_count", "engagement_score"],
        "example": {
            "period_key": "7d",
            "label": "Mon",
            "events_count": 24,
            "engagement_score": 68,
            "sort_order": 1,
        },
    },
}


def _clean(value: Any) -> str:
    return str(value or "").strip()


def _to_int(value: Any, default: int) -> int:
    try:
        if value is None or str(value).strip() == "":
            return default
        return int(float(str(value).strip()))
    except (ValueError, TypeError):
        return default


def _to_float(value: Any, default: float) -> float:
    try:
        if value is None or str(value).strip() == "":
            return default
        return float(str(value).strip())
    except (ValueError, TypeError):
        return default


def generate_template_csv(entity: str) -> str:
    """Return a CSV template with headers and one sample row for the given entity."""
    if entity not in IMPORT_SCHEMAS:
        raise KeyError(f"Unsupported dataset '{entity}'.")
    schema = IMPORT_SCHEMAS[entity]
    cols = schema["columns"]
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=cols)
    writer.writeheader()
    writer.writerow(schema["example"])
    return output.getvalue()


def parse_rows(fmt: str, raw_data: Any) -> list[dict[str, Any]]:
    """Parse CSV text or JSON list/text into normalized row dictionaries."""
    fmt_norm = (fmt or "").strip().lower()
    if isinstance(raw_data, list):
        return [dict(r) for r in raw_data if isinstance(r, dict)]

    text = str(raw_data or "").strip()
    if not text:
        raise ValueError("No data provided to import.")

    if fmt_norm == "json" or (not fmt_norm and text.startswith(("[", "{"))):
        parsed = json.loads(text)
        if isinstance(parsed, dict) and isinstance(parsed.get("rows"), list):
            parsed = parsed["rows"]
        if not isinstance(parsed, list):
            raise ValueError("JSON import must be an array of objects.")
        return [dict(r) for r in parsed if isinstance(r, dict)]

    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise ValueError("CSV must include a header row.")
    rows = []
    for row in reader:
        cleaned = {str(k).strip(): v for k, v in row.items() if k is not None}
        if any(_clean(v) for v in cleaned.values()):
            rows.append(cleaned)
    return rows


def _next_tracking_code(conn) -> str:
    row = conn.execute("SELECT COALESCE(MAX(id), 0) AS max_id FROM complaints").fetchone()
    return f"TCET-{101 + int(row['max_id'])}"


def import_dataset(
    entity: str,
    rows: list[dict[str, Any]],
    mode: str = "upsert",
    user_id: int | None = None,
) -> dict[str, Any]:
    """Validate and import rows into SQLite for the specified entity."""
    if entity not in IMPORT_SCHEMAS:
        raise KeyError(f"Unsupported dataset '{entity}'.")
    if not rows:
        raise ValueError("The uploaded dataset contains 0 rows.")

    schema = IMPORT_SCHEMAS[entity]
    required = schema["required"]
    replace_mode = (mode or "upsert").strip().lower() == "replace"

    inserted = 0
    updated = 0
    skipped = 0
    errors: list[str] = []

    with get_connection() as conn:
        if replace_mode:
            conn.execute(f"DELETE FROM {entity}")

        for idx, row in enumerate(rows, start=1):
            missing = [col for col in required if not _clean(row.get(col))]
            if missing:
                skipped += 1
                errors.append(f"Row {idx}: missing required field(s): {', '.join(missing)}.")
                continue

            if entity == "facilities":
                code = _clean(row["code"]).upper()
                status = _clean(row.get("status")) or "Open"
                if status not in VALID_FACILITY_STATUSES:
                    status = "Open"
                existing = conn.execute("SELECT id FROM facilities WHERE code = ?", (code,)).fetchone()
                params = (
                    _clean(row["name"]),
                    _clean(row["type"]),
                    _clean(row.get("department")) or "General",
                    _clean(row["building"]),
                    _clean(row["floor"]),
                    _clean(row["room_number"]),
                    status,
                    _clean(row.get("timings")) or "8:30 AM - 5:30 PM",
                    max(1, _to_int(row.get("capacity"), 40)),
                    _clean(row.get("description")) or f"{_clean(row['name'])} ({_clean(row['building'])})",
                    _to_float(row.get("map_x"), 260.0),
                    _to_float(row.get("map_y"), 200.0),
                    _clean(row.get("zone")) or "Main Campus",
                    max(0, min(100, _to_int(row.get("usage_score"), 65))),
                )
                if existing:
                    conn.execute(
                        """
                        UPDATE facilities
                        SET name = ?, type = ?, department = ?, building = ?, floor = ?,
                            room_number = ?, status = ?, timings = ?, capacity = ?, description = ?,
                            map_x = ?, map_y = ?, zone = ?, usage_score = ?
                        WHERE code = ?
                        """,
                        (*params, code),
                    )
                    updated += 1
                else:
                    conn.execute(
                        """
                        INSERT INTO facilities
                            (code, name, type, department, building, floor, room_number, status,
                             timings, capacity, description, map_x, map_y, zone, usage_score)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (code, *params),
                    )
                    inserted += 1

            elif entity == "events":
                conn.execute(
                    """
                    INSERT INTO events
                        (title, category, description, event_date, event_time, venue, organizer, capacity, registrations_count)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0)
                    """,
                    (
                        _clean(row["title"]),
                        _clean(row["category"]),
                        _clean(row.get("description")) or _clean(row["title"]),
                        _clean(row["event_date"]),
                        _clean(row.get("event_time")) or "10:00 AM - 1:00 PM",
                        _clean(row["venue"]),
                        _clean(row.get("organizer")) or "TCET Administration",
                        max(1, _to_int(row.get("capacity"), 100)),
                    ),
                )
                inserted += 1

            elif entity == "announcements":
                priority = _clean(row.get("priority")) or "Normal"
                if priority not in {"Normal", "High", "Urgent"}:
                    priority = "Normal"
                is_pinned = 1 if str(row.get("is_pinned", "0")).strip().lower() in {"1", "true", "yes"} else 0
                event_date = _clean(row.get("event_date")) or datetime.now().strftime("%Y-%m-%d")
                conn.execute(
                    """
                    INSERT INTO announcements
                        (title, description, category, author_id, priority, is_pinned, event_date)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        _clean(row["title"]),
                        _clean(row["description"]),
                        _clean(row.get("category")) or "General",
                        user_id,
                        priority,
                        is_pinned,
                        event_date,
                    ),
                )
                inserted += 1

            elif entity == "complaints":
                title = _clean(row["title"])
                description = _clean(row["description"])
                location = _clean(row["location"])
                pred = classify_complaint(title, description, location)

                category = _clean(row.get("category")) or pred["category"]
                priority = _clean(row.get("priority")) or pred["priority"]
                if priority not in VALID_PRIORITIES:
                    priority = pred["priority"]
                status = _clean(row.get("status")) or "Pending"
                if status not in VALID_STATUSES:
                    status = "Pending"

                now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                temp_code = f"TMP-{uuid.uuid4().hex}"
                cur = conn.execute(
                    """
                    INSERT INTO complaints
                        (tracking_code, user_id, reporter_name, title, description, location,
                         category, priority, urgency_score, assigned_department, sla_hours,
                         matched_keywords, status, resolution_note, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        temp_code,
                        user_id,
                        _clean(row.get("reporter_name")) or "Imported Record",
                        title,
                        description,
                        location,
                        category,
                        priority,
                        pred["urgency_score"],
                        pred["assigned_department"],
                        pred["sla_hours"],
                        ", ".join(pred["matched_keywords"]),
                        status,
                        _clean(row.get("resolution_note")),
                        now_str,
                        now_str,
                    ),
                )
                row_id = cur.lastrowid
                conn.execute(
                    "UPDATE complaints SET tracking_code = ? WHERE id = ?",
                    (f"TCET-{100 + row_id}", row_id),
                )
                inserted += 1

            elif entity == "faqs":
                conn.execute(
                    """
                    INSERT INTO faqs (question, answer, keywords, category, related_page)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        _clean(row["question"]),
                        _clean(row["answer"]),
                        _clean(row["keywords"]),
                        _clean(row.get("category")) or "General",
                        _clean(row.get("related_page")) or "/assistant",
                    ),
                )
                inserted += 1

            elif entity == "activity_logs":
                conn.execute(
                    """
                    INSERT INTO activity_logs (period_key, label, events_count, engagement_score, sort_order)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        _clean(row["period_key"]),
                        _clean(row["label"]),
                        max(0, _to_int(row["events_count"], 0)),
                        max(0, min(100, _to_int(row["engagement_score"], 50))),
                        _to_int(row.get("sort_order"), idx),
                    ),
                )
                inserted += 1

    return {
        "entity": entity,
        "mode": "replace" if replace_mode else "upsert",
        "inserted": inserted,
        "updated": updated,
        "skipped": skipped,
        "errors": errors[:15],
    }
