"""Campus Intelligence analytics engine powered by Python.

Aggregates complaints, events, announcements, and facilities from SQLite into
KPI summaries, Chart.js datasets, hotspot rankings, and human-readable insights.
"""

import csv
import io
from collections import Counter, defaultdict
from typing import Any

from backend.database import get_connection


def generate_analytics() -> dict[str, Any]:
    """Compute complete campus intelligence metrics and narrative insights."""
    with get_connection() as conn:
        complaints = [dict(r) for r in conn.execute("SELECT * FROM complaints ORDER BY created_at DESC").fetchall()]
        events = [dict(r) for r in conn.execute("SELECT * FROM events").fetchall()]
        facilities = [dict(r) for r in conn.execute("SELECT * FROM facilities").fetchall()]
        announcements_count = conn.execute("SELECT COUNT(*) FROM announcements").fetchone()[0]
        users_count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]

    total = len(complaints)
    status_counter = Counter(c["status"] for c in complaints)
    priority_counter = Counter(c["priority"] for c in complaints)
    category_counter = Counter(c["category"] for c in complaints)
    dept_counter = Counter(c["assigned_department"] for c in complaints)

    resolved = status_counter.get("Resolved", 0)
    in_progress = status_counter.get("In Progress", 0)
    pending = status_counter.get("Pending", 0)
    open_issues = pending + in_progress
    critical_or_high = priority_counter.get("Critical", 0) + priority_counter.get("High", 0)
    resolution_rate = round((resolved / total) * 100, 1) if total else 0.0
    avg_urgency = round(sum(c["urgency_score"] for c in complaints) / total, 1) if total else 0.0

    # Recurring hotspot locations
    location_buckets: dict[str, dict[str, Any]] = defaultdict(
        lambda: {"count": 0, "open": 0, "categories": Counter(), "max_urgency": 0}
    )
    for c in complaints:
        loc = c["location"]
        location_buckets[loc]["count"] += 1
        if c["status"] != "Resolved":
            location_buckets[loc]["open"] += 1
        location_buckets[loc]["categories"][c["category"]] += 1
        location_buckets[loc]["max_urgency"] = max(location_buckets[loc]["max_urgency"], c["urgency_score"])

    hotspots = sorted(
        [
            {
                "location": loc,
                "total": data["count"],
                "open": data["open"],
                "top_category": data["categories"].most_common(1)[0][0],
                "max_urgency": data["max_urgency"],
            }
            for loc, data in location_buckets.items()
        ],
        key=lambda item: (item["open"], item["total"], item["max_urgency"]),
        reverse=True,
    )[:6]

    # Department SLA workload summary
    dept_summary: dict[str, dict[str, Any]] = defaultdict(lambda: {"total": 0, "resolved": 0, "open": 0, "avg_sla": []})
    for c in complaints:
        d = dept_summary[c["assigned_department"]]
        d["total"] += 1
        d["avg_sla"].append(c["sla_hours"])
        if c["status"] == "Resolved":
            d["resolved"] += 1
        else:
            d["open"] += 1

    departments = sorted(
        [
            {
                "department": name,
                "total": stats["total"],
                "resolved": stats["resolved"],
                "open": stats["open"],
                "avg_sla": round(sum(stats["avg_sla"]) / len(stats["avg_sla"]), 1),
                "rate": round((stats["resolved"] / stats["total"]) * 100) if stats["total"] else 0,
            }
            for name, stats in dept_summary.items()
        ],
        key=lambda item: item["open"],
        reverse=True,
    )

    # Trend by date (chronological)
    trend_buckets: dict[str, dict[str, int]] = defaultdict(lambda: {"reported": 0, "resolved": 0})
    for c in complaints:
        day = c["created_at"][:10]
        trend_buckets[day]["reported"] += 1
        if c["status"] == "Resolved":
            trend_buckets[day]["resolved"] += 1
    sorted_days = sorted(trend_buckets.keys())[-8:]
    trend = {
        "labels": [d[5:] for d in sorted_days],  # MM-DD
        "reported": [trend_buckets[d]["reported"] for d in sorted_days],
        "resolved": [trend_buckets[d]["resolved"] for d in sorted_days],
    }

    # Facility utilization snapshot (top 6 busiest)
    top_facilities = sorted(facilities, key=lambda f: f["usage_score"], reverse=True)[:6]
    facility_usage = {
        "labels": [f["name"].replace("Department", "Dept").replace("Central ", "") for f in top_facilities],
        "scores": [f["usage_score"] for f in top_facilities],
        "statuses": [f["status"] for f in top_facilities],
    }

    # Event engagement summary
    total_registrations = sum(e["registrations_count"] for e in events)
    total_capacity = sum(e["capacity"] for e in events) or 1
    event_cat_counter = Counter(e["category"] for e in events)

    # Auto-generated intelligent insights
    insights: list[dict[str, str]] = []
    if category_counter:
        top_cat, top_cat_count = category_counter.most_common(1)[0]
        share = round((top_cat_count / total) * 100)
        insights.append({
            "type": "trend",
            "title": f"Top issue category: {top_cat}",
            "detail": f"{top_cat} accounts for {share}% ({top_cat_count} of {total}) of all logged grievances. Consider preventive maintenance checks.",
        })
    if hotspots:
        spot = hotspots[0]
        insights.append({
            "type": "hotspot",
            "title": f"Active hotspot: {spot['location']}",
            "detail": f"{spot['open']} open ticket(s) out of {spot['total']} total here (peak urgency {spot['max_urgency']}/100, mainly {spot['top_category']}).",
        })
    if priority_counter.get("Critical", 0) > 0:
        insights.append({
            "type": "alert",
            "title": "Critical safety attention required",
            "detail": f"{priority_counter['Critical']} critical complaint(s) flagged with 4-hour SLA. Prioritize immediate field dispatch.",
        })
    insights.append({
        "type": "success",
        "title": f"Campus resolution rate stands at {resolution_rate}%",
        "detail": f"{resolved} resolved, {in_progress} in progress, and {pending} pending tickets. Event participation is at {round(total_registrations / total_capacity * 100)}% capacity.",
    })
    if top_facilities:
        busiest = top_facilities[0]
        insights.append({
            "type": "usage",
            "title": f"Peak facility load: {busiest['name']}",
            "detail": f"Operating at {busiest['usage_score']}% estimated utilization ({busiest['building']}, {busiest['floor']}).",
        })

    return {
        "kpis": {
            "total_complaints": total,
            "open_complaints": open_issues,
            "pending_complaints": pending,
            "in_progress_complaints": in_progress,
            "resolved_complaints": resolved,
            "resolution_rate": resolution_rate,
            "critical_high_count": critical_or_high,
            "avg_urgency_score": avg_urgency,
            "total_events": len(events),
            "total_event_registrations": total_registrations,
            "event_fill_rate": round((total_registrations / total_capacity) * 100, 1),
            "total_announcements": announcements_count,
            "total_facilities": len(facilities),
            "registered_users": users_count,
        },
        "charts": {
            "categories": {
                "labels": [k for k, _ in category_counter.most_common()],
                "values": [v for _, v in category_counter.most_common()],
            },
            "priorities": {
                "labels": ["Critical", "High", "Medium", "Low"],
                "values": [
                    priority_counter.get("Critical", 0),
                    priority_counter.get("High", 0),
                    priority_counter.get("Medium", 0),
                    priority_counter.get("Low", 0),
                ],
            },
            "statuses": {
                "labels": ["Pending", "In Progress", "Resolved"],
                "values": [pending, in_progress, resolved],
            },
            "trend": trend,
            "facility_usage": facility_usage,
            "event_categories": {
                "labels": list(event_cat_counter.keys()),
                "values": list(event_cat_counter.values()),
            },
        },
        "hotspots": hotspots,
        "departments": departments,
        "insights": insights,
    }


def export_complaints_csv() -> str:
    """Serialize all complaints into a clean CSV report for admin download."""
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT tracking_code, reporter_name, title, location, category,
                   priority, urgency_score, assigned_department, sla_hours,
                   status, resolution_note, created_at, updated_at
            FROM complaints
            ORDER BY id DESC
            """
        ).fetchall()

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow([
        "Tracking Code", "Reporter", "Title", "Location", "Category",
        "Priority", "Urgency Score", "Assigned Department", "SLA Hours",
        "Status", "Resolution Note", "Created At", "Updated At",
    ])
    for row in rows:
        writer.writerow(list(row))
    return buffer.getvalue()
