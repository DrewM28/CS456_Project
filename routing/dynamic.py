from functools import lru_cache

class DPRouter:
    """
    Dynamic programming routing using Floyd–Warshall
    for all-pairs shortest paths.
    """
    def __init__(self, road_graph):
        self.road_graph = road_graph
        self.dist = None

    def _precompute_distances(self):
        if self.dist is None:
            self.dist = self.road_graph.floyd_warshall_all_pairs()

    def compute_route(self, start_node: int, stops: list[int]):
        self._precompute_distances()

        nodes = [start_node] + stops
        n = len(nodes)

        @lru_cache(None)
        def dp(mask, pos):
            if mask == (1 << n) - 1:
                return 0

            best = float("inf")
            for nxt in range(n):
                if not mask & (1 << nxt):
                    cost = (
                        self.dist[nodes[pos]][nodes[nxt]] +
                        dp(mask | (1 << nxt), nxt)
                    )
                    best = min(best, cost)
            return best

        dp(1, 0)
        return "Optimal DP route reconstruction not implemented (skeleton)"
