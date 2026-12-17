"""AEGIS-X Phase 7: explainable evidence confidence scoring.

Scores are heuristic evidence-strength indicators, NOT calibrated probabilities
that an incident is real. Human verification remains necessary.
"""
from datetime import datetime, timezone

from core.duplicate_detector import calculate_distance

CORROBORATION_RADIUS_M = 500
CORROBORATION_WINDOW_HOURS = 6


def _parse_timestamp(value):
    if value is None:
        return None
    if isinstance(value, datetime):
        parsed = value
    else:
        text = str(value).strip()
        if not text:
            return None
        try:
            parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
        except ValueError:
            parsed = None
            for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
                try:
                    parsed = datetime.strptime(text, fmt)
                    break
                except ValueError:
                    pass
            if parsed is None:
                return None

    if parsed.tzinfo is not None:
        parsed = parsed.astimezone(timezone.utc).replace(tzinfo=None)
    return parsed


def _valid_coordinates(report):
    try:
        latitude = float(report[4])
        longitude = float(report[5])
    except (TypeError, ValueError, IndexError):
        return None

    if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
        return None
    if latitude == 0 and longitude == 0:
        return None
    return latitude, longitude


def _age_minutes(report, now=None):
    try:
        created = _parse_timestamp(report[9])
    except IndexError:
        created = None
    if created is None:
        return None

    now = now or datetime.utcnow()
    return max(0.0, (now - created).total_seconds() / 60.0)


def _is_correlated(report, other, radius_m, window_hours):
    if report[0] == other[0]:
        return False

    if str(report[2]).strip().casefold() != str(other[2]).strip().casefold():
        return False

    point_a = _valid_coordinates(report)
    point_b = _valid_coordinates(other)
    if point_a is None or point_b is None:
        return False

    distance = calculate_distance(
        point_a[0], point_a[1], point_b[0], point_b[1]
    )
    if distance > radius_m:
        return False

    time_a = _parse_timestamp(report[9]) if len(report) > 9 else None
    time_b = _parse_timestamp(other[9]) if len(other) > 9 else None

    # Missing timestamps do not prove a match; exclude from corroboration.
    if time_a is None or time_b is None:
        return False

    return abs((time_a - time_b).total_seconds()) <= window_hours * 3600


def calculate_report_confidence(
    report,
    all_reports,
    now=None,
    radius_m=CORROBORATION_RADIUS_M,
    time_window_hours=CORROBORATION_WINDOW_HOURS,
):
    """Return an explainable evidence score and component breakdown."""
    now = now or datetime.utcnow()
    coords = _valid_coordinates(report)
    has_coordinates = coords is not None

    description = ""
    try:
        description = str(report[7] or "").strip()
    except IndexError:
        pass

    age = _age_minutes(report, now=now)

    corroborating_ids = []
    for other in all_reports or []:
        if _is_correlated(
            report, other, radius_m=radius_m,
            window_hours=time_window_hours
        ):
            corroborating_ids.append(other[0])

    corroboration_count = len(corroborating_ids)
    if corroboration_count == 0:
        corroboration_score = 0
    elif corroboration_count == 1:
        corroboration_score = 20
    else:
        corroboration_score = 40

    location_score = 20 if has_coordinates else 0

    if age is None:
        freshness_score = 0
        age_label = "Unknown"
    elif age <= 30:
        freshness_score = 20
        age_label = "Fresh (0–30 min)"
    elif age <= 120:
        freshness_score = 16
        age_label = "Recent (30–120 min)"
    elif age <= 360:
        freshness_score = 12
        age_label = "Within 6 hours"
    elif age <= 1440:
        freshness_score = 6
        age_label = "Within 24 hours"
    else:
        freshness_score = 0
        age_label = "Older than 24 hours"

    description_length = len(description)
    if description_length >= 100:
        description_score = 20
    elif description_length >= 40:
        description_score = 15
    elif description_length > 0:
        description_score = 8
    else:
        description_score = 0

    total = min(
        100,
        corroboration_score + location_score
        + freshness_score + description_score
    )

    return {
        "score": round(float(total), 2),
        "level": get_confidence_level(total),
        "corroborating_reports": corroboration_count,
        "corroborating_report_ids": corroborating_ids,
        "age_minutes": round(age, 1) if age is not None else None,
        "age_label": age_label,
        "components": {
            "Corroboration (40)": corroboration_score,
            "Location quality (20)": location_score,
            "Freshness (20)": freshness_score,
            "Description quality (20)": description_score,
        },
        "has_coordinates": has_coordinates,
        "description_length": description_length,
    }


def score_all_reports(reports, now=None):
    """Score every report against the full report set."""
    now = now or datetime.utcnow()
    return [
        calculate_report_confidence(report, reports, now=now)
        for report in reports
    ]


# Backward-compatible helper used by older parts of the application.
def calculate_confidence(
    report_count,
    has_coordinates,
    has_description,
    age_minutes,
):
    corroboration_score = (
        0 if report_count <= 1
        else 20 if report_count == 2
        else 40
    )
    location_score = 20 if has_coordinates else 0

    if age_minutes is None:
        freshness_score = 0
    elif age_minutes <= 30:
        freshness_score = 20
    elif age_minutes <= 120:
        freshness_score = 16
    elif age_minutes <= 360:
        freshness_score = 12
    elif age_minutes <= 1440:
        freshness_score = 6
    else:
        freshness_score = 0

    description_score = 20 if has_description else 0
    return round(min(
        100,
        corroboration_score + location_score
        + freshness_score + description_score
    ), 2)


def get_confidence_level(score):
    if score >= 75:
        return "High Confidence"
    if score >= 50:
        return "Moderate Confidence"
    return "Low Confidence"
