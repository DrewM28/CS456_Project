import math
import psycopg2
from psycopg2.extras import DictCursor



def getConnection():
    return psycopg2.connect(
        host="ep-restless-scene-ahlbpid3-pooler.c-3.us-east-1.aws.neon.tech",
        dbname="neondb",
        user="neondb_owner",
        password="npg_2HNprkqc6nKG",
        sslmode="require",
        channel_binding="require"
    )

class Intersection:
    def __init__(self, id: int, lat: float, lon: float, name: str = None):
        self.id = id
        self.lat = lat
        self.lon = lon
        self.name = name

    def __repr__(self):
        return f"Intersection(id={self.id}, lat={self.lat}, lon={self.lon}, name={self.name})"


class Road:
    def __init__(self, fromId: int, toId: int, weight: float, oneWay: bool = False):
        self.fromId = fromId
        self.toId = toId
        self.weight = weight
        self.oneWay = oneWay

    def __repr__(self):
        return f"Road({self.fromId} -> {self.toId}, weight={self.weight}, oneWay={self.oneWay})"
    
class Graph:
    def __init__(self):
        self.nodes = {}        # id -> Intersection
        self.edges = []        # list of Road
        self.idToIndex = {}    # dbId -> matrix index
        self.indexToId = []    # matrix index -> dbId
        self.adjMatrix = None

    def addNode(self, node):
        self.nodes[node.id] = node

    def addEdge(self, edge):
        self.edges.append(edge)

    def buildAdjMatrix(self):
        n = len(self.nodes)

        #Assign nodes
        self.idToIndex = {nodeId: i for i, nodeId in enumerate(self.nodes)}
        self.indexToId = list(self.nodes.keys())

        #create matrix and fill with infinity
        self.adjMatrix = [[math.inf] * n for _ in range(n)]

        # set node distances at self to 0
        for i in range(n):
            self.adjMatrix[i][i] = 0.0

        #fill in known roads
        for edge in self.edges:
            i = self.idToIndex[edge.fromId]
            j = self.idToIndex[edge.toId]

            self.adjMatrix[i][j] = min(self.adjMatrix[i][j], edge.weight)

            if not edge.oneWay:
                self.adjMatrix[j][i] = min(self.adjMatrix[j][i], edge.weight)



def loadGraphData(minLat, maxLat, minLon, maxLon):
    sql = """
    SELECT
      s.id            AS street_id,
      s.name          AS street_name,
      c.id            AS connection_id,
      c.street_id_from,
      c.street_id_to
    FROM streets s
    JOIN connections c
      ON c.street_id_from = s.id
      OR c.street_id_to   = s.id
    WHERE s.latitude  BETWEEN %s AND %s
      AND s.longitude BETWEEN %s AND %s;
    """

    with getConnection() as conn:
        with conn.cursor(cursor_factory=DictCursor) as cur:
            cur.execute(sql, (minLat, maxLat, minLon, maxLon))
            return cur.fetchall()



def buildGraphFromDb(rows):
    graph = Graph()

    for row in rows:
        streetId = row["street_id"]
        streetName = row["street_name"]
        fromId = row["street_id_from"]
        toId = row["street_id_to"]

        if streetId not in graph.nodes:
            graph.addNode(Intersection(streetId, 0.0, 0.0, streetName))

        if fromId not in graph.nodes:
            graph.addNode(Intersection(fromId, 0.0, 0.0))

        if toId not in graph.nodes:
            graph.addNode(Intersection(toId, 0.0, 0.0))

        graph.addEdge(Road(fromId=fromId, toId=toId, weight=1.0, oneWay=False))

    return graph



class FloydWarshall:
    def __init__(self):
        self.dist = None
        self.next = None

    def run(self, graph):
        self.dist = [row[:] for row in graph.adjMatrix]
        n = len(self.dist)

        self.next = [[None] * n for _ in range(n)]

        for i in range(n):
            for j in range(n):
                if self.dist[i][j] != float("inf") and i != j:
                    self.next[i][j] = j

        for k in range(n):
            for i in range(n):
                for j in range(n):
                    if self.dist[i][k] + self.dist[k][j] < self.dist[i][j]:
                        self.dist[i][j] = self.dist[i][k] + self.dist[k][j]
                        self.next[i][j] = self.next[i][k]

    def getPath(self, uIdx, vIdx):
        if self.next[uIdx][vIdx] is None:
            return []

        path = [uIdx]
        while uIdx != vIdx:
            uIdx = self.next[uIdx][vIdx]
            path.append(uIdx)

        return path
    






rows = loadGraphData(
    minLat=38.62855310,
    maxLat=38.67804960,
    minLon=-90.58837760,
    maxLon=-90.56987420
)

graph = buildGraphFromDb(rows)
graph.buildAdjMatrix()

print("Matrix size:", len(graph.adjMatrix), "x", len(graph.adjMatrix))

floyd = FloydWarshall()
floyd.run(graph)


i = graph.idToIndex[10954]
j = graph.idToIndex[12645]

print("After FW distance:", floyd.dist[i][j])