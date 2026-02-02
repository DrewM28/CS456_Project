from models.vehicle import Vehicle
from services.deliver_service import DeliveryService
from routing.greedy import GreedyRouter
from routing.dynamic import DPRouter

# -------- Experiment 1: Truck --------
def experiment_truck(road_graph, packages):
    truck = Vehicle(
        start_node=list(road_graph.graph.nodes)[0],
        capacity=float("inf"),
        vehicle_type="truck"
    )

    router = GreedyRouter(road_graph)
    service = DeliveryService(router)

    route = service.plan_route(truck, packages)
    print("Truck Route:", route)

# -------- Experiment 2: Single Bike --------
def experiment_single_bike(road_graph, packages):
    bike = Vehicle(
        start_node=list(road_graph.graph.nodes)[0],
        capacity=3,
        vehicle_type="bike"
    )

    router = DPRouter(road_graph)
    service = DeliveryService(router)

    route = service.plan_route(bike, packages)
    print("Single Bike Route:", route)

# -------- Experiment 3: Multiple Bikes --------
def experiment_multiple_bikes(road_graph, packages, num_bikes=3):
    bikes = [
        Vehicle(
            start_node=list(road_graph.graph.nodes)[0],
            capacity=2,
            vehicle_type="bike"
        )
        for _ in range(num_bikes)
    ]

    router = GreedyRouter(road_graph)
    service = DeliveryService(router)

    assignments = [[] for _ in range(num_bikes)]
    for i, package in enumerate(packages):
        assignments[i % num_bikes].append(package)

    for i, bike in enumerate(bikes):
        route = service.plan_route(bike, assignments[i])
        print(f"Bike {i+1} Route:", route)
