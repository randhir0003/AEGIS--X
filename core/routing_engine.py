"""AEGIS-X Phase 5: evidence-aware, risk-aware road routing.

This is a prototype decision-support engine. Hazard proximity and severity
multipliers are heuristics, not validated safety measurements.
"""
import networkx as nx
import osmnx as ox

from core.duplicate_detector import calculate_distance

# Prototype configuration. Tune only after validation with representative data.
HAZARD_RADIUS_M = 600
MAX_ROUTE_CANDIDATES = 20
SEVERITY_FACTORS = {
    "Low": 1,
    "Medium": 4,
    "High": 15,
    "Critical": 100,
}
SEVERITY_RANK = {"Low": 1, "Medium": 2, "High": 3, "Critical": 4}


def _valid_report_coordinates(report):
    try:
        lat, lon = float(report[4]), float(report[5])
    except (TypeError, ValueError, IndexError):
        return None
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        return None
    if lat == 0 and lon == 0:
        return None
    return lat, lon


def _edge_sample_coordinates(graph, u, v, edge, samples=15):
    """Return sampled (lat, lon) points along an OSM edge geometry."""
    geometry = edge.get("geometry")
    if geometry is not None and hasattr(geometry, "interpolate"):
        try:
            points = [
                geometry.interpolate(i / (samples - 1), normalized=True)
                for i in range(samples)
            ]
            return [(point.y, point.x) for point in points]
        except Exception:
            pass

    return [
        (graph.nodes[u]["y"], graph.nodes[u]["x"]),
        (graph.nodes[v]["y"], graph.nodes[v]["x"]),
    ]


def _report_distance_to_edge(graph, u, v, edge, report_lat, report_lon):
    points = _edge_sample_coordinates(graph, u, v, edge)
    return min(
        calculate_distance(lat, lon, report_lat, report_lon)
        for lat, lon in points
    )


def _best_parallel_edge(graph, u, v, weight="risk_cost"):
    options = graph.get_edge_data(u, v) or {}
    if not options:
        return None
    return min(
        options.values(),
        key=lambda data: data.get(weight, data.get("length", 1)),
    )


def apply_hazard_risks(graph, reports, radius_m=HAZARD_RADIUS_M):
    """Mutate graph edges with proximity-based severity penalties."""
    valid_reports = []
    for report in reports or []:
        coords = _valid_report_coordinates(report)
        if coords is not None:
            valid_reports.append((report, coords[0], coords[1]))

    for u, v, key, edge in graph.edges(keys=True, data=True):
        highest_severity = "Low"
        highest_factor = SEVERITY_FACTORS["Low"]

        for report, hazard_lat, hazard_lon in valid_reports:
            distance = _report_distance_to_edge(
                graph, u, v, edge, hazard_lat, hazard_lon
            )
            severity = str(report[6]).title()
            factor = SEVERITY_FACTORS.get(severity, 1)

            if distance <= radius_m and factor > highest_factor:
                highest_factor = factor
                highest_severity = severity

        length = max(float(edge.get("length", 1)), 1.0)
        edge["risk_level"] = highest_severity
        edge["risk_factor"] = highest_factor
        edge["risk_cost"] = length * highest_factor

    return graph


def get_nearest_road_node(graph, latitude, longitude):
    return ox.distance.nearest_nodes(
        graph, X=float(longitude), Y=float(latitude)
    )


def _make_routing_graph(graph):
    """Collapse OSM MultiDiGraph parallel edges to the least-risk directed edge."""
    route_graph = nx.DiGraph()
    route_graph.add_nodes_from(graph.nodes(data=True))

    for u, v, data in graph.edges(data=True):
        edge_cost = float(data.get("risk_cost", data.get("length", 1)))
        if (
            not route_graph.has_edge(u, v)
            or edge_cost < route_graph[u][v]["risk_cost"]
        ):
            route_graph.add_edge(
                u,
                v,
                risk_cost=edge_cost,
                length=float(data.get("length", 0)),
            )
    return route_graph


def find_alternative_routes(
    graph, source, destination, k=3, candidate_pool=MAX_ROUTE_CANDIDATES
):
    """Generate several low-risk candidate paths; preserve one-way directions."""
    route_graph = _make_routing_graph(graph)
    candidates = []

    try:
        path_generator = nx.shortest_simple_paths(
            route_graph, source, destination, weight="risk_cost"
        )
        for path in path_generator:
            if path not in candidates:
                candidates.append(path)
            if len(candidates) >= max(k, candidate_pool):
                break
    except (nx.NetworkXNoPath, nx.NodeNotFound):
        return []

    return candidates


def analyze_route_hazard_exposure(
    graph, route, reports, radius_m=HAZARD_RADIUS_M
):
    """Calculate approximate exposure on each road segment in a route."""
    valid_reports = []
    for report in reports or []:
        coords = _valid_report_coordinates(report)
        if coords is not None:
            valid_reports.append((report, coords[0], coords[1]))

    affected_segments = 0
    nearby_reports = set()
    highest_severity = "Low"
    severity_weighted_burden = 0
    critical_segments = 0
    segment_details = []

    for u, v in zip(route[:-1], route[1:]):
        edge = _best_parallel_edge(graph, u, v)
        if edge is None:
            continue

        segment_severities = []
        segment_report_ids = []

        for report, hazard_lat, hazard_lon in valid_reports:
            distance = _report_distance_to_edge(
                graph, u, v, edge, hazard_lat, hazard_lon
            )
            if distance <= radius_m:
                severity = str(report[6]).title()
                segment_severities.append(severity)
                segment_report_ids.append(report[0])
                nearby_reports.add(report[0])

        if segment_severities:
            affected_segments += 1
            segment_severity = max(
                segment_severities,
                key=lambda value: SEVERITY_RANK.get(value, 0),
            )
            segment_factor = SEVERITY_FACTORS.get(segment_severity, 1)
            severity_weighted_burden += segment_factor

            if segment_severity == "Critical":
                critical_segments += 1
            if (
                SEVERITY_RANK.get(segment_severity, 0)
                > SEVERITY_RANK.get(highest_severity, 0)
            ):
                highest_severity = segment_severity

            segment_details.append({
                "u": u,
                "v": v,
                "severity": segment_severity,
                "report_ids": segment_report_ids,
            })

    total_segments = max(len(route) - 1, 0)
    exposure_percentage = (
        affected_segments / total_segments * 100
        if total_segments else 0.0
    )

    return {
        "total_segments": total_segments,
        "affected_segments": affected_segments,
        "nearby_reports": len(nearby_reports),
        "highest_severity": highest_severity,
        "exposure_percentage": round(exposure_percentage, 2),
        "severity_weighted_burden": severity_weighted_burden,
        "critical_segments": critical_segments,
        "segment_details": segment_details,
    }


def _normalize(value, values):
    low, high = min(values), max(values)
    if high == low:
        # Equal alternatives receive a neutral score, not a misleading zero.
        return 50.0
    return ((value - low) / (high - low)) * 100.0


def calculate_route_score(alternative_routes):
    """Rank candidates: hazard burden 60%, risk cost 25%, distance 15%."""
    if not alternative_routes:
        return []

    distances = [route["distance_m"] for route in alternative_routes]
    risk_costs = [route["risk_cost"] for route in alternative_routes]
    burdens = [
        route["hazard_analysis"]["severity_weighted_burden"]
        for route in alternative_routes
    ]

    for route in alternative_routes:
        distance_score = _normalize(route["distance_m"], distances)
        risk_score = _normalize(route["risk_cost"], risk_costs)
        exposure_score = _normalize(
            route["hazard_analysis"]["severity_weighted_burden"], burdens
        )

        final_score = (
            distance_score * 0.15
            + risk_score * 0.25
            + exposure_score * 0.60
        )
        route["distance_score"] = round(distance_score, 2)
        route["risk_score"] = round(risk_score, 2)
        route["exposure_score"] = round(exposure_score, 2)
        route["recommendation_score"] = round(final_score, 2)

    return sorted(
        alternative_routes,
        key=lambda route: (
            route["recommendation_score"],
            route["hazard_analysis"]["severity_weighted_burden"],
            route["risk_cost"],
            route["distance_m"],
        ),
    )


def _edge_set(path):
    return set(zip(path[:-1], path[1:]))


def _select_diverse_routes(scored_routes, k=3, max_overlap=0.85):
    """Prefer top-ranked routes that are not near-identical to each other."""
    selected = []
    selected_edge_sets = []

    for candidate in scored_routes:
        candidate_edges = _edge_set(candidate["route"])
        sufficiently_different = True

        for existing_edges in selected_edge_sets:
            denominator = max(
                min(len(candidate_edges), len(existing_edges)), 1
            )
            overlap = len(candidate_edges & existing_edges) / denominator
            if overlap > max_overlap:
                sufficiently_different = False
                break

        if sufficiently_different:
            selected.append(candidate)
            selected_edge_sets.append(candidate_edges)

        if len(selected) == k:
            return selected

    # If the network has few possible paths, fill with the best remaining.
    for candidate in scored_routes:
        if candidate not in selected:
            selected.append(candidate)
        if len(selected) == k:
            break

    return selected


def diagnose_reports_against_route(graph, route, reports):
    """Return approximate distance from each geocoded report to a route."""
    diagnostics = []
    route_edges = []

    for u, v in zip(route[:-1], route[1:]):
        edge = _best_parallel_edge(graph, u, v)
        if edge is not None:
            route_edges.append((u, v, edge))

    for report in reports or []:
        coords = _valid_report_coordinates(report)
        if coords is None:
            continue
        report_lat, report_lon = coords
        nearest_distance = None
        nearest_edge = None

        for u, v, edge in route_edges:
            distance = _report_distance_to_edge(
                graph, u, v, edge, report_lat, report_lon
            )
            if nearest_distance is None or distance < nearest_distance:
                nearest_distance = distance
                nearest_edge = (u, v)

        diagnostics.append({
            "report_id": report[0],
            "hazard_type": report[2],
            "location": report[3],
            "severity": report[6],
            "latitude": report_lat,
            "longitude": report_lon,
            "nearest_route_distance_m": (
                round(nearest_distance, 2)
                if nearest_distance is not None else None
            ),
            "within_600m": (
                nearest_distance <= HAZARD_RADIUS_M
                if nearest_distance is not None else False
            ),
            "nearest_edge": (
                f"{nearest_edge[0]} -> {nearest_edge[1]}"
                if nearest_edge is not None else "Not found"
            ),
        })

    return diagnostics


def _build_route_record(graph, path, reports):
    distance_m = 0.0
    risk_cost = 0.0

    for u, v in zip(path[:-1], path[1:]):
        edge = _best_parallel_edge(graph, u, v)
        if edge is None:
            continue
        distance_m += float(edge.get("length", 0))
        risk_cost += float(edge.get(
            "risk_cost", edge.get("length", 1)
        ))

    coordinates = [
        (graph.nodes[node]["y"], graph.nodes[node]["x"])
        for node in path
    ]

    return {
        "route": path,
        "distance_m": round(distance_m, 2),
        "risk_cost": round(risk_cost, 2),
        "coordinates": coordinates,
        "hazard_analysis": analyze_route_hazard_exposure(
            graph, path, reports, radius_m=HAZARD_RADIUS_M
        ),
    }


def calculate_real_route(
    graph, start_lat, start_lon, end_lat, end_lon, reports=None
):
    """Calculate hazard-aware route and ranked alternatives."""
    reports = reports or []

    try:
        apply_hazard_risks(graph, reports, radius_m=HAZARD_RADIUS_M)

        source = get_nearest_road_node(graph, start_lat, start_lon)
        destination = get_nearest_road_node(graph, end_lat, end_lon)

        candidate_paths = find_alternative_routes(
            graph,
            source,
            destination,
            k=3,
            candidate_pool=MAX_ROUTE_CANDIDATES,
        )

        route_records = [
            _build_route_record(graph, path, reports)
            for path in candidate_paths
        ]

        scored_candidates = calculate_route_score(route_records)
        alternative_routes = _select_diverse_routes(scored_candidates, k=3)

        if not alternative_routes:
            return {
                "status": "No Route Found",
                "route": [],
                "distance_m": None,
                "total_risk_cost": None,
                "coordinates": [],
                "snapped_start": None,
                "snapped_destination": None,
                "alternative_routes": [],
                "hazard_analysis": None,
                "hazard_diagnostics": [],
            }

        recommended = alternative_routes[0]
        route = recommended["route"]

        return {
            "status": "Route Found",
            "route": route,
            "distance_m": recommended["distance_m"],
            "total_risk_cost": recommended["risk_cost"],
            "coordinates": recommended["coordinates"],
            "snapped_start": [
                graph.nodes[source]["y"], graph.nodes[source]["x"]
            ],
            "snapped_destination": [
                graph.nodes[destination]["y"],
                graph.nodes[destination]["x"],
            ],
            "alternative_routes": alternative_routes,
            "hazard_analysis": recommended["hazard_analysis"],
            "hazard_diagnostics": diagnose_reports_against_route(
                graph, route, reports
            ),
        }

    except (nx.NetworkXNoPath, nx.NodeNotFound):
        return {
            "status": "No Route Found",
            "route": [],
            "distance_m": None,
            "total_risk_cost": None,
            "coordinates": [],
            "snapped_start": None,
            "snapped_destination": None,
            "alternative_routes": [],
            "hazard_analysis": None,
            "hazard_diagnostics": [],
        }
