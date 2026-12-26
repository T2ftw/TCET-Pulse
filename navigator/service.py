"""Business logic for searchable TCET campus facilities and route directions."""

from typing import Any
from backend.database import get_connection

FLOOR_ORDER = {"Ground": 0, "Floor 1": 1, "Floor 2": 2, "Floor 3": 3, "Floor 4": 4, "Floor 5": 5}


def list_facilities(
    query: str = "",
    facility_type: str = "",
    floor: str = "",
    zone: str = "",
) -> list[dict[str, Any]]:
    """Search and filter campus facilities, labs, departments, and amenities."""
    sql = "SELECT * FROM facilities WHERE 1=1"
    params: list[Any] = []

    if facility_type and facility_type != "All":
        sql += " AND type = ?"
        params.append(facility_type)
    if floor and floor != "All":
        sql += " AND floor = ?"
        params.append(floor)
    if zone and zone != "All":
        sql += " AND zone = ?"
        params.append(zone)
    if query:
        sql += (
            " AND (LOWER(name) LIKE ? OR LOWER(department) LIKE ? "
            "OR LOWER(room_number) LIKE ? OR LOWER(building) LIKE ? OR LOWER(description) LIKE ?)"
        )
        like = f"%{query.lower()}%"
        params.extend([like, like, like, like, like])

    sql += " ORDER BY name ASC"
    with get_connection() as conn:
        rows = conn.execute(sql, params).fetchall()
    return [dict(r) for r in rows]


def build_directions(from_code: str, to_code: str) -> dict[str, Any]:
    """Generate clear step-by-step campus walking directions between two locations."""
    with get_connection() as conn:
        origin = conn.execute("SELECT * FROM facilities WHERE code = ?", (from_code,)).fetchone()
        dest = conn.execute("SELECT * FROM facilities WHERE code = ?", (to_code,)).fetchone()

    if not origin or not dest:
        raise LookupError("Please select valid starting and destination locations.")

    origin = dict(origin)
    dest = dict(dest)

    if origin["code"] == dest["code"]:
        return {
            "from": origin,
            "to": dest,
            "estimated_minutes": 0,
            "distance_meters": 0,
            "steps": [f"You are already at {dest['name']} (Room {dest['room_number']})."],
        }

    # Estimate Euclidean map distance + floor transition penalty
    dx = dest["map_x"] - origin["map_x"]
    dy = dest["map_y"] - origin["map_y"]
    horizontal_m = round(((dx ** 2 + dy ** 2) ** 0.5) * 0.45)
    f_start = FLOOR_ORDER.get(origin["floor"], 0)
    f_end = FLOOR_ORDER.get(dest["floor"], 0)
    floor_diff = abs(f_end - f_start)
    distance_m = max(15, horizontal_m + floor_diff * 18)
    est_minutes = max(1, round(distance_m / 65))

    steps = [f"Start at {origin['name']} ({origin['building']}, {origin['floor']}, Room {origin['room_number']})."]

    if origin["zone"] != dest["zone"]:
        steps.append(
            f"Walk through the corridor from the {origin['zone']} toward the {dest['zone']} ({dest['building']})."
        )
    elif origin["building"] != dest["building"]:
        steps.append(f"Cross over from {origin['building']} to {dest['building']} via the main connector bridge.")

    if floor_diff > 0:
        direction = "up" if f_end > f_start else "down"
        steps.append(
            f"Take the elevator or central staircase {direction} {floor_diff} floor(s) from {origin['floor']} to {dest['floor']}."
        )

    steps.append(f"Follow signage to Room {dest['room_number']} — {dest['name']} ({dest['status']}).")

    return {
        "from": origin,
        "to": dest,
        "estimated_minutes": est_minutes,
        "distance_meters": distance_m,
        "steps": steps,
    }
