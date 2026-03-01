import math
from functools import lru_cache


MAX_DP_STOPS = 16  # Held-Karp is O(2^n * n^2); keep n ≤ 16 to stay feasible


class DPRouter:
    """
    Exact (Held-Karp style) DP routing using
    A* for pairwise shortest-path distances.
    WARNING: exponential in len(stops) — keep stops ≤ MAX_DP_STOPS.
    """
    def __init__(self, graph):
        self.graph = graph

    def compute_route(self, start_node: int, stops: list[int]):
        nodes = [start_node] + list(set(stops))
        n = len(nodes)

        if n > MAX_DP_STOPS:
            print(f"  [DP] {n} nodes exceeds limit {MAX_DP_STOPS} — skipping "
                  f"(would need 2^{n} = {2**n:,} states)")
            return [start_node], 0.0

        # pre-compute small n×n cost table using A* (quiet mode)
        cost = [[0.0] * n for _ in range(n)]
        for a in range(n):
            for b in range(n):
                if a != b:
                    cost[a][b] = self.graph.astar_distance(nodes[a], nodes[b], True)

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
