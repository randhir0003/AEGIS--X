
from core.road_network import download_city_network
import networkx as nx

graph = download_city_network(
    "Prayagraj, Uttar Pradesh, India"
)

print("\n--- ROAD NETWORK TEST ---")

print("Total Road Nodes:", len(graph.nodes))
print("Total Road Edges:", len(graph.edges))

print(
    "Weakly Connected:",
    nx.is_weakly_connected(graph)
)

print(
    "Strongly Connected:",
    nx.is_strongly_connected(graph)
)

print("\nRoad network loaded successfully!")
