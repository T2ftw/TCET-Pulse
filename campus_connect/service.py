"""Business logic for Campus Connect (announcements, events, RSVPs)."""

from datetime import datetime
from typing import Any, Optional

from backend.database import get_connection


def list_announcements(category: str = "", query: str = "") -> list[dict[str, Any]]:
    """Fetch announcements filtered by optional category and search query."""
    sql = "SELECT * FROM announcements WHERE 1=1"
    params: list[Any] = []

    if category and category != "All":
        sql += " AND category = ?"
        params.append(category)
    if query:
        sql += " AND (LOWER(title) LIKE ? OR LOWER(description) LIKE ?)"
        like = f"%{query.lower()}%"
        params.extend([like, like])

    sql += " ORDER BY is_pinned DESC, event_date DESC, id DESC"
    with get_connection() as conn:
        rows = conn.execute(sql, params).fetchall()
    return [dict(r) for r in rows]


def create_announcement(
    title: str,
    description: str,
    category: str,
    priority: str,
    is_pinned: bool,
    author_id: Optional[int],
) -> dict[str, Any]:
    """Insert a new campus announcement and return the created row."""
    today = datetime.now().strftime("%Y-%m-%d")
    with get_connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO announcements (title, description, category, author_id, priority, is_pinned, event_date)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (title, description, category, author_id, priority, int(is_pinned), today),
        )
        row = conn.execute("SELECT * FROM announcements WHERE id = ?", (cur.lastrowid,)).fetchone()
    return dict(row)


def delete_announcement(announcement_id: int) -> bool:
    """Delete an announcement by ID. Returns True if a row was removed."""
    with get_connection() as conn:
        cur = conn.execute("DELETE FROM announcements WHERE id = ?", (announcement_id,))
    return cur.rowcount > 0


def list_events(category: str = "", query: str = "", user_id: Optional[int] = None) -> list[dict[str, Any]]:
    """Fetch events with optional filters and per-user registration flags."""
    sql = "SELECT * FROM events WHERE 1=1"
    params: list[Any] = []

    if category and category != "All":
        sql += " AND category = ?"
        params.append(category)
    if query:
        sql += " AND (LOWER(title) LIKE ? OR LOWER(description) LIKE ? OR LOWER(venue) LIKE ? OR LOWER(organizer) LIKE ?)"
        like = f"%{query.lower()}%"
        params.extend([like, like, like, like])

    sql += " ORDER BY event_date ASC, id ASC"
    with get_connection() as conn:
        events = [dict(r) for r in conn.execute(sql, params).fetchall()]
        registered_ids: set[int] = set()
        if user_id:
            reg_rows = conn.execute(
                "SELECT event_id FROM event_registrations WHERE user_id = ?", (user_id,)
            ).fetchall()
            registered_ids = {r["event_id"] for r in reg_rows}

    for ev in events:
        ev["is_registered"] = ev["id"] in registered_ids
        ev["seats_left"] = max(0, ev["capacity"] - ev["registrations_count"])
    return events


def create_event(data: dict[str, Any]) -> dict[str, Any]:
    """Create a new campus event."""
    with get_connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO events (title, category, description, event_date, event_time, venue, organizer, capacity, registrations_count)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0)
            """,
            (
                data["title"],
                data["category"],
                data["description"],
                data["event_date"],
                data["event_time"],
                data["venue"],
                data["organizer"],
                int(data.get("capacity", 100)),
            ),
        )
        row = conn.execute("SELECT * FROM events WHERE id = ?", (cur.lastrowid,)).fetchone()
    result = dict(row)
    result["is_registered"] = False
    result["seats_left"] = result["capacity"]
    return result


def toggle_event_registration(event_id: int, user_id: int) -> dict[str, Any]:
    """Toggle a user's registration for an event and update count atomically."""
    with get_connection() as conn:
        event = conn.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone()
        if not event:
            raise LookupError("Event not found")

        existing = conn.execute(
            "SELECT id FROM event_registrations WHERE event_id = ? AND user_id = ?",
            (event_id, user_id),
        ).fetchone()

        if existing:
            conn.execute("DELETE FROM event_registrations WHERE id = ?", (existing["id"],))
            conn.execute(
                "UPDATE events SET registrations_count = MAX(0, registrations_count - 1) WHERE id = ?",
                (event_id,),
            )
            registered = False
        else:
            if event["registrations_count"] >= event["capacity"]:
                raise ValueError("This event has reached full capacity.")
            conn.execute(
                "INSERT INTO event_registrations (event_id, user_id) VALUES (?, ?)",
                (event_id, user_id),
            )
            conn.execute(
                "UPDATE events SET registrations_count = registrations_count + 1 WHERE id = ?",
                (event_id,),
            )
            registered = True

        updated = dict(conn.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone())
    updated["is_registered"] = registered
    updated["seats_left"] = max(0, updated["capacity"] - updated["registrations_count"])
    return updated
