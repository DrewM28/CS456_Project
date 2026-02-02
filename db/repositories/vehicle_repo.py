# db/repositories/vehicle_repo.py
from models.vehicle import Vehicle

class VehicleRepository:
    def __init__(self, conn):
        self.conn = conn

    def get_vehicle_by_type(self, vehicle_type):
        with self.conn.cursor() as cur:
            cur.execute(
                "SELECT start_node, capacity FROM vehicles WHERE type=%s",
                (vehicle_type,)
            )
            s, c = cur.fetchone()
            return Vehicle(s, c, vehicle_type)
