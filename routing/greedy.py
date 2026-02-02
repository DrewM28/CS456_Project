class GreedyRouter:
    """
    Greedy routing using nearest-neighbor heuristic.
    Shortest paths computed using Dijkstra.
    """
    def __init__(self, road_graph):
        self.road_graph = road_graph

    def compute_route(self, start_node: int, stops: list[int]):
        route = [start_node]
        current = start_node
        remaining = set(stops)

        while remaining:
            next_stop = min(
                remaining,
                key=lambda n: self.road_graph.dijkstra_distance(current, n)
            )
            route.append(next_stop)
            remaining.remove(next_stop)
            current = next_stop

        return route
