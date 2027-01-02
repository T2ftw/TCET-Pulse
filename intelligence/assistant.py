"""Intelligent multi-source query engine for the TCET Pulse Campus Assistant."""

import re
from typing import Any

from backend.database import get_connection
from intelligence.analytics import generate_analytics
from navigator.saferoute import EMERGENCY_EXITS, get_saferoute_status

STOPWORDS = {
    "a", "an", "and", "are", "about", "any", "at", "be", "can", "do", "for",
    "from", "get", "give", "have", "how", "i", "in", "is", "it", "list", "me",
    "my", "of", "on", "or", "please", "show", "tell", "the", "there", "to",
    "what", "when", "where", "which", "who", "with", "you", "your",
}


def _tokenize(text: str) -> set[str]:
    normalized = text.lower().replace("wi-fi", "wifi")
    return set(re.findall(r"[a-z0-9]+", normalized))


def _meaningful_tokens(text: str) -> set[str]:
    return {t for t in _tokenize(text) if t not in STOPWORDS and len(t) > 1}


def _score_text(query_tokens: set[str], target_text: str) -> int:
    target_lower = target_text.lower()
    target_tokens = _tokenize(target_lower)
    score = 0
    for qt in query_tokens:
        if qt in target_tokens:
            score += 3
        elif len(qt) >= 4 and any(tt.startswith(qt) or qt.startswith(tt) for tt in target_tokens):
            score += 2
        elif len(qt) >= 4 and qt in target_lower:
            score += 1
    return score


def answer_assistant_query(message: str) -> dict[str, Any]:
    """Answer natural-language campus questions using live SQLite + SafeRoute + Analytics."""
    lower = message.lower().strip()
    tokens = _tokenize(message)
    q_tokens = _meaningful_tokens(message)

    with get_connection() as conn:
        facilities = [dict(r) for r in conn.execute("SELECT * FROM facilities").fetchall()]
        events = [dict(r) for r in conn.execute("SELECT * FROM events ORDER BY event_date ASC").fetchall()]
        announcements = [
            dict(r)
            for r in conn.execute("SELECT * FROM announcements ORDER BY is_pinned DESC, event_date DESC").fetchall()
        ]
        complaints = [dict(r) for r in conn.execute("SELECT * FROM complaints ORDER BY id DESC").fetchall()]
        faqs = [dict(r) for r in conn.execute("SELECT * FROM faqs").fetchall()]

    # 0. Tracking code lookup (e.g. TCET-101)
    code_match = re.search(r"\bTCET-\d+\b", message.upper())
    if code_match:
        code = code_match.group(0)
        found = next((c for c in complaints if c["tracking_code"].upper() == code), None)
        if found:
            note = f"\n• Resolution note: {found['resolution_note']}" if found["resolution_note"] else ""
            return {
                "reply": (
                    f"{found['tracking_code']}: {found['title']}\n"
                    f"• Status: {found['status']} · Priority: {found['priority']} (Score {found['urgency_score']}/100)\n"
                    f"• Location: {found['location']} · Assigned: {found['assigned_department']} ({found['sla_hours']}h SLA){note}"
                ),
                "source": "Smart Grievance Tracker",
                "confidence": 99,
                "action": {"label": "Track in Smart Grievance", "href": "/grievance"},
                "suggestions": ["How many complaints are pending?", "Open SafeRoute evacuation map"],
            }

    # 1. SafeRoute / Emergency Evacuation & Hazards
    if any(k in lower for k in ["evacuat", "saferoute", "safe route", "emergency exit", "hazard", "fire", "smoke", "escape"]):
        sr = get_saferoute_status()
        hazards = sr["hazards"]
        exit_lines = [f"• {ex['name']} ({ex['zone']}) — capacity {ex['capacity']}" for ex in EMERGENCY_EXITS]
        if hazards:
            haz_lines = [f"• {h['title']} at {h['zone_or_code']} ({h['hazard_type']})" for h in hazards]
            reply = (
                f"ACTIVE SAFEROUTE ALERT ({len(hazards)} hazard(s) reported):\n"
                + "\n".join(haz_lines)
                + "\n\nNearest Safe Assembly Exits (Dijkstra routing avoids hazard zones):\n"
                + "\n".join(exit_lines)
            )
        else:
            reply = (
                "All campus corridors are currently clear (0 active hazards).\n"
                "SafeRoute Emergency Assembly Exits:\n" + "\n".join(exit_lines)
            )
        return {
            "reply": reply,
            "source": "SafeRoute Emergency Engine",
            "confidence": 97,
            "action": {"label": "Open SafeRoute Map", "href": "/navigator?evacuate=1"},
            "suggestions": ["Where is the Computer Engineering department?", "Latest campus announcements"],
        }

    # 2. Procedural FAQ check before grievance stats ("how do i report...")
    if any(k in lower for k in ["how do i", "how to", "can i test", "demo account", "admin"]):
        scored_faqs = sorted(
            ((_score_text(q_tokens, f"{f['question']} {f['keywords']} {f['category']}"), f) for f in faqs),
            key=lambda x: x[0],
            reverse=True,
        )
        if scored_faqs and scored_faqs[0][0] >= 3:
            best = scored_faqs[0][1]
            return {
                "reply": best["answer"],
                "source": f"Campus FAQ ({best['category']})",
                "confidence": min(96, 70 + scored_faqs[0][0] * 3),
                "action": {"label": "Go to Related Module", "href": best["related_page"]},
                "suggestions": ["What events are happening soon?", "How many complaints are pending?"],
            }

    # 3. Specific or aggregate complaint / grievance queries
    if any(k in lower for k in ["complaint", "grievance", "pending", "resolved", "resolution rate", "critical", "sla", "issue", "broken", "wifi", "projector"]):
        # Check if asking about specific complaints by keyword/location
        matching_complaints = [
            (s, c) for c in complaints
            if (s := _score_text(q_tokens - {"complaint", "complaints", "grievance", "grievances", "issue", "issues", "pending", "open"}, f"{c['title']} {c['description']} {c['location']} {c['category']}")) >= 3
        ]
        matching_complaints.sort(key=lambda x: x[0], reverse=True)
        if matching_complaints and not any(k in lower for k in ["how many", "total", "rate", "summary", "stats", "statistics"]):
            lines = [
                f"• [{c['tracking_code']}] {c['title']} ({c['location']}) — {c['status']} · {c['priority']}"
                for _, c in matching_complaints[:4]
            ]
            return {
                "reply": "Matching grievances from the live database:\n" + "\n".join(lines),
                "source": "Smart Grievance DB",
                "confidence": 92,
                "action": {"label": "View in Smart Grievance", "href": "/grievance"},
                "suggestions": ["How many complaints are pending?", "Where is the IT Support desk?"],
            }

        analytics = generate_analytics()
        stats = analytics["kpis"]
        top_hotspots = analytics["hotspots"]
        hotspot_line = (
            f"Top hotspot: {top_hotspots[0]['location']} ({top_hotspots[0]['open']} open)."
            if top_hotspots else ""
        )
        return {
            "reply": (
                f"Right now TCET Pulse tracks {stats['total_complaints']} total grievances: "
                f"{stats['pending_complaints']} Pending, {stats['in_progress_complaints']} In Progress, "
                f"and {stats['resolved_complaints']} Resolved ({stats['resolution_rate']}% resolution rate). "
                f"There are {stats['critical_high_count']} Critical/High-priority issues flagged. {hotspot_line}"
            ),
            "source": "Live Analytics Engine",
            "confidence": 96,
            "action": {"label": "Open Intelligence Dashboard", "href": "/intelligence"},
            "suggestions": ["Where is the AI & GPU Innovation Lab?", "What events are happening soon?"],
        }

    # 4. Laboratories query (supports department filtering like "computer labs")
    if any(k in lower for k in ["lab", "labs", "laboratory", "laboratories"]):
        labs = [f for f in facilities if f["type"] in ("Lab", "Laboratory")]
        filter_tokens = q_tokens - {"lab", "labs", "laboratory", "laboratories", "upcoming", "available", "open", "department", "dept"}
        dept_matches = []
        if filter_tokens:
            dept_matches = [
                (s, lab) for lab in labs
                if (s := _score_text(filter_tokens, f"{lab['name']} {lab['department']} {lab['description']}")) >= 2
            ]
            dept_matches.sort(key=lambda x: x[0], reverse=True)
        shown = [lab for _, lab in dept_matches] if dept_matches else labs
        lines = [
            f"• {lab['name']} ({lab['department']}) — {lab['building']}, {lab['floor']}, Room {lab['room_number']} (Status: {lab['status']}, {lab['timings']})"
            for lab in shown
        ]
        return {
            "reply": "Here are the matching laboratories from the Campus Navigator database:\n" + "\n".join(lines),
            "source": "Campus Navigator DB",
            "confidence": 95,
            "action": {"label": "Open Campus Navigator", "href": "/navigator"},
            "suggestions": ["Where is the Computer Engineering department?", "How do I evacuate in an emergency?"],
        }

    # 5. Events query (filters by topic/category if specified, e.g. "technical events" or "hackathon")
    if any(k in lower for k in ["event", "events", "hackathon", "workshop", "fest", "cultural", "sports", "happening", "this week", "upcoming", "seminar"]):
        event_filter = q_tokens - {"event", "events", "happening", "soon", "upcoming", "week", "campus"}
        matched_events = [
            (s, e) for e in events
            if (s := _score_text(event_filter, f"{e['title']} {e['category']} {e['description']} {e['venue']}")) >= 2
        ]
        matched_events.sort(key=lambda x: x[0], reverse=True)
        preview = [e for _, e in matched_events[:4]] if matched_events else events[:4]
        lines = [
            f"• {e['title']} ({e['category']}) — {e['event_date']} at {e['event_time']} · {e['venue']} ({e['capacity'] - e['registrations_count']} seats left)"
            for e in preview
        ]
        return {
            "reply": "Here are the matching campus events from the live database:\n" + "\n".join(lines),
            "source": "Campus Connect DB",
            "confidence": 95,
            "action": {"label": "Browse & Register Events", "href": "/connect"},
            "suggestions": ["Latest campus announcements", "Where is Seminar Hall A?"],
        }

    # 6. Announcements query
    if any(k in lower for k in ["announcement", "notice", "update", "news", "exam schedule", "timetable", "circular"]):
        top_news = announcements[:3]
        lines = [f"• [{a['category']}] {a['title']} — {a['description']}" for a in top_news]
        return {
            "reply": "Latest official campus announcements:\n" + "\n".join(lines),
            "source": "Campus Announcements DB",
            "confidence": 94,
            "action": {"label": "View All Announcements", "href": "/connect"},
            "suggestions": ["What events are happening soon?", "What are the Central Library timings?"],
        }

    # 7. Unified multi-table semantic/keyword search across Facilities, FAQs, Events, Announcements
    best_fac = max(
        ((_score_text(q_tokens, f"{f['name']} {f['department']} room {f['room_number']} {f['type']} {f['building']} {f['description']}"), f) for f in facilities),
        key=lambda x: x[0],
        default=(0, None),
    )
    best_faq = max(
        ((_score_text(q_tokens, f"{f['question']} {f['keywords']} {f['category']}"), f) for f in faqs),
        key=lambda x: x[0],
        default=(0, None),
    )
    best_ev = max(
        ((_score_text(q_tokens, f"{e['title']} {e['category']} {e['description']} {e['venue']}"), e) for e in events),
        key=lambda x: x[0],
        default=(0, None),
    )
    best_ann = max(
        ((_score_text(q_tokens, f"{a['title']} {a['description']} {a['category']}"), a) for a in announcements),
        key=lambda x: x[0],
        default=(0, None),
    )

    fac_bonus = 2 if any(k in lower for k in ["room", "floor", "block", "wing", "where", "locate", "find"]) else 0
    candidates = [
        ("fac", best_fac[0] + (fac_bonus if best_fac[0] > 0 else 0), best_fac[1]),
        ("faq", best_faq[0], best_faq[1]),
        ("ev", best_ev[0], best_ev[1]),
        ("ann", best_ann[0], best_ann[1]),
    ]
    top_kind, top_score, top_item = max(candidates, key=lambda x: x[1])

    if top_item and top_score >= 3:
        if top_kind == "fac":
            return {
                "reply": (
                    f"{top_item['name']} ({top_item['type']}) is in {top_item['building']}, "
                    f"{top_item['floor']}, Room {top_item['room_number']} ({top_item['zone']}).\n"
                    f"• Status: {top_item['status']} · Timings: {top_item['timings']}\n"
                    f"• Capacity: ~{top_item['capacity']} · Usage load: {top_item['usage_score']}%\n"
                    f"• About: {top_item['description']}"
                ),
                "source": "Campus Navigator DB",
                "confidence": min(97, 72 + top_score * 4),
                "action": {"label": "Show on Interactive Map", "href": f"/navigator?focus={top_item['code']}"},
                "suggestions": ["Which laboratories are available?", "How do I evacuate in an emergency?"],
            }
        if top_kind == "faq":
            return {
                "reply": top_item["answer"],
                "source": f"Campus FAQ ({top_item['category']})",
                "confidence": min(95, 70 + top_score * 4),
                "action": {"label": "Go to Related Module", "href": top_item["related_page"]},
                "suggestions": ["Where is the Computer Engineering department?", "What events are happening soon?"],
            }
        if top_kind == "ev":
            return {
                "reply": (
                    f"{top_item['title']} ({top_item['category']})\n"
                    f"• Date & Time: {top_item['event_date']} at {top_item['event_time']}\n"
                    f"• Venue: {top_item['venue']} · Organizer: {top_item['organizer']}\n"
                    f"• Details: {top_item['description']}"
                ),
                "source": "Campus Connect DB",
                "confidence": min(95, 70 + top_score * 4),
                "action": {"label": "Register in Campus Connect", "href": "/connect"},
                "suggestions": ["What events are happening soon?", "Latest campus announcements"],
            }
        if top_kind == "ann":
            return {
                "reply": f"[{top_item['category']}] {top_item['title']}\n{top_item['description']} ({top_item['event_date']})",
                "source": "Campus Announcements DB",
                "confidence": min(94, 70 + top_score * 4),
                "action": {"label": "View in Campus Connect", "href": "/connect"},
                "suggestions": ["Latest campus announcements", "What events are happening soon?"],
            }

    return {
        "reply": (
            "I couldn't find an exact match for that yet, but I can answer live questions about "
            "campus departments & labs, SafeRoute emergency exits/hazards, upcoming events, announcements, "
            "specific complaint tracking codes (like TCET-101), and grievance statistics."
        ),
        "source": "TCET Pulse Assistant",
        "confidence": 45,
        "action": {"label": "Explore Campus Dashboard", "href": "/"},
        "suggestions": [
            "Where is the Computer Engineering department?",
            "Which laboratories are available?",
            "How do I evacuate in an emergency?",
            "How many complaints are pending?",
        ],
    }
