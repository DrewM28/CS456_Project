import time
from models.vehicle import Vehicle
from services.deliver_service import DeliveryService
from routing.greedy import GreedyRouter
from routing.dynamic import DPRouter


def _snap_packages(graph, packages):
    """Assign the nearest graph node to each package’s pickup and dropoff."""
    for p in packages:
        p.pickup_node = graph.nearestNode(p.pickup_lat, p.pickup_lon)
        p.dropoff_node = graph.nearestNode(p.dropoff_lat, p.dropoff_lon)


# ---- Experiment 1: Truck (greedy) ----
def experiment_truck(graph, floyd, packages):
    print("\n=== Experiment 1: Truck (Greedy) ===")
    _snap_packages(graph, packages)

    start_node = list(graph.nodes.keys())[0]
    truck = Vehicle(start_node=start_node, capacity=float("inf"),
                    vehicle_type="truck")

    router = GreedyRouter(graph, floyd)
    service = DeliveryService(router)

    t0 = time.perf_counter()
    route, dist = service.plan_route(truck, packages)
    elapsed = time.perf_counter() - t0

    print(f"  Stops: {len(route)}  Total distance: {dist:.4f}")
    print(f"  Time: {elapsed:.4f}s")
    print(f"  Route: {route[:20]}{'...' if len(route) > 20 else ''}")
    return route, dist


# ---- Experiment 2: Single Bike (DP / Held-Karp) ----
def experiment_single_bike(graph, floyd, packages):
    print("\n=== Experiment 2: Single Bike (DP) ===")
    _snap_packages(graph, packages)

    start_node = list(graph.nodes.keys())[0]
    bike = Vehicle(start_node=start_node, capacity=3,
                   vehicle_type="bike")

    router = DPRouter(graph, floyd)
    service = DeliveryService(router)

    t0 = time.perf_counter()
    route, dist = service.plan_route(bike, packages)
    elapsed = time.perf_counter() - t0

    print(f"  Stops: {len(route)}  Total distance: {dist:.4f}")
    print(f"  Time: {elapsed:.4f}s")
    print(f"  Route: {route}")
    return route, dist


# ---- Experiment 3: Multiple Bikes (greedy) ----
def experiment_multiple_bikes(graph, floyd, packages, num_bikes=3):
    print(f"\n=== Experiment 3: {num_bikes} Bikes (Greedy) ===")
    _snap_packages(graph, packages)

    start_node = list(graph.nodes.keys())[0]
    bikes = [
        Vehicle(start_node=start_node, capacity=2, vehicle_type="bike")
        for _ in range(num_bikes)
    ]

    router = GreedyRouter(graph, floyd)
    service = DeliveryService(router)

    # Round-robin assignment
    assignments = [[] for _ in range(num_bikes)]
    for i, pkg in enumerate(packages):
        assignments[i % num_bikes].append(pkg)

    for i, bike in enumerate(bikes):
        t0 = time.perf_counter()
        route, dist = service.plan_route(bike, assignments[i])
        elapsed = time.perf_counter() - t0
        print(f"  Bike {i+1}: stops={len(route)}  dist={dist:.4f}  time={elapsed:.4f}s")
        print(f"    Route: {route[:15]}{'...' if len(route) > 15 else ''}")
