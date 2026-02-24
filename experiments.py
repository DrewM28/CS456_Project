from models.vehicle import Vehicle
from routing.greedy import GreedyRouter


def _print_header(title: str):
    print()
    print("=" * 60)
    print(f"  {title}")
    print("=" * 60)


def _print_subheader(subtitle: str):
    print()
    print(f"--- {subtitle} ---")


# ------------------------------------------------------------------ #
#  Experiment 1 — Single Truck, No Constraints                       #
# ------------------------------------------------------------------ #

def experiment_truck(road_graph, packages):
    """
    One truck with infinite capacity delivers ALL packages.
    Tested with subsets of 10, 25, 50, and 100 packages.
    """
    _print_header("Experiment 1: Single Truck — No Constraints")

    router = GreedyRouter(road_graph)
    depot = list(road_graph.graph.nodes)[0]

    for count in [10, 25, 50, 100]:
        subset = packages[:count]
        actual = len(subset)  # in case fewer packages exist

        truck = Vehicle(
            start_node=depot,
            capacity=float("inf"),
            vehicle_type="truck",
        )

        result = router.compute_route(truck.start_node, subset)

        _print_subheader(f"Package count: {actual}")
        print(f"  Route (stops) : {result['route']}")
        print(f"  Total distance: {result['total_distance']:.4f}")
        print(f"  Runtime (ms)  : {result['runtime_ms']:.3f}")


# ------------------------------------------------------------------ #
#  Experiment 2 — Single Truck, Minimum Distance Constraint           #
# ------------------------------------------------------------------ #

def experiment_distance_constraint(road_graph, packages):
    """
    One truck with infinite capacity, but only packages whose
    pickup→dropoff shortest-path distance meets a minimum threshold
    are included.
    """
    _print_header("Experiment 2: Single Truck — Minimum Distance Constraint")

    router = GreedyRouter(road_graph)
    depot = list(road_graph.graph.nodes)[0]

    for threshold in [1.0, 3.0, 5.0]:
        # Filter: keep packages where pickup→dropoff distance >= threshold
        qualifying = []
        for pkg in packages:
            try:
                dist = road_graph.dijkstra_distance(
                    pkg.pickup_node, pkg.dropoff_node
                )
            except Exception:
                continue  # unreachable — skip
            if dist >= threshold:
                qualifying.append(pkg)

        truck = Vehicle(
            start_node=depot,
            capacity=float("inf"),
            vehicle_type="truck",
        )

        _print_subheader(f"Threshold: {threshold}")

        if not qualifying:
            print("  No packages qualify at this threshold.")
            continue

        result = router.compute_route(truck.start_node, qualifying)

        print(f"  Packages qualifying: {len(qualifying)}")
        print(f"  Total distance     : {result['total_distance']:.4f}")
        print(f"  Runtime (ms)       : {result['runtime_ms']:.3f}")


# ------------------------------------------------------------------ #
#  Experiment 3 — Multiple Trucks, Different Drivers                  #
# ------------------------------------------------------------------ #

def experiment_multiple_trucks(road_graph, packages):
    """
    Two trucks, two independent drivers, infinite capacity each.
    Packages are split via round-robin, then each truck routes
    independently from the same depot.
    """
    _print_header("Experiment 3: Multiple Trucks — Two Drivers")

    router = GreedyRouter(road_graph)
    depot = list(road_graph.graph.nodes)[0]
    num_trucks = 2

    # Round-robin assignment
    assignments = [[] for _ in range(num_trucks)]
    for i, pkg in enumerate(packages):
        assignments[i % num_trucks].append(pkg)

    combined_distance = 0.0

    for idx in range(num_trucks):
        truck = Vehicle(
            start_node=depot,
            capacity=float("inf"),
            vehicle_type="truck",
        )

        result = router.compute_route(truck.start_node, assignments[idx])
        combined_distance += result["total_distance"]

        _print_subheader(f"Truck {idx + 1}  ({len(assignments[idx])} packages)")
        print(f"  Total distance: {result['total_distance']:.4f}")
        print(f"  Runtime (ms)  : {result['runtime_ms']:.3f}")

    print()
    print(f"  Combined total distance: {combined_distance:.4f}")
