import networkx as nx

class RoadGraph:
    def __init__(self, nx_graph):
        self.graph = nx_graph

    # ---------- Dijkstra ----------
    def dijkstra_distance(self, source: int, target: int) -> float:
        return nx.single_source_dijkstra_path_length(
            self.graph, source, weight="length"
        )[target]

    def dijkstra_path(self, source: int, target: int):
        return nx.dijkstra_path(
            self.graph, source, target, weight="length"
        )

    # ---------- Floyd-Warshall ----------
    def floyd_warshall_all_pairs(self):
        return dict(nx.floyd_warshall(self.graph, weight="length"))
