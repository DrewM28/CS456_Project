# main.py
import time
from db.connection import get_connection
from db.repositories.map_repo import MapRepository
from models.packageMaker import make_random_packages, get_point_boxes
from routing.graph import FloydWarshall
from experiments import (
    experiment_truck,
    experiment_single_bike,
    experiment_multiple_bikes,
)

NUM_PACKAGES = 5       # keep small so FW matrix stays manageable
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
    conn = get_connection()
    repo = MapRepository(conn)
    graph = repo.load_graph_multibox(boxes)
    conn.close()

    graph.buildAdjMatrix()
    n = len(graph.nodes)
    print(f"Graph: {n} nodes, {len(graph.edges)} edges")

    components = graph.connectedComponents()
    print(f"Connected components: {len(components)}")
    for idx, comp in enumerate(components[:5], 1):
        print(f"  Component {idx}: {len(comp)} nodes")

    # Keep only the largest connected component for Floyd-Warshall
    if len(components) > 1:
        graph.keepLargestComponent()
        n = len(graph.nodes)
        print(f"After pruning to largest component: {n} nodes, {len(graph.edges)} edges")

    if n > 1500:
        print(f"\n*** WARNING: {n} nodes — Floyd-Warshall O(n³) will be slow. ***")
        print("*** Consider generating packages in a smaller area.          ***\n")

    # 3. Run Floyd-Warshall
    print(f"\nRunning Floyd-Warshall on {n}×{n} matrix ...")
    t0 = time.perf_counter()
    fw = FloydWarshall()
    fw.run(graph, quiet=False)
    print(f"Floyd-Warshall done in {time.perf_counter() - t0:.2f}s")

    # 4. Experiments
    experiment_truck(graph, fw, packages)
    experiment_single_bike(graph, fw, packages)
    experiment_multiple_bikes(graph, fw, packages)


if __name__ == "__main__":
    main()