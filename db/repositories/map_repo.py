# db/repositories/map_repo.py
import math
from psycopg2.extras import DictCursor
from routing.graph import Graph, Intersection, Road


def _haversine(lat1, lon1, lat2, lon2):
    """Distance in km between two lat/lon points."""
    R = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat / 2) ** 2
         + math.cos(math.radians(lat1))
         * math.cos(math.radians(lat2))
         * math.sin(dlon / 2) ** 2)
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


class MapRepository:
    def __init__(self, conn):
        self.conn = conn

    # ------------------------------------------------------------------
    def load_graph_multibox(self, boxes):
        """
        Build a Graph from street_names + consolidated_connections
        using many small bounding boxes (one per package point).

        `boxes` is a list of (minLat, maxLat, minLon, maxLon) tuples.
        This keeps the graph small because each box only covers the
        immediate neighbourhood of a pickup/dropoff location.
        """
        if not boxes:
            return Graph()

        # 1. Build a single SQL WHERE with OR-ed boxes
        #    e.g. (center_lat BETWEEN %s AND %s AND center_lon BETWEEN %s AND %s) OR ...
        clauses = []
        params  = []
        for (minLat, maxLat, minLon, maxLon) in boxes:
            clauses.append(
                "(center_lat BETWEEN %s AND %s AND center_lon BETWEEN %s AND %s)"
            )
            params.extend([minLat, maxLat, minLon, maxLon])

        where = " OR ".join(clauses)
        node_sql = f"SELECT id, name, center_lat, center_lon FROM street_names WHERE {where};"

        with self.conn.cursor(cursor_factory=DictCursor) as cur:
            cur.execute(node_sql, params)
            name_rows = cur.fetchall()

        if not name_rows:
            print("  [warn] No street_names found in any box")
            return Graph()

        node_ids = [int(r["id"]) for r in name_rows]
        print(f"  street_names loaded: {len(node_ids)} (from {len(boxes)} boxes)")

        # 2. Load consolidated_connections between those nodes
        edge_sql = """
        SELECT cc.street_name_id_from, cc.street_name_id_to, cc.avg_distance
        FROM consolidated_connections cc
        WHERE cc.street_name_id_from = ANY(%s)
          AND cc.street_name_id_to   = ANY(%s);
        """
        with self.conn.cursor(cursor_factory=DictCursor) as cur:
            cur.execute(edge_sql, (node_ids, node_ids))
            edge_rows = cur.fetchall()

        print(f"  consolidated_connections: {len(edge_rows)}")

        # 3. Build graph
        graph = Graph()
        for r in name_rows:
            nid = int(r["id"])
            lat = float(r["center_lat"]) if r["center_lat"] else 0.0
            lon = float(r["center_lon"]) if r["center_lon"] else 0.0
            graph.addNode(Intersection(nid, lat, lon, r["name"]))

        for r in edge_rows:
            fid = int(r["street_name_id_from"])
            tid = int(r["street_name_id_to"])
            dist = float(r["avg_distance"]) if r["avg_distance"] else None
            if dist is None or dist <= 0:
                n1, n2 = graph.nodes.get(fid), graph.nodes.get(tid)
                if n1 and n2:
                    dist = _haversine(n1.lat, n1.lon, n2.lat, n2.lon)
                else:
                    dist = 0.001
            graph.addEdge(Road(fromId=fid, toId=tid, weight=dist, oneWay=False))

        return graph

    # ------------------------------------------------------------------
    def load_graph(self, minLat, maxLat, minLon, maxLon):
        """
        Build a Graph from street_names + consolidated_connections
        using a single bounding box.
        """
        node_sql = """
        SELECT id, name, center_lat, center_lon
        FROM street_names
        WHERE center_lat BETWEEN %s AND %s
          AND center_lon BETWEEN %s AND %s;
        """
        with self.conn.cursor(cursor_factory=DictCursor) as cur:
            cur.execute(node_sql, (minLat, maxLat, minLon, maxLon))
            name_rows = cur.fetchall()

        if not name_rows:
            print("  [warn] No street_names found in bounding box")
            return Graph()

        node_ids = [int(r["id"]) for r in name_rows]
        print(f"  street_names in bbox: {len(node_ids)}")

        edge_sql = """
        SELECT cc.street_name_id_from, cc.street_name_id_to, cc.avg_distance
        FROM consolidated_connections cc
        WHERE cc.street_name_id_from = ANY(%s)
          AND cc.street_name_id_to   = ANY(%s);
        """
        with self.conn.cursor(cursor_factory=DictCursor) as cur:
            cur.execute(edge_sql, (node_ids, node_ids))
            edge_rows = cur.fetchall()

        print(f"  consolidated_connections: {len(edge_rows)}")

        graph = Graph()
        for r in name_rows:
            nid = int(r["id"])
            lat = float(r["center_lat"]) if r["center_lat"] else 0.0
            lon = float(r["center_lon"]) if r["center_lon"] else 0.0
            graph.addNode(Intersection(nid, lat, lon, r["name"]))

        for r in edge_rows:
            fid = int(r["street_name_id_from"])
            tid = int(r["street_name_id_to"])
            dist = float(r["avg_distance"]) if r["avg_distance"] else None
            if dist is None or dist <= 0:
                n1, n2 = graph.nodes.get(fid), graph.nodes.get(tid)
                if n1 and n2:
                    dist = _haversine(n1.lat, n1.lon, n2.lat, n2.lon)
                else:
                    dist = 0.001
            graph.addEdge(Road(fromId=fid, toId=tid, weight=dist, oneWay=False))

        return graph
