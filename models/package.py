class Package:
    def __init__(self, pickup_node, dropoff_node, weight=1, package_id=None):
        self.id = package_id
        self.pickup_node = pickup_node
        self.dropoff_node = dropoff_node
        self.weight = weight
