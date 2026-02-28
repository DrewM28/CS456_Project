import math


class Intersection:
    """A node in the road graph (a point where streets connect)."""
    def __init__(self, id: int, lat: float, lon: float, name: str = None):
        self.id = id
        self.lat = lat
        self.lon = lon
        self.name = name

    def __repr__(self):
        return f"Intersection(id={self.id}, lat={self.lat}, lon={self.lon}, name={self.name})"


class Road:
    """A directed edge between two intersections."""
    def __init__(self, fromId: int, toId: int, weight: float, oneWay: bool = False):
        self.fromId = fromId
        self.toId = toId
        self.weight = weight
        self.oneWay = oneWay

    def __repr__(self):
        return f"Road({self.fromId} -> {self.toId}, w={self.weight}, oneWay={self.oneWay})"


class Graph:
    """
    Road network stored as an adjacency matrix so Floyd-Warshall can run on it.
    """
    def __init__(self):
        self.nodes = {}        # id -> Intersection
        self.edges = []        # list of Road
        self.idToIndex = {}    # dbId  -> matrix index
        self.indexToId = []    # matrix index -> dbId
        self.adjMatrix = None

    # ------------------------------------------------------------------ build
    def addNode(self, node: Intersection):
        self.nodes[node.id] = node

    def addEdge(self, edge: Road):
        self.edges.append(edge)

    def buildAdjMatrix(self):
        n = len(self.nodes)
        self.idToIndex = {nid: i for i, nid in enumerate(self.nodes)}
        self.indexToId = list(self.nodes.keys())

        self.adjMatrix = [[math.inf] * n for _ in range(n)]
        for i in range(n):
            self.adjMatrix[i][i] = 0.0

        for edge in self.edges:
            if edge.fromId not in self.idToIndex or edge.toId not in self.idToIndex:
                continue
            i = self.idToIndex[edge.fromId]
            j = self.idToIndex[edge.toId]
            self.adjMatrix[i][j] = min(self.adjMatrix[i][j], edge.weight)
            if not edge.oneWay:
                self.adjMatrix[j][i] = min(self.adjMatrix[j][i], edge.weight)

    # ------------------------------------------------- connected components
    def connectedComponents(self):
        n = len(self.indexToId)
        visited = [False] * n
        components = []

        for start in range(n):
            if visited[start]:
                continue
            stack, comp = [start], []
            visited[start] = True
            while stack:
                idx = stack.pop()
                comp.append(self.indexToId[idx])
                for nb in range(n):
                    if idx != nb and self.adjMatrix[idx][nb] != math.inf and not visited[nb]:
                        visited[nb] = True
                        stack.append(nb)
            components.append(comp)
        return components

    # ----------------------------------------- snap lat/lon to nearest node
    def nearestNode(self, lat: float, lon: float) -> int:
        """Return the node id closest to the given lat/lon (Euclidean approx)."""
        best_id = None
        best_dist = math.inf
        for nid, node in self.nodes.items():
            d = (node.lat - lat) ** 2 + (node.lon - lon) ** 2
            if d < best_dist:
                best_dist = d
                best_id = nid
        return best_id

    # ----------------------------------------- prune to largest component
    def keepLargestComponent(self):
        """Remove all nodes/edges not in the largest connected component."""
        components = self.connectedComponents()
        if not components:
            return
        largest = max(components, key=len)
        keep = set(largest)

        # remove nodes not in the largest component
        self.nodes = {nid: n for nid, n in self.nodes.items() if nid in keep}
        self.edges = [e for e in self.edges
                      if e.fromId in keep and e.toId in keep]

        # rebuild matrix
        self.buildAdjMatrix()


class FloydWarshall:
    """All-pairs shortest paths via Floyd-Warshall."""
    def __init__(self):
        self.dist = None
        self.next = None

    def run(self, graph: Graph, quiet: bool = True):
        self.dist = [row[:] for row in graph.adjMatrix]
        n = len(self.dist)
        self.next = [[None] * n for _ in range(n)]

        for i in range(n):
            for j in range(n):
                if self.dist[i][j] != math.inf and i != j:
                    self.next[i][j] = j

        if not quiet:
            print(f"Running Floyd-Warshall on {n} nodes …")

        for k in range(n):
            if not quiet and k % 50 == 0:
                print(f"  intermediate node {k}/{n}")
            for i in range(n):
                dik = self.dist[i][k]
                if dik == math.inf:
                    continue                       # skip early
                for j in range(n):
                    new = dik + self.dist[k][j]
                    if new < self.dist[i][j]:
                        self.dist[i][j] = new
                        self.next[i][j] = self.next[i][k]

        if not quiet:
            print("Floyd-Warshall complete.")

    # ---- helpers ----------------------------------------------------------
    def distance(self, graph: Graph, nodeA: int, nodeB: int) -> float:
        """Shortest-path distance between two node ids."""
        i = graph.idToIndex[nodeA]
        j = graph.idToIndex[nodeB]
        return self.dist[i][j]

    def getPath(self, uIdx: int, vIdx: int):
        """Return list of matrix indices from uIdx to vIdx."""
        if self.next[uIdx][vIdx] is None:
            return []
        path = [uIdx]
        while uIdx != vIdx:
            uIdx = self.next[uIdx][vIdx]
            path.append(uIdx)
        return path

    def getPathByIds(self, graph: Graph, nodeA: int, nodeB: int):
        """Return list of node *ids* for the shortest path A→B."""
        i = graph.idToIndex[nodeA]
        j = graph.idToIndex[nodeB]
        idx_path = self.getPath(i, j)
        return [graph.indexToId[x] for x in idx_path]
