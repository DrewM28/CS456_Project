# db/repositories/vehicle_repo.py
#
# Vehicles are created in-memory in experiments.py;
# this module is kept for compatibility.
from models.vehicle import Vehicle


class VehicleRepository:
    def __init__(self, conn):
        self.conn = conn

    def get_vehicle_by_type(self, vehicle_type):
        """Stub — vehicles are created directly in experiments."""
        return None
