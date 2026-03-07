"""
routing/graphSetup.py

Thin convenience wrapper — all core classes now live in routing.graph
and db.repositories.map_repo.  Import from there.
This file is kept so existing imports don't break.
"""

from routing.graph import Intersection, Road, Graph   # re-export
from db.repositories.map_repo import MapRepository
from db.connection import get_connection


def loadGraphFromBoxes(boxes):
    """Load a Graph from a list of small (minLat,maxLat,minLon,maxLon) boxes."""
    conn = get_connection()
    repo = MapRepository(conn)
    graph = repo.load_graph_multibox(boxes)
    conn.close()
    return graph


# ---- quick smoke-test when run directly --------------------------------
if __name__ == "__main__":
    from models.packageMaker import make_random_packages, get_point_boxes

    packages = make_random_packages(5, seed=42)
    boxes = get_point_boxes(packages)
    print(f"Boxes: {len(boxes)}")

    graph = loadGraphFromBoxes(boxes)
    print(f"Nodes: {len(graph.nodes)}  Edges: {len(graph.edges)}")

    components = graph.connectedComponents()
    print(f"Connected components: {len(components)}")
    for idx, comp in enumerate(components[:5], 1):
        print(f"  Component {idx}: size={len(comp)}")

    # Quick A* test between two arbitrary nodes
    node_ids = list(graph.nodes.keys())
    if len(node_ids) >= 2:
        dist, path = graph.astar(node_ids[0], node_ids[1], False)
        print(f"A* test: {node_ids[0]} -> {node_ids[1]}  dist={dist:.4f}  hops={len(path)}")