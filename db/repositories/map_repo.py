# db/repositories/map_repo.py
import networkx as nx

class MapRepository:
    def __init__(self, conn):
        self.conn = conn

    def load_graph(self):
        G = nx.DiGraph()

        with self.conn.cursor() as cur:
            cur.execute("SELECT id FROM nodes")
            for (node_id,) in cur.fetchall():
                G.add_node(node_id)

            cur.execute("SELECT source, target, length FROM edges")
            for s, t, l in cur.fetchall():
                G.add_edge(s, t, length=l)

        return G
