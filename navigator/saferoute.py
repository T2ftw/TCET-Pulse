"""SafeRoute — Hazard-aware Dijkstra emergency evacuation routing for TCET Pulse."""

import heapq
import math
from typing import Any

from backend.database import get_connection

EMERGENCY_EXITS: list[dict[str, Any]] = [
    {
        "code": "EXIT-NORTH",
        "name": "North Gate Assembly Lawn",
        "zone": "North Wing",
        "map_x": 280.0,
        "map_y": 28.0,
        "capacity": 600,
    },
    {
        "code": "EXIT-WEST",
        "name": "West Fire Escape Gate",
        "zone": "Academic Block A",
        "map_x": 55.0,
        "map_y": 285.0,
        "capacity": 400,
    },
    {
        "code": "EXIT-EAST",
        "name": "East Sports Ground Assembly",
        "zone": "Sports Turf",
        "map_x": 765.0,
        "map_y": 120.0,
        "capacity": 800,
    },
    {
        "code": "EXIT-SOUTH",
        "name": "South Court Open Assembly",
        "zone": "South Court",
        "map_x": 520.0,
        "map_y": 422.0,
        "capacity": 700,
    },
]

# Campus corridor & walkway graph nodes matching the 800x440 SVG wing layout
CORRIDOR_NODES: dict[str, tuple[float, float, str]] = {
    "N_MAIN_W": (160.0, 115.0, "Main Block West Corridor"),
    "N_MAIN_C": (280.0, 115.0, "Main Block Central Lobby"),
    "N_MAIN_E": (420.0, 115.0, "Main Block East Stairwell"),
    "E_SPORTS_W": (540.0, 120.0, "Sports Turf West Gate"),
    "E_SPORTS_E": (690.0, 120.0, "Sports Turf East Path"),
    "A_NORTH": (190.0, 245.0, "Academic Block A North"),
    "A_SOUTH": (190.0, 345.0, "Academic Block A South"),
    "ATRIUM": (362.0, 245.0, "Central Atrium Hub"),
    "B_WEST": (480.0, 245.0, "Academic Block B West"),
    "B_EAST": (680.0, 245.0, "Academic Block B East"),
    "S_WEST": (362.0, 355.0, "South Court West"),
    "S_CENTER": (520.0, 355.0, "South Court Central Plaza"),
    "S_EAST": (680.0, 355.0, "South Court East"),
    "EXIT-NORTH": (280.0, 28.0, "North Gate Assembly Lawn"),
    "EXIT-WEST": (55.0, 285.0, "West Fire Escape Gate"),
    "EXIT-EAST": (765.0, 120.0, "East Sports Ground Assembly"),
    "EXIT-SOUTH": (520.0, 422.0, "South Court Open Assembly"),
}

CORRIDOR_EDGES: list[tuple[str, str]] = [
    ("N_MAIN_W", "N_MAIN_C"),
    ("N_MAIN_C", "N_MAIN_E"),
    ("N_MAIN_C", "EXIT-NORTH"),
    ("N_MAIN_E", "E_SPORTS_W"),
    ("E_SPORTS_W", "E_SPORTS_E"),
    ("E_SPORTS_E", "EXIT-EAST"),
    ("N_MAIN_C", "ATRIUM"),
    ("N_MAIN_W", "A_NORTH"),
    ("A_NORTH", "ATRIUM"),
    ("A_NORTH", "A_SOUTH"),
    ("A_NORTH", "EXIT-WEST"),
    ("A_SOUTH", "EXIT-WEST"),
    ("A_SOUTH", "S_WEST"),
    ("ATRIUM", "B_WEST"),
    ("ATRIUM", "S_WEST"),
    ("B_WEST", "B_EAST"),
    ("B_EAST", "E_SPORTS_E"),
    ("B_EAST", "S_EAST"),
    ("S_WEST", "S_CENTER"),
    ("S_CENTER", "S_EAST"),
    ("S_CENTER", "EXIT-SOUTH"),
]


def _dist(p1: tuple[float, float], p2: tuple[float, float]) -> float:
    return math.hypot(p2[0] - p1[0], p2[1] - p1[1])


def _point_to_segment_dist(
    px: float, py: float, x1: float, y1: float, x2: float, y2: float
) -> float:
    dx, dy = x2 - x1, y2 - y1
    if dx == 0 and dy == 0:
        return math.hypot(px - x1, py - y1)
    t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / (dx * dx + dy * dy)))
    proj_x = x1 + t * dx
    proj_y = y1 + t * dy
    return math.hypot(px - proj_x, py - proj_y)


def get_active_hazards() -> list[dict[str, Any]]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM hazards WHERE is_active = 1 ORDER BY id DESC"
        ).fetchall()
    return [dict(r) for r in rows]


def get_saferoute_status() -> dict[str, Any]:
    hazards = get_active_hazards()
    return {
        "evacuation_active": len(hazards) > 0,
        "hazards": hazards,
        "exits": EMERGENCY_EXITS,
    }


def find_safest_evacuation_route(from_code: str) -> dict[str, Any]:
    """Compute the safest, shortest evacuation path avoiding active hazard zones."""
    with get_connection() as conn:
        origin = conn.execute(
            "SELECT * FROM facilities WHERE code = ?", (from_code,)
        ).fetchone()
    if not origin:
        raise LookupError(f"Facility '{from_code}' not found.")
    origin = dict(origin)
    hazards = get_active_hazards()

    # Build adjacency graph with hazard penalties/blocking
    nodes: dict[str, tuple[float, float, str]] = dict(CORRIDOR_NODES)
    start_id = f"START:{origin['code']}"
    nodes[start_id] = (float(origin["map_x"]), float(origin["map_y"]), origin["name"])

    adj: dict[str, list[tuple[str, float, bool]]] = {nid: [] for nid in nodes}

    def add_edge(u: str, v: str) -> None:
        ux, uy, _ = nodes[u]
        vx, vy, _ = nodes[v]
        length = _dist((ux, uy), (vx, vy))
        blocked = any(
            _point_to_segment_dist(h["map_x"], h["map_y"], ux, uy, vx, vy) <= h["radius"]
            for h in hazards
        )
        adj[u].append((v, length, blocked))
        adj[v].append((u, length, blocked))

    for u, v in CORRIDOR_EDGES:
        add_edge(u, v)

    # Connect start facility to the 2 nearest corridor nodes (excluding exits directly)
    corridor_only = [nid for nid in CORRIDOR_NODES if not nid.startswith("EXIT-")]
    nearest = sorted(
        corridor_only,
        key=lambda nid: _dist((origin["map_x"], origin["map_y"]), (nodes[nid][0], nodes[nid][1])),
    )[:2]
    for nid in nearest:
        add_edge(start_id, nid)

    def run_dijkstra(allow_blocked: bool) -> tuple[dict[str, float], dict[str, str | None]]:
        dist_map: dict[str, float] = {nid: float("inf") for nid in nodes}
        prev_map: dict[str, str | None] = {nid: None for nid in nodes}
        dist_map[start_id] = 0.0
        pq: list[tuple[float, str]] = [(0.0, start_id)]

        while pq:
            d, u = heapq.heappop(pq)
            if d > dist_map[u]:
                continue
            for v, w, is_blocked in adj[u]:
                if is_blocked and not allow_blocked:
                    continue
                weight = w + (5000.0 if is_blocked else 0.0)
                if d + weight < dist_map[v]:
                    dist_map[v] = d + weight
                    prev_map[v] = u
                    heapq.heappush(pq, (dist_map[v], v))
        return dist_map, prev_map

    dist_map, prev_map = run_dijkstra(allow_blocked=False)
    used_fallback = False

    # Rank exits
    exit_codes = [ex["code"] for ex in EMERGENCY_EXITS]
    reachable = [c for c in exit_codes if dist_map[c] < float("inf")]
    if not reachable:
        dist_map, prev_map = run_dijkstra(allow_blocked=True)
        used_fallback = True
        reachable = exit_codes

    ranked_exits = sorted(reachable, key=lambda c: dist_map[c])
    best_exit_code = ranked_exits[0]
    best_exit = next(ex for ex in EMERGENCY_EXITS if ex["code"] == best_exit_code)

    # Reconstruct path
    path_ids: list[str] = []
    curr: str | None = best_exit_code
    while curr is not None:
        path_ids.append(curr)
        curr = prev_map[curr]
    path_ids.reverse()

    waypoints = [{"id": nid, "x": nodes[nid][0], "y": nodes[nid][1], "label": nodes[nid][2]} for nid in path_ids]
    total_px = sum(
        _dist((waypoints[i]["x"], waypoints[i]["y"]), (waypoints[i + 1]["x"], waypoints[i + 1]["y"]))
        for i in range(len(waypoints) - 1)
    )
    distance_m = max(20, round(total_px * 0.45))
    est_seconds = max(15, round(distance_m / 1.4))  # brisk walking speed ~1.4 m/s

    steps = [
        f"Evacuate immediately from {origin['name']} ({origin['building']}, {origin['floor']}, Room {origin['room_number']})."
    ]
    if hazards:
        hazard_names = ", ".join(h["title"] for h in hazards[:3])
        if used_fallback:
            steps.append(f"CAUTION: All exits are near active hazards ({hazard_names}). Proceed via lowest-exposure path.")
        else:
            steps.append(f"SafeRoute bypassed active hazard zone(s): {hazard_names}.")

    for wp in waypoints[1:-1]:
        steps.append(f"Follow emergency signage toward {wp['label']}.")

    steps.append(
        f"Exit safely to {best_exit['name']} ({best_exit['zone']}) and await headcount."
    )

    return {
        "from": origin,
        "exit": best_exit,
        "waypoints": waypoints,
        "distance_meters": distance_m,
        "estimated_seconds": est_seconds,
        "steps": steps,
        "avoided_hazards": hazards,
        "used_fallback": used_fallback,
        "alternative_exits": [
            {
                "code": code,
                "name": next(ex["name"] for ex in EMERGENCY_EXITS if ex["code"] == code),
                "distance_meters": max(20, round(dist_map[code] * 0.45)) if dist_map[code] < 5000 else None,
            }
            for code in ranked_exits[1:3]
        ],
    }


def find_all_evacuation_routes() -> list[dict[str, Any]]:
    """Compute safest evacuation paths for every mapped facility for crowd simulation."""
    with get_connection() as conn:
        rows = conn.execute("SELECT code FROM facilities ORDER BY id ASC").fetchall()
    routes = []
    for row in rows:
        try:
            ev = find_safest_evacuation_route(row["code"])
            routes.append({
                "code": row["code"],
                "name": ev["from"]["name"],
                "exit_code": ev["exit"]["code"],
                "waypoints": ev["waypoints"],
            })
        except LookupError:
            continue
    return routes
