"""Rule-based NLP Grievance Classifier for TCET Pulse.

Analyzes complaint text (title, description, location) using weighted keyword
matching, urgency boosting, department routing, and SLA calculation.
"""

import re
from typing import Any

# Weighted keyword dictionaries for each campus grievance category
CATEGORY_RULES: dict[str, dict[str, Any]] = {
    "Safety": {
        "department": "Campus Security & Maintenance",
        "base_score": 82,
        "keywords": {
            "spark": 18, "short circuit": 20, "fire": 22, "smoke": 18,
            "burning": 16, "shock": 18, "leakage": 12, "hazard": 15,
            "unsafe": 14, "emergency": 20, "flood": 14, "glass shatter": 16,
            "exposed wire": 18, "security": 10, "danger": 12,
        },
    },
    "IT & Equipment": {
        "department": "IT Infrastructure Cell",
        "base_score": 56,
        "keywords": {
            "projector": 14, "hdmi": 10, "computer": 10, "pc": 10,
            "desktop": 10, "laptop": 9, "boot": 12, "software": 9,
            "python": 8, "microphone": 10, "mic": 9, "speaker": 9,
            "audio": 8, "screen": 9, "flickering": 10, "printer": 10,
            "keyboard": 6, "mouse": 5, "smartboard": 12, "feedback": 7,
            "error": 7, "crash": 11, "gpu": 12, "workstation": 10,
        },
    },
    "Network & Wi-Fi": {
        "department": "IT Infrastructure Cell",
        "base_score": 58,
        "keywords": {
            "wifi": 14, "wi-fi": 14, "internet": 13, "network": 12,
            "lan": 12, "ethernet": 12, "router": 12, "disconnecting": 12,
            "slow": 8, "packet": 10, "drop": 9, "portal": 8, "login": 8,
            "bandwidth": 10, "offline": 13, "hotspot": 8,
        },
    },
    "Electrical": {
        "department": "Electrical Maintenance",
        "base_score": 56,
        "keywords": {
            "ac": 12, "air conditioner": 13, "cooling": 10, "overheat": 16,
            "fan": 9, "light": 9, "lights": 9, "tube": 8, "bulb": 8,
            "switch": 10, "socket": 11, "power": 13, "blackout": 18,
            "elevator": 15, "lift": 15, "generator": 14, "voltage": 13,
            "dim": 7, "wire": 10,
        },
    },
    "Water & Sanitation": {
        "department": "Housekeeping & Facilities",
        "base_score": 52,
        "keywords": {
            "water": 12, "purifier": 13, "cooler": 11, "tap": 9,
            "pipe": 12, "leak": 13, "dripping": 10, "drain": 11,
            "blocked": 11, "overflow": 12, "drinking": 10, "filter": 9,
        },
    },
    "Cleanliness": {
        "department": "Housekeeping & Facilities",
        "base_score": 40,
        "keywords": {
            "clean": 10, "cleaning": 11, "cleanliness": 12, "dirty": 12,
            "dustbin": 11, "garbage": 12, "trash": 11, "waste": 10,
            "washroom": 13, "toilet": 13, "soap": 8, "smell": 10,
            "overflowing": 11, "spill": 10, "stain": 7, "hygiene": 12,
        },
    },
    "Infrastructure": {
        "department": "Civil & Carpentry Team",
        "base_score": 44,
        "keywords": {
            "chair": 9, "desk": 9, "bench": 9, "table": 8, "door": 9,
            "window": 9, "lock": 11, "latch": 10, "broken": 12,
            "crack": 12, "ceiling": 12, "wall": 9, "tile": 9, "paint": 6,
            "board": 8, "glass": 11, "hinge": 8, "stairs": 10, "wobbles": 8,
        },
    },
    "Canteen & Food": {
        "department": "Hospitality Committee",
        "base_score": 36,
        "keywords": {
            "canteen": 14, "food": 13, "cafeteria": 13, "lunch": 9,
            "snack": 8, "queue": 10, "price": 7, "menu": 7, "tea": 6,
            "coffee": 6, "fresh": 8, "utensil": 8, "seating": 7,
        },
    },
}

# Context-aware urgency boosters (e.g., exam disruption or high-traffic venues)
URGENCY_BOOSTERS: dict[str, int] = {
    "urgent": 14,
    "immediately": 14,
    "asap": 12,
    "exam": 12,
    "practical": 10,
    "auditorium": 8,
    "seminar hall": 8,
    "library": 6,
    "not working": 10,
    "completely dead": 15,
    "down": 8,
    "multiple": 8,
    "dangerous": 15,
    "injury": 20,
    "students cannot": 10,
    "stopped": 10,
}


def _normalize_text(text: str) -> str:
    """Lowercase and collapse extra whitespace for reliable phrase matching."""
    return re.sub(r"\s+", " ", (text or "").lower()).strip()


def _matches_phrase(normalized_text: str, phrase: str) -> bool:
    """Match a keyword or multi-word phrase on word boundaries."""
    pattern = r"(?<!\w)" + re.escape(phrase) + r"(?!\w)"
    return bool(re.search(pattern, normalized_text))


def _score_to_priority_and_sla(score: int) -> tuple[str, int]:
    """Map numeric urgency score (0–100) to priority label and SLA hours."""
    if score >= 88:
        return "Critical", 4
    if score >= 70:
        return "High", 12
    if score >= 50:
        return "Medium", 24
    return "Low", 72


def classify_complaint(title: str, description: str, location: str = "") -> dict[str, Any]:
    """Classify a student grievance into category, priority, department, and SLA.

    Returns a dictionary containing:
      - category: Predicted campus category
      - priority: Low / Medium / High / Critical
      - urgency_score: Normalized 0–100 score
      - assigned_department: Target resolution cell
      - sla_hours: Recommended resolution SLA in hours
      - matched_keywords: Keywords that influenced the prediction
      - confidence: Percentage confidence based on keyword signal strength
      - reasoning: Short human-readable explanation for UI display
    """
    combined = _normalize_text(f"{title} {description} {location}")

    category_scores: dict[str, int] = {}
    category_matches: dict[str, list[str]] = {}

    for category, rule in CATEGORY_RULES.items():
        score = 0
        hits: list[str] = []
        for phrase, weight in rule["keywords"].items():
            if _matches_phrase(combined, phrase):
                score += weight
                hits.append(phrase)
        category_scores[category] = score
        category_matches[category] = hits

    # Select winning category (fallback to Infrastructure if no keywords hit)
    best_category = max(category_scores, key=lambda cat: category_scores[cat])
    best_signal = category_scores[best_category]

    if best_signal == 0:
        best_category = "Infrastructure"
        base_score = 42
        matched_keywords: list[str] = []
        confidence = 52
    else:
        base_score = CATEGORY_RULES[best_category]["base_score"]
        matched_keywords = category_matches[best_category][:]
        confidence = min(98, 60 + best_signal)

    # Apply urgency boosters from context phrases
    booster_points = 0
    booster_hits: list[str] = []
    for phrase, weight in URGENCY_BOOSTERS.items():
        if _matches_phrase(combined, phrase):
            booster_points += weight
            booster_hits.append(phrase)

    # Extra bump if Safety keywords appear alongside another category
    safety_override = (
        best_category != "Safety"
        and category_scores["Safety"] >= 18
    )
    if safety_override:
        best_category = "Safety"
        base_score = CATEGORY_RULES["Safety"]["base_score"]
        matched_keywords = category_matches["Safety"] + matched_keywords
        confidence = min(99, 75 + category_scores["Safety"])

    # Combine base + limited keyword contribution + urgency modifiers
    urgency_score = min(99, max(20, base_score + min(20, best_signal // 2) + min(22, booster_points)))
    priority, sla_hours = _score_to_priority_and_sla(urgency_score)
    department = CATEGORY_RULES[best_category]["department"]

    all_keywords = list(dict.fromkeys(matched_keywords + booster_hits))[:6]

    if all_keywords:
        reasoning = (
            f"Detected signals ({', '.join(all_keywords)}) routed this issue to "
            f"{department} with {priority} priority ({sla_hours}h SLA)."
        )
    else:
        reasoning = (
            f"No strong specialized keywords matched; defaulted to {best_category} "
            f"for manual triage within {sla_hours}h."
        )

    return {
        "category": best_category,
        "priority": priority,
        "urgency_score": urgency_score,
        "assigned_department": department,
        "sla_hours": sla_hours,
        "matched_keywords": all_keywords,
        "confidence": confidence,
        "reasoning": reasoning,
    }
