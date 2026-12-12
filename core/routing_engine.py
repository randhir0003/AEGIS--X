
import networkx as nx

from core.duplicate_detector import calculate_distance


def calculate_risk_cost(distance, risk_level):

    risk_penalties = {
        "Low": 1,
        "Medium": 3,
        "High": 10,
        "Critical": 1000
    }

    penalty = risk_penalties.get(risk_level, 1)

    return distance * penalty


def add_hazard_risks(graph, reports, radius_m=300):
    """
    Apply nearby database hazard reports to road edges.
    Demo graph nodes must contain latitude and longitude.
    """

    for u, v, edge in graph.edges(data=True):

        lat1 = graph.nodes[u]["latitude"]
        lon1 = graph.nodes[u]["longitude"]

        lat2 = graph.nodes[v]["latitude"]
        lon2 = graph.nodes[v]["longitude"]

        midpoint_lat = (lat1 + lat2) / 2
        midpoint_lon = (lon1 + lon2) / 2

        matched_severities = []

        for report in reports:

            hazard_lat = report[4]
            hazard_lon = report[5]
            severity = report[6]

            if hazard_lat is None or hazard_lon is None:
                continue

            distance = calculate_distance(
                midpoint_lat,
                midpoint_lon,
                hazard_lat,
                hazard_lon
            )

            if distance <= radius_m:
                matched_severities.append(severity)

        severity_order = {
            "Low": 1,
            "Medium": 2,
            "High": 3,
            "Critical": 4
        }

        highest_risk = max(
            matched_severities,
            key=lambda level: severity_order.get(level, 0),
            default="Low"
        )

        edge["risk_level"] = highest_risk

        edge["risk_cost"] = calculate_risk_cost(
            edge["distance"],
            highest_risk
        )

    return graph


def calculate_route(graph, source, destination):

    try:
        route = nx.shortest_path(
            graph,
            source=source,
            target=destination,
            weight="risk_cost"
        )

        total_cost = nx.shortest_path_length(
            graph,
            source=source,
            target=destination,
            weight="risk_cost"
        )

        return {
            "route": route,
            "total_cost": total_cost,
            "status": "Route Found"
        }

    except nx.NetworkXNoPath:
        return {
            "route": [],
            "total_cost": None,
            "status": "No Safe Route Found"
        }

    except nx.NodeNotFound:
        return {
            "route": [],
            "total_cost": None,
            "status": "Invalid Location"
        }
