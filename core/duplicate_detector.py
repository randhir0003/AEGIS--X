
from math import radians, sin, cos, sqrt, atan2


def calculate_distance(lat1, lon1, lat2, lon2):
    """
    Calculate geographical distance between two coordinates.
    Returns distance in metres using the Haversine formula.
    """

    earth_radius = 6371000

    lat1, lon1, lat2, lon2 = map(
        radians, [lat1, lon1, lat2, lon2]
    )

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        sin(dlat / 2) ** 2
        + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
    )

    c = 2 * atan2(sqrt(a), sqrt(1 - a))

    return earth_radius * c


def find_duplicate_reports(
    new_report,
    existing_reports,
    radius_m=500
):
    """
    Find reports of the same hazard within a specified radius.

    new_report: (hazard_type, latitude, longitude)
    existing_reports: database report tuples
    """

    hazard, latitude, longitude = new_report
    duplicates = []

    if latitude is None or longitude is None:
        return duplicates

    for report in existing_reports:

        old_hazard = report[2]
        old_latitude = report[4]
        old_longitude = report[5]

        if old_latitude is None or old_longitude is None:
            continue

        if old_hazard != hazard:
            continue

        distance = calculate_distance(
            latitude,
            longitude,
            old_latitude,
            old_longitude
        )

        if distance <= radius_m:
            duplicates.append({
                "report_id": report[0],
                "distance_m": round(distance, 2)
            })

    return duplicates
