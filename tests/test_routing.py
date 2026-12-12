
import networkx as nx

from core.routing_engine import (
    calculate_route,
    calculate_risk_cost
)

road_network = nx.Graph()

# Add road connections
road_network.add_edge(
    "A", "B",
    risk_cost=calculate_risk_cost(2, "Low")
)

road_network.add_edge(
    "B", "D",
    risk_cost=calculate_risk_cost(2, "Low")
)

road_network.add_edge(
    "A", "C",
    risk_cost=calculate_risk_cost(3, "Low")
)

road_network.add_edge(
    "C", "D",
    risk_cost=calculate_risk_cost(3, "Low")
)

# High-risk road
road_network.add_edge(
    "A", "D",
    risk_cost=calculate_risk_cost(1, "Critical")
)

result = calculate_route(
    road_network,
    "A",
    "D"
)

print("Route Status:", result["status"])
print("Recommended Route:", result["route"])
print("Total Route Cost:", result["total_cost"])