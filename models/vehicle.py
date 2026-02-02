class Vehicle:
    def __init__(self, start_node, capacity, vehicle_type, vehicle_id=None):
        self.id = vehicle_id
        self.start_node = start_node
        self.capacity = capacity
        self.vehicle_type = vehicle_type
