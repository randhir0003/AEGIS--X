
from pathlib import Path
import re
import osmnx as ox

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)


def download_city_network(city_name, force_download=False):

    # Create a safe filename for each city
    city_slug = re.sub(
        r"[^a-z0-9]+",
        "_",
        city_name.lower()
    ).strip("_")

    graph_path = DATA_DIR / f"{city_slug}_drive.graphml"

    # Reuse previously downloaded road network
    if graph_path.exists() and not force_download:
        print(f"Loading saved road network for {city_name}...")
        return ox.io.load_graphml(graph_path)

    print(f"Downloading road network for {city_name}...")

    graph = ox.graph.graph_from_place(
        city_name,
        network_type="drive",
        simplify=True
    )

    ox.io.save_graphml(
        graph,
        filepath=graph_path
    )

    print("Download successful!")
    print("Nodes:", len(graph.nodes))
    print("Edges:", len(graph.edges))
    print("Saved at:", graph_path)

    return graph


if __name__ == "__main__":
    download_city_network(
        "Prayagraj, Uttar Pradesh, India"
    )
