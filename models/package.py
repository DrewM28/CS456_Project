class Package:
    def __init__(self, pickup_lat, pickup_lon, dropoff_lat, dropoff_lon,
                 weight=1, package_id=None):
        self.id = package_id
        self.pickup_lat = pickup_lat
        self.pickup_lon = pickup_lon
        self.dropoff_lat = dropoff_lat
        self.dropoff_lon = dropoff_lon
        self.weight = weight
        # Set after snapping to nearest graph nodes
        self.pickup_node = None
        self.dropoff_node = None

    def __repr__(self):
        return (f"Package(id={self.id}, "
                f"pickup=({self.pickup_lat:.6f},{self.pickup_lon:.6f}), "
                f"dropoff=({self.dropoff_lat:.6f},{self.dropoff_lon:.6f}), "
                f"weight={self.weight})")
