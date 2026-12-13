"""Transparent rule-based emergency prioritization and Haversine rescue team recommendation."""

from sqlalchemy.orm import Session

from app.models import EmergencyRequest, RescueTeam
from app.services.geometry import haversine_distance_km


EMERGENCY_TYPE_WEIGHTS: dict[str, float] = {
    "Medical emergency": 45.0,
    "Trapped person": 45.0,
    "Evacuation request": 32.0,
    "Missing person": 26.0,
    "Food and water shortage": 20.0,
    "Infrastructure damage": 15.0,
    "General assistance": 10.0,
}

SEVERITY_WEIGHTS: dict[str, float] = {
    "Critical": 32.0,
    "High": 22.0,
    "Moderate": 12.0,
    "Low": 5.0,
}

EMERGENCY_CAPABILITY_KEYWORDS: dict[str, list[str]] = {
    "Medical emergency": ["medical", "paramedic", "ambulance", "trauma", "airlift"],
    "Trapped person": ["usar", "search", "rescue", "collapse", "heavy", "rope"],
    "Evacuation request": ["boat", "evacuation", "helicopter", "flood", "swiftwater"],
    "Missing person": ["search", "drone", "canine", "mountain", "tracker"],
    "Food and water shortage": ["relief", "logistics", "supply", "medical"],
    "Infrastructure damage": ["engineering", "clearance", "heavy", "comms"],
    "General assistance": ["relief", "rapid", "medical", "search"],
}


def compute_emergency_priority(
    *,
    emergency_type: str,
    reported_severity: str,
    waiting_minutes: float,
    battery_percent: float,
    communication_status: str,
    location_available: bool,
) -> tuple[str, float, str]:
    """Compute transparent rule-based priority (P1-P4), numeric score, and rationale."""
    type_pts = EMERGENCY_TYPE_WEIGHTS.get(emergency_type, 15.0)
    sev_pts = SEVERITY_WEIGHTS.get(reported_severity, 10.0)
    wait_pts = min(15.0, max(0.0, waiting_minutes * 0.5))

    if battery_percent < 15.0:
        batt_pts = 15.0
    elif battery_percent < 30.0:
        batt_pts = 10.0
    elif battery_percent < 50.0:
        batt_pts = 4.0
    else:
        batt_pts = 0.0

    comms_pts = 8.0 if communication_status in {"Marginal", "Failed", "Out of Coverage", "No Gateway"} else 0.0
    loc_pts = 2.0 if location_available else 5.0

    total_score = round(type_pts + sev_pts + wait_pts + batt_pts + comms_pts + loc_pts, 2)

    if total_score >= 75.0:
        priority_code = "P1"
    elif total_score >= 55.0:
        priority_code = "P2"
    elif total_score >= 35.0:
        priority_code = "P3"
    else:
        priority_code = "P4"

    rationale = (
        f"Rule-based score {total_score:.1f} -> {priority_code}: "
        f"Type({emergency_type}={type_pts:.0f}) + Severity({reported_severity}={sev_pts:.0f}) + "
        f"Wait({wait_pts:.1f}) + Battery({battery_percent:.0f}%={batt_pts:.0f}) + "
        f"CommsFragility({communication_status}={comms_pts:.0f}) + Location({loc_pts:.0f})."
    )
    return priority_code, total_score, rationale


def recommend_rescue_teams(db: Session, emergency_req: EmergencyRequest) -> list[dict]:
    """Recommend rescue teams ranked by availability, capability match, and Haversine distance.

    Explicitly notes that distances are straight-line geodesic approximations, not road-network routes.
    """
    teams = db.query(RescueTeam).all()
    keywords = EMERGENCY_CAPABILITY_KEYWORDS.get(emergency_req.emergency_type, ["rescue"])
    recommendations: list[dict] = []

    for team in teams:
        dist_km = haversine_distance_km(
            emergency_req.latitude,
            emergency_req.longitude,
            team.latitude,
            team.longitude,
        )
        caps_lower = team.capabilities.lower()
        matched_keywords = [kw for kw in keywords if kw in caps_lower]
        cap_score = len(matched_keywords) / max(1, len(keywords))
        is_available = team.availability == "Available"

        # Lower rank_cost is better: prioritize available teams, capability matches, and shorter distance
        availability_penalty = 0.0 if is_available else 5000.0
        capability_bonus = -35.0 * cap_score
        rank_cost = availability_penalty + dist_km + capability_bonus

        recommendations.append(
            {
                "team_id": team.id,
                "team_code": team.team_code,
                "name": team.name,
                "base_location": team.base_location,
                "availability": team.availability,
                "capabilities": team.capabilities,
                "straight_line_distance_km": round(dist_km, 2),
                "capability_match_pct": round(cap_score * 100.0, 1),
                "matched_capabilities": matched_keywords,
                "rank_cost": round(rank_cost, 2),
                "recommended": False,
                "distance_note": "Straight-line Haversine geodesic distance (not navigable road route).",
            }
        )

    recommendations.sort(key=lambda item: item["rank_cost"])
    for item in recommendations:
        if item["availability"] == "Available":
            item["recommended"] = True
            break
    return recommendations
