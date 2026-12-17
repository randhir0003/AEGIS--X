
from core.road_network import download_city_network
from core.routing_engine import calculate_real_route

print("Loading Prayagraj road network...")

graph = download_city_network(
    "Prayagraj, Uttar Pradesh, India"
)

result = calculate_real_route(
    graph,
    25.4358, 81.8463,
    25.4484, 81.8330,
    reports=[]
)

print("\n--- REAL ROUTING TEST ---")
print("Status:", result["status"])

if result["status"] == "Route Found":

    print("Distance:", result["distance_m"], "metres")
    print("Risk Cost:", result["total_risk_cost"])
    print("Road Nodes:", len(result["route"]))

    print(
        "Alternative Routes:",
        len(result["alternative_routes"])
    )

    for i, route in enumerate(
        result["alternative_routes"], start=1
    ):
        print(f"\nRoute {i}")
        print("Distance:", route["distance_m"], "metres")
        print("Risk Cost:", route["risk_cost"])

else:
    print("No route available.")
