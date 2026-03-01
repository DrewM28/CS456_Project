# main.py
import time
from db.connection import get_connection
from db.repositories.map_repo import MapRepository
from models.packageMaker import (
    make_random_packages,
    make_long_distance_packages,
    get_bounding_box,
    MIN_LAT, MAX_LAT, MIN_LON, MAX_LON,
)
from experiments import run_all_experiments, export_to_excel

NUM_PACKAGES = 7
NUM_RUNS     = 10
BASE_SEED    = 1        # seeds will be 1, 2, ..., NUM_RUNS
MIN_KM       = 10.0     # minimum pickup-dropoff distance for Exp 2


def main():
    # 1. Load the graph ONCE using the full package-generation bounds
    padding = 0.01
    print("Loading graph from database (full bounds) ...")
    t0 = time.perf_counter()
    conn = get_connection()
    repo = MapRepository(conn)
    graph = repo.load_graph(
        minLat=MIN_LAT - padding, maxLat=MAX_LAT + padding,
        minLon=MIN_LON - padding, maxLon=MAX_LON + padding,
    )
    conn.close()

    n = len(graph.nodes)
    print(f"Graph: {n} nodes, {len(graph.edges)} edges")

    components = graph.connectedComponents()
    if len(components) > 1:
        graph.keepLargestComponent()
        n = len(graph.nodes)
        print(f"After pruning to largest component: {n} nodes, {len(graph.edges)} edges")

    print(f"Graph loaded in {time.perf_counter() - t0:.2f}s\n")

    # 2. Run experiments with different seeds
    all_rows = []
    for run_id in range(1, NUM_RUNS + 1):
        seed = BASE_SEED + run_id - 1
        print(f"{'='*60}")
        print(f"  RUN {run_id}/{NUM_RUNS}   (seed={seed})")
        print(f"{'='*60}")

        std_packages  = make_random_packages(NUM_PACKAGES, seed=seed)
        long_packages = make_long_distance_packages(
            NUM_PACKAGES, min_km=MIN_KM, seed=seed
        )

        print(f"  Standard packages ({len(std_packages)}):")
        for p in std_packages:
            print(f"    {p}")
        print(f"  Long-distance packages ({len(long_packages)}):")
        for p in long_packages:
            print(f"    {p}")

        rows = run_all_experiments(
            graph, std_packages, long_packages,
            run_id=run_id, seed=seed,
        )
        all_rows.extend(rows)

    # 3. Export everything to Excel
    export_to_excel(all_rows, filename="experiment_results.xlsx")
    print(f"\nAll {NUM_RUNS} runs complete.  Total result rows: {len(all_rows)}")


if __name__ == "__main__":
    main()