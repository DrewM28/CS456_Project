# main.py
import time
from db.connection import get_connection
from db.repositories.map_repo import MapRepository
from models.packageMaker import make_random_packages, get_point_boxes
from experiments import (
    experiment_truck,
    experiment_single_bike,
    experiment_multiple_bikes,
)

NUM_PACKAGES = 5
RANDOM_SEED  = 42      # reproducible results


def main():
    # 1. Generate random packages
    packages = make_random_packages(NUM_PACKAGES, seed=RANDOM_SEED)
    boxes = get_point_boxes(packages)
    print(f"Generated {len(packages)} packages  ->  {len(boxes)} small boxes")
    for p in packages:
        print(f"  {p}")

    # 2. Load the road graph from many small neighbourhood boxes
    print("\nLoading graph from database ...")
    t0 = time.perf_counter()
    conn = get_connection()
    repo = MapRepository(conn)
    graph = repo.load_graph_multibox(boxes)
    conn.close()

    n = len(graph.nodes)
    print(f"Graph: {n} nodes, {len(graph.edges)} edges")

    components = graph.connectedComponents()
    print(f"Connected components: {len(components)}")
    for idx, comp in enumerate(components[:5], 1):
        print(f"  Component {idx}: {len(comp)} nodes")

    # Keep only the largest connected component
    if len(components) > 1:
        graph.keepLargestComponent()
        n = len(graph.nodes)
        print(f"After pruning to largest component: {n} nodes, {len(graph.edges)} edges")

    print(f"Graph loaded in {time.perf_counter() - t0:.2f}s")

    # Print the graph
    # graph.printGraph()
    graph.exportGraph("graph_output.txt")

    # 3. Experiments (A* runs on-demand — no precomputation needed)
    experiment_truck(graph, packages)
    experiment_single_bike(graph, packages)
    experiment_multiple_bikes(graph, packages)


if __name__ == "__main__":
    main()