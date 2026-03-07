class DeliveryService:
    def __init__(self, router):
        self.router = router

    def plan_route(self, vehicle, packages):
        selected = self._select_packages(vehicle, packages)

        stops = []
        for p in selected:
            if p.pickup_node is not None:
                stops.append(p.pickup_node)
            if p.dropoff_node is not None:
                stops.append(p.dropoff_node)

        if not stops:
            return [], 0.0

        return self.router.compute_route(vehicle.start_node, stops)

    @staticmethod
    def _select_packages(vehicle, packages):
        """Capacity-aware greedy selection."""
        if vehicle.capacity == float("inf"):
            return packages

        selected = []
        total_weight = 0
        for p in packages:
            if total_weight + p.weight <= vehicle.capacity:
                selected.append(p)
                total_weight += p.weight
        return selected
