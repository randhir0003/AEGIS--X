
from core.duplicate_detector import calculate_distance


def cluster_incidents(reports, radius_m=500):

    clusters = []
    visited = set()

    for i, report in enumerate(reports):

        if i in visited:
            continue

        hazard = report[2]
        latitude = report[4]
        longitude = report[5]

        cluster = [report]
        visited.add(i)

        if latitude is None or longitude is None:
            clusters.append(cluster)
            continue

        # Find nearby related reports
        changed = True

        while changed:
            changed = False

            for j, candidate in enumerate(reports):

                if j in visited:
                    continue

                if candidate[2] != hazard:
                    continue

                if candidate[4] is None or candidate[5] is None:
                    continue

                # Compare against every report already in cluster
                for member in cluster:

                    distance = calculate_distance(
                        member[4],
                        member[5],
                        candidate[4],
                        candidate[5]
                    )

                    if distance <= radius_m:
                        cluster.append(candidate)
                        visited.add(j)
                        changed = True
                        break

        clusters.append(cluster)

    return clusters
