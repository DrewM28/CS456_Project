import math
import heapq


def _haversine(lat1, lon1, lat2, lon2):
    """Great-circle distance in km between two lat/lon points."""
    R = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat / 2) ** 2
         + math.cos(math.radians(lat1))
         * math.cos(math.radians(lat2))
         * math.sin(dlon / 2) ** 2)
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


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
    Road network stored as an adjacency list for efficient A* search.
    """
    def __init__(self):
        self.nodes = {}        # id -> Intersection
        self.edges = []        # list of Road (kept for bookkeeping)
        self.adj = {}          # id -> list of (neighbor_id, weight)

    # ------------------------------------------------------------------ build
    def addNode(self, node: Intersection):
        self.nodes[node.id] = node
        if node.id not in self.adj:
            self.adj[node.id] = []

    def addEdge(self, edge: Road):
        self.edges.append(edge)
        if edge.fromId not in self.adj:
            self.adj[edge.fromId] = []
        if edge.toId not in self.adj:
            self.adj[edge.toId] = []

        self.adj[edge.fromId].append((edge.toId, edge.weight))
        if not edge.oneWay:
            self.adj[edge.toId].append((edge.fromId, edge.weight))

    # ------------------------------------------------- print graph summary
    def printGraph(self, max_nodes=20, max_edges_per_node=5):
        """Print a readable summary of the graph to console."""
        n = len(self.nodes)
        e = len(self.edges)
        print(f"\n{'='*60}")
        print(f"  Graph: {n} nodes, {e} edges")
        print(f"{'='*60}")

        shown = 0
        for nid, node in self.nodes.items():
            if shown >= max_nodes:
                print(f"  ... and {n - shown} more nodes")
                break
            neighbors = self.adj.get(nid, [])
            name = node.name or "unnamed"
            print(f"  [{nid}] {name}  ({node.lat:.6f}, {node.lon:.6f})  -> {len(neighbors)} neighbors")
            for nb_id, weight in neighbors[:max_edges_per_node]:
                nb_node = self.nodes.get(nb_id)
                nb_name = nb_node.name if nb_node and nb_node.name else nb_id
                print(f"        -> {nb_name} ({nb_id})  weight={weight:.4f}")
            if len(neighbors) > max_edges_per_node:
                print(f"        ... and {len(neighbors) - max_edges_per_node} more edges")
            shown += 1

        print(f"{'='*60}\n")

    # ------------------------------------------------- export graph to file
    def exportGraph(self, filepath="graph_output.txt"):
        """Write the full graph (all nodes, edges, heuristic values) to a text file."""
        n = len(self.nodes)
        e = len(self.edges)
        node_list = list(self.nodes.keys())

        with open(filepath, "w") as f:
            f.write(f"{'='*80}\n")
            f.write(f"  GRAPH EXPORT  —  {n} nodes, {e} edges\n")
            f.write(f"{'='*80}\n\n")

            # --- Nodes ---
            f.write(f"NODES ({n}):\n")
            f.write(f"{'-'*80}\n")
            for nid, node in self.nodes.items():
                name = node.name or "unnamed"
                neighbors = self.adj.get(nid, [])
                f.write(f"  [{nid}] {name}  lat={node.lat:.8f}  lon={node.lon:.8f}  "
                        f"neighbors={len(neighbors)}\n")
            f.write(f"\n")

            # --- Adjacency list with heuristic ---
            f.write(f"ADJACENCY LIST WITH HEURISTIC:\n")
            f.write(f"{'-'*80}\n")
            for nid, node in self.nodes.items():
                name = node.name or "unnamed"
                neighbors = self.adj.get(nid, [])
                f.write(f"\n  [{nid}] {name}  ({node.lat:.6f}, {node.lon:.6f})\n")
                if not neighbors:
                    f.write(f"      (no outgoing edges)\n")
                for nb_id, weight in neighbors:
                    nb_node = self.nodes.get(nb_id)
                    nb_name = nb_node.name if nb_node and nb_node.name else str(nb_id)
                    h = _haversine(node.lat, node.lon, nb_node.lat, nb_node.lon) if nb_node else 0.0
                    f.write(f"      -> [{nb_id}] {nb_name}  "
                            f"edge_weight={weight:.6f}  "
                            f"heuristic={h:.6f} km\n")

            # --- Edge list ---
            f.write(f"\n{'='*80}\n")
            f.write(f"EDGE LIST ({e} edges):\n")
            f.write(f"{'-'*80}\n")
            f.write(f"  {'FROM':>8}  {'TO':>8}  {'WEIGHT':>10}  {'ONE-WAY':>7}  {'HEURISTIC':>10}\n")
            for edge in self.edges:
                n1 = self.nodes.get(edge.fromId)
                n2 = self.nodes.get(edge.toId)
                h = _haversine(n1.lat, n1.lon, n2.lat, n2.lon) if (n1 and n2) else 0.0
                f.write(f"  {edge.fromId:>8}  {edge.toId:>8}  {edge.weight:>10.6f}  "
                        f"{'yes' if edge.oneWay else 'no':>7}  {h:>10.6f}\n")

        print(f"Graph exported to {filepath}  ({n} nodes, {e} edges)")

    # ------------------------------------------------- connected components
    def connectedComponents(self):
        visited = set()
        components = []
        for nid in self.nodes:
            if nid in visited:
                continue
            stack, comp = [nid], []
            visited.add(nid)
            while stack:
                cur = stack.pop()
                comp.append(cur)
                for nb, _ in self.adj.get(cur, []):
                    if nb not in visited and nb in self.nodes:
                        visited.add(nb)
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

        self.nodes = {nid: n for nid, n in self.nodes.items() if nid in keep}
        self.edges = [e for e in self.edges
                      if e.fromId in keep and e.toId in keep]
        # Rebuild adjacency list
        self.adj = {nid: [] for nid in self.nodes}
        for e in self.edges:
            self.adj[e.fromId].append((e.toId, e.weight))
            if not e.oneWay:
                self.adj[e.toId].append((e.fromId, e.weight))

    # ========================================================== A* search
    def _heuristic(self, nodeA: int, nodeB: int) -> float:
        """Haversine distance heuristic (admissible — never overestimates)."""
        a = self.nodes[nodeA]
        b = self.nodes[nodeB]
        return _haversine(a.lat, a.lon, b.lat, b.lon)

    def astar(self, start: int, goal: int, quiet: bool = True):
        """
        A* shortest path from start to goal.
        Returns (distance, path_as_list_of_node_ids).
        Returns (math.inf, []) if no path exists.
        """
        if not quiet:
            start_name = self.nodes[start].name or start
            goal_name = self.nodes[goal].name or goal
            print(f"  A* search: {start_name} ({start}) -> {goal_name} ({goal})")
            print(f"    Heuristic (straight-line): {self._heuristic(start, goal):.4f} km")

        if start == goal:
            if not quiet:
                print(f"    Start == Goal, distance = 0.0")
            return 0.0, [start]

        # open set: (f_score, g_score, node_id)
        open_set = [(self._heuristic(start, goal), 0.0, start)]
        g_score = {start: 0.0}
        came_from = {}
        nodes_explored = 0

        while open_set:
            f, g, current = heapq.heappop(open_set)

            if current == goal:
                # reconstruct path
                path = [current]
                while current in came_from:
                    current = came_from[current]
                    path.append(current)
                path.reverse()
                if not quiet:
                    print(f"    Found path! distance={g:.4f} km  hops={len(path)}  nodes explored={nodes_explored}")
                return g, path

            # Skip stale entries
            if g > g_score.get(current, math.inf):
                continue

            nodes_explored += 1
            if not quiet and nodes_explored % 5000 == 0:
                print(f"    ... explored {nodes_explored} nodes, current best f={f:.4f}")

            for neighbor, weight in self.adj.get(current, []):
                tentative = g + weight
                if tentative < g_score.get(neighbor, math.inf):
                    g_score[neighbor] = tentative
                    came_from[neighbor] = current
                    f_new = tentative + self._heuristic(neighbor, goal)
                    heapq.heappush(open_set, (f_new, tentative, neighbor))

        if not quiet:
            print(f"    No path found after exploring {nodes_explored} nodes")
        return math.inf, []

    def astar_distance(self, start: int, goal: int, quiet: bool = True) -> float:
        """Return just the shortest-path distance (convenience wrapper)."""
        dist, _ = self.astar(start, goal, quiet=quiet)
        return dist

    def astar_path(self, start: int, goal: int, quiet: bool = True):
        """Return just the shortest-path node list (convenience wrapper)."""
        _, path = self.astar(start, goal, quiet=quiet)
        return path

    # ============================================= Greedy Best-First Search
    def greedy_bestfirst(self, start: int, goal: int, quiet: bool = True):
        """
        Greedy best-first search: always expand the node with the
        smallest heuristic h(n) to the goal.  Fast but does NOT
        guarantee the shortest path (unlike A*).
        Returns (distance_along_path, path_as_list_of_node_ids).
        """
        if not quiet:
            start_name = self.nodes[start].name or start
            goal_name = self.nodes[goal].name or goal
            print(f"  Greedy BFS: {start_name} ({start}) -> {goal_name} ({goal})")
            print(f"    Heuristic (straight-line): {self._heuristic(start, goal):.4f} km")

        if start == goal:
            if not quiet:
                print(f"    Start == Goal, distance = 0.0")
            return 0.0, [start]

        # priority is heuristic only (h), but we still track actual g cost
        open_set = [(self._heuristic(start, goal), 0.0, start)]
        visited = set()
        came_from = {}
        g_at = {start: 0.0}
        nodes_explored = 0

        while open_set:
            _h, g, current = heapq.heappop(open_set)

            if current == goal:
                path = [current]
                while current in came_from:
                    current = came_from[current]
                    path.append(current)
                path.reverse()
                if not quiet:
                    print(f"    Found path! distance={g:.4f} km  hops={len(path)}  nodes explored={nodes_explored}")
                return g, path

            if current in visited:
                continue
            visited.add(current)

            nodes_explored += 1
            if not quiet and nodes_explored % 5000 == 0:
                print(f"    ... explored {nodes_explored} nodes")

            for neighbor, weight in self.adj.get(current, []):
                if neighbor in visited:
                    continue
                new_g = g + weight
                if new_g < g_at.get(neighbor, math.inf):
                    g_at[neighbor] = new_g
                    came_from[neighbor] = current
                    h = self._heuristic(neighbor, goal)
                    heapq.heappush(open_set, (h, new_g, neighbor))

        if not quiet:
            print(f"    No path found after exploring {nodes_explored} nodes")
        return math.inf, []

    def greedy_bestfirst_distance(self, start: int, goal: int, quiet: bool = True) -> float:
        """Return just the path distance from greedy best-first search."""
        dist, _ = self.greedy_bestfirst(start, goal, quiet=quiet)
        return dist
