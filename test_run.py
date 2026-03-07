"""Quick single-run test of the experiment pipeline."""
import time
from db.connection import get_connection
from db.repositories.map_repo import MapRepository
from models.packageMaker import (
    make_random_packages, make_long_distance_packages,
    MIN_LAT, MAX_LAT, MIN_LON, MAX_LON,
)
from experiments import run_all_experiments, export_to_excel

padding = 0.01
print("Loading graph...")
t0 = time.perf_counter()
conn = get_connection()
repo = MapRepository(conn)
graph = repo.load_graph(
    minLat=MIN_LAT - padding, maxLat=MAX_LAT + padding,
    minLon=MIN_LON - padding, maxLon=MAX_LON + padding,
)
conn.close()
print(f"Graph: {len(graph.nodes)} nodes in {time.perf_counter() - t0:.1f}s")

comps = graph.connectedComponents()
if len(comps) > 1:
    graph.keepLargestComponent()
    print(f"Pruned to {len(graph.nodes)} nodes")

std = make_random_packages(7, seed=42)
lng = make_long_distance_packages(7, min_km=10.0, seed=42)
print(f"Std packages: {len(std)}, Long-distance packages: {len(lng)}")

rows = run_all_experiments(graph, std, lng, run_id=1, seed=42)
export_to_excel(rows, "test_results.xlsx")
print(f"Done! {len(rows)} result rows written.")
