import math


class GreedyRouter:
    """
    Greedy nearest-neighbor routing.
    Uses the pre-computed Floyd-Warshall distance matrix.
    """
    def __init__(self, graph, floyd):
        self.graph = graph
        self.floyd = floyd

    def compute_route(self, start_node: int, stops: list[int]):
        """
        Build a route visiting every stop via nearest-neighbor.
        Returns (ordered_node_ids, total_distance).
        """
        route = [start_node]
        current = start_node
        remaining = list(set(stops))
        total_dist = 0.0

        while remaining:
            best = None
            best_d = math.inf
            for s in remaining:
                d = self.floyd.distance(self.graph, current, s)
                if d < best_d:
                    best_d = d
                    best = s

            if best is None or best_d == math.inf:
                print(f"  [warn] cannot reach any remaining stop from node {current}")
                break

            route.append(best)
            total_dist += best_d
            remaining.remove(best)
            current = best

        return route, total_dist
