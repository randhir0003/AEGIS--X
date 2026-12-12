
from core.incident_clustering import cluster_incidents

reports = [
    (1, "Rahul", "Flood", "Vijayawada",
     16.5062, 80.6480, "High", "Waterlogging",
     "Pending", "2026-12-11"),

    (2, "Aman", "Flood", "Vijayawada",
     16.5063, 80.6481, "Medium", "Flood water",
     "Pending", "2026-12-11"),

    (3, "Ravi", "Road Blockage", "Vijayawada",
     16.5070, 80.6490, "High", "Road blocked",
     "Pending", "2026-12-11")
]

clusters = cluster_incidents(reports)

for number, cluster in enumerate(clusters, start=1):
    ids = [report[0] for report in cluster]

    print(f"Incident Cluster {number}:")
    print("Report IDs:", ids)
    print("Total Reports:", len(cluster))
    print()
