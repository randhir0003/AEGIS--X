"""AEGIS-X incident clustering.

Groups reports by hazard type, geographic proximity, and optional time window.
Input report tuples follow database.fetch_reports():
(id, reporter, hazard_type, location, latitude, longitude, severity,
description, status, created_at)
"""
from datetime import datetime, timezone

from core.duplicate_detector import calculate_distance


DEFAULT_RADIUS_M = 500
DEFAULT_TIME_WINDOW_HOURS = 6


def _parse_datetime(value):
    """Parse common SQLite/Pandas timestamp values into a comparable datetime."""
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
            for fmt in (
                "%Y-%m-%d %H:%M:%S",
                "%Y-%m-%d %H:%M",
                "%Y-%m-%d",
            ):
                try:
                    parsed = datetime.strptime(text, fmt)
                    break
                except ValueError:
                    parsed = None
            if parsed is None:
                return None

    # Normalize aware timestamps to naive UTC for safe subtraction.
    if parsed.tzinfo is not None:
        parsed = parsed.astimezone(timezone.utc).replace(tzinfo=None)
    return parsed


def _report_coordinates(report):
    try:
        lat = float(report[4])
        lon = float(report[5])
    except (TypeError, ValueError, IndexError):
        return None

    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        return None
    if lat == 0 and lon == 0:
        return None
    return lat, lon


def _same_hazard_type(report_a, report_b):
    try:
        return str(report_a[2]).strip().casefold() == str(report_b[2]).strip().casefold()
    except (IndexError, TypeError):
        return False


def _within_time_window(report_a, report_b, time_window_hours):
    """Unknown timestamps do not block a geographic/type match."""
    try:
        time_a = _parse_datetime(report_a[9])
        time_b = _parse_datetime(report_b[9])
    except IndexError:
        return True

    if time_a is None or time_b is None:
        return True

    return abs((time_a - time_b).total_seconds()) <= time_window_hours * 3600


def _reports_match(report_a, report_b, radius_m, time_window_hours):
    if not _same_hazard_type(report_a, report_b):
        return False

    coords_a = _report_coordinates(report_a)
    coords_b = _report_coordinates(report_b)
    if coords_a is None or coords_b is None:
        return False

    distance = calculate_distance(
        coords_a[0], coords_a[1], coords_b[0], coords_b[1]
    )
    if distance > radius_m:
        return False

    return _within_time_window(report_a, report_b, time_window_hours)


def cluster_incidents(
    reports,
    radius_m=DEFAULT_RADIUS_M,
    time_window_hours=DEFAULT_TIME_WINDOW_HOURS,
):
    """Return clusters as lists of original report tuples.

    Clusters contain at least two reports. Reports without valid coordinates
    are intentionally excluded because their spatial relationship is unknown.
    """
    reports = list(reports or [])
    valid_reports = [
        report for report in reports
        if _report_coordinates(report) is not None
    ]

    if len(valid_reports) < 2:
        return []

    parent = list(range(len(valid_reports)))

    def find(index):
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index

    def union(first, second):
        root_a = find(first)
        root_b = find(second)
        if root_a != root_b:
            parent[root_b] = root_a

    for i in range(len(valid_reports)):
        for j in range(i + 1, len(valid_reports)):
            if _reports_match(
                valid_reports[i],
                valid_reports[j],
                radius_m,
                time_window_hours,
            ):
                union(i, j)

    grouped = {}
    for index, report in enumerate(valid_reports):
        root = find(index)
        grouped.setdefault(root, []).append(report)

    clusters = [
        cluster
        for cluster in grouped.values()
        if len(cluster) >= 2
    ]

    # Stable ordering: largest cluster first, then oldest/lowest report ID.
    clusters.sort(
        key=lambda cluster: (
            -len(cluster),
            min(str(report[0]) for report in cluster),
        )
    )
    return clusters


def summarize_cluster(cluster):
    """Create display-ready statistics for one cluster."""
    if not cluster:
        return {}

    coordinates = [
        _report_coordinates(report)
        for report in cluster
    ]
    coordinates = [point for point in coordinates if point is not None]

    center_lat = (
        sum(point[0] for point in coordinates) / len(coordinates)
        if coordinates else None
    )
    center_lon = (
        sum(point[1] for point in coordinates) / len(coordinates)
        if coordinates else None
    )

    severity_rank = {"Low": 1, "Medium": 2, "High": 3, "Critical": 4}
    highest_severity = max(
        (str(report[6]).title() for report in cluster),
        key=lambda value: severity_rank.get(value, 0),
        default="Unknown",
    )

    distances = []
    if center_lat is not None and center_lon is not None:
        for report in cluster:
            point = _report_coordinates(report)
            if point is not None:
                distances.append(
                    calculate_distance(
                        center_lat, center_lon, point[0], point[1]
                    )
                )

    return {
        "hazard_type": str(cluster[0][2]),
        "report_count": len(cluster),
        "highest_severity": highest_severity,
        "center_latitude": round(center_lat, 6) if center_lat is not None else None,
        "center_longitude": round(center_lon, 6) if center_lon is not None else None,
        "max_distance_from_center_m": round(max(distances), 1) if distances else None,
        "report_ids": [report[0] for report in cluster],
        "locations": sorted({
            str(report[3]) for report in cluster if len(report) > 3 and report[3]
        }),
    }
