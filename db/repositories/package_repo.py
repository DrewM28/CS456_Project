# db/repositories/package_repo.py
from models.package import Package

class PackageRepository:
    def __init__(self, conn):
        self.conn = conn

    def get_all_packages(self):
        with self.conn.cursor() as cur:
            cur.execute(
                "SELECT pickup_node, dropoff_node, weight FROM packages"
            )
            return [
                Package(p, d, w)
                for p, d, w in cur.fetchall()
            ]
