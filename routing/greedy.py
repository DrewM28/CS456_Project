import math


class GreedyRouter:
    """
    Greedy nearest-neighbor routing.
    Uses Greedy Best-First Search for on-demand shortest-path queries
    (expands by heuristic h(n) only — fast but not necessarily optimal).
    """
    def __init__(self, graph):
        self.graph = graph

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
                d = self.graph.greedy_bestfirst_distance(current, s, False)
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
