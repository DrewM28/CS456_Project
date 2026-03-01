import math
from functools import lru_cache


class DPRouter:
    """
    Exact (Held-Karp style) DP routing using
    A* for pairwise shortest-path distances.
    WARNING: exponential in len(stops) — keep stops ≤ ~18.
    """
    def __init__(self, graph):
        self.graph = graph

    def compute_route(self, start_node: int, stops: list[int]):
        nodes = [start_node] + list(set(stops))
        n = len(nodes)

        # pre-compute small n×n cost table using A*
        cost = [[0.0] * n for _ in range(n)]
        for a in range(n):
            for b in range(n):
                if a != b:
                    cost[a][b] = self.graph.astar_distance(nodes[a], nodes[b], False)

        @lru_cache(maxsize=None)
        def dp(mask, pos):
            if mask == (1 << n) - 1:
                return 0.0, ()
            best_d = math.inf
            best_seq = ()
            for nxt in range(n):
                if mask & (1 << nxt):
                    continue
                d = cost[pos][nxt]
                rest_d, rest_seq = dp(mask | (1 << nxt), nxt)
                total = d + rest_d
                if total < best_d:
                    best_d = total
                    best_seq = (nxt,) + rest_seq
            return best_d, best_seq

        total_dist, order = dp(1, 0)  # mask=1 means node 0 (start) visited
        route = [start_node] + [nodes[i] for i in order]
        return route, total_dist
