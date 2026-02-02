class DeliveryService:
    def __init__(self, router):
        self.router = router

    def plan_route(self, vehicle, packages):
        selected_packages = self._select_packages(vehicle, packages)

        stops = []
        for p in selected_packages:
            stops.append(p.pickup_node)
            stops.append(p.dropoff_node)

        return self.router.compute_route(vehicle.start_node, stops)

    def _select_packages(self, vehicle, packages):
        """
        Simple capacity-aware greedy selection.
        """
        if vehicle.capacity == float("inf"):
            return packages

        selected = []
        total_weight = 0

        for p in packages:
            if total_weight + p.weight <= vehicle.capacity:
                selected.append(p)
                total_weight += p.weight

        return selected
