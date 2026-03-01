import time
from collections import defaultdict
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter

from models.vehicle import Vehicle
from services.deliver_service import DeliveryService
from routing.greedy import GreedyRouter
from routing.dynamic import DPRouter


def _snap_packages(graph, packages):
    """Assign the nearest graph node to each package's pickup and dropoff."""
    for p in packages:
        p.pickup_node = graph.nearestNode(p.pickup_lat, p.pickup_lon)
        p.dropoff_node = graph.nearestNode(p.dropoff_lat, p.dropoff_lon)


# -- Individual experiment functions (return result dicts) ----------------

def experiment_truck(graph, packages):
    """Experiment 1: Truck with greedy routing + A*."""
    _snap_packages(graph, packages)

    start_node = list(graph.nodes.keys())[0]
    truck = Vehicle(start_node=start_node, capacity=float("inf"),
                    vehicle_type="truck")

    router = GreedyRouter(graph)
    service = DeliveryService(router)

    t0 = time.perf_counter()
    route, dist = service.plan_route(truck, packages)
    elapsed = time.perf_counter() - t0

    print(f"  [Truck Greedy] stops={len(route)}  dist={dist:.4f} km  time={elapsed:.4f}s")
    return {
        "experiment": "Truck (Greedy + A*)",
        "vehicle": "Truck",
        "algorithm": "Greedy",
        "stops": len(route),
        "distance_km": round(dist, 4),
        "time_s": round(elapsed, 4),
        "route": route,
    }


def experiment_single_bike(graph, packages):
    """Experiment 2: Single bike with DP (Held-Karp) + A*."""
    _snap_packages(graph, packages)

    start_node = list(graph.nodes.keys())[0]
    bike = Vehicle(start_node=start_node, capacity=3,
                   vehicle_type="bike")

    router = DPRouter(graph)
    service = DeliveryService(router)

    t0 = time.perf_counter()
    route, dist = service.plan_route(bike, packages)
    elapsed = time.perf_counter() - t0

    print(f"  [Bike DP]      stops={len(route)}  dist={dist:.4f} km  time={elapsed:.4f}s")
    return {
        "experiment": "Single Bike (DP + A*)",
        "vehicle": "Bike",
        "algorithm": "DP (Held-Karp)",
        "stops": len(route),
        "distance_km": round(dist, 4),
        "time_s": round(elapsed, 4),
        "route": route,
    }


def experiment_multiple_bikes(graph, packages, num_bikes=3):
    """Experiment 3: Multiple bikes with greedy routing + A*."""
    _snap_packages(graph, packages)

    start_node = list(graph.nodes.keys())[0]
    bikes = [
        Vehicle(start_node=start_node, capacity=2, vehicle_type="bike")
        for _ in range(num_bikes)
    ]

    router = GreedyRouter(graph)
    service = DeliveryService(router)

    # Round-robin assignment
    assignments = [[] for _ in range(num_bikes)]
    for i, pkg in enumerate(packages):
        assignments[i % num_bikes].append(pkg)

    results = []
    for i, bike in enumerate(bikes):
        t0 = time.perf_counter()
        route, dist = service.plan_route(bike, assignments[i])
        elapsed = time.perf_counter() - t0
        print(f"  [Bike {i+1} Greedy] stops={len(route)}  dist={dist:.4f} km  time={elapsed:.4f}s")
        results.append({
            "experiment": f"Multi-Bike {i+1}/{num_bikes} (Greedy + A*)",
            "vehicle": f"Bike {i+1}",
            "algorithm": "Greedy",
            "stops": len(route),
            "distance_km": round(dist, 4),
            "time_s": round(elapsed, 4),
            "route": route,
        })

    return results


# -- Multi-run orchestrator -----------------------------------------------

def run_all_experiments(graph, packages, run_id, seed):
    """Run all three experiments once and return a list of result rows."""
    rows = []

    res = experiment_truck(graph, packages)
    res["run"] = run_id
    res["seed"] = seed
    res["num_packages"] = len(packages)
    rows.append(res)

    res = experiment_single_bike(graph, packages)
    res["run"] = run_id
    res["seed"] = seed
    res["num_packages"] = len(packages)
    rows.append(res)

    multi = experiment_multiple_bikes(graph, packages)
    for res in multi:
        res["run"] = run_id
        res["seed"] = seed
        res["num_packages"] = len(packages)
        rows.append(res)

    return rows


# -- Excel export ---------------------------------------------------------

_HEADER_FILL = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
_HEADER_FONT = Font(bold=True, color="FFFFFF", size=11)
_THIN_BORDER = Border(
    left=Side(style="thin"),
    right=Side(style="thin"),
    top=Side(style="thin"),
    bottom=Side(style="thin"),
)

_COLUMNS = [
    ("Run",          "run",           8),
    ("Seed",         "seed",         10),
    ("Packages",     "num_packages",  10),
    ("Experiment",   "experiment",    32),
    ("Vehicle",      "vehicle",       12),
    ("Algorithm",    "algorithm",     18),
    ("Stops",        "stops",         8),
    ("Distance (km)","distance_km",  16),
    ("Time (s)",     "time_s",       12),
    ("Route",        "route",        60),
]


def export_to_excel(all_rows, filename="experiment_results.xlsx"):
    """
    Write all experiment result rows to an Excel workbook with two sheets:
      1. Raw Data   - every individual result row
      2. Summary    - averages per experiment across all runs
    """
    wb = Workbook()

    # -- Sheet 1: Raw Data --
    ws = wb.active
    ws.title = "Raw Data"

    # Header row
    for col_idx, (header, _key, width) in enumerate(_COLUMNS, start=1):
        cell = ws.cell(row=1, column=col_idx, value=header)
        cell.font = _HEADER_FONT
        cell.fill = _HEADER_FILL
        cell.alignment = Alignment(horizontal="center")
        cell.border = _THIN_BORDER
        ws.column_dimensions[get_column_letter(col_idx)].width = width

    # Data rows
    for row_idx, row_data in enumerate(all_rows, start=2):
        for col_idx, (_header, key, _w) in enumerate(_COLUMNS, start=1):
            value = row_data.get(key, "")
            if key == "route":
                value = " -> ".join(str(n) for n in value) if value else ""
            cell = ws.cell(row=row_idx, column=col_idx, value=value)
            cell.border = _THIN_BORDER
            if key in ("distance_km", "time_s"):
                cell.number_format = "0.0000"

    ws.auto_filter.ref = ws.dimensions
    ws.freeze_panes = "A2"

    # -- Sheet 2: Summary --
    ws2 = wb.create_sheet("Summary")
    summary_headers = ["Experiment", "Runs", "Avg Stops", "Avg Distance (km)",
                       "Avg Time (s)", "Min Distance", "Max Distance",
                       "Min Time", "Max Time"]
    for col_idx, header in enumerate(summary_headers, start=1):
        cell = ws2.cell(row=1, column=col_idx, value=header)
        cell.font = _HEADER_FONT
        cell.fill = _HEADER_FILL
        cell.alignment = Alignment(horizontal="center")
        cell.border = _THIN_BORDER
        ws2.column_dimensions[get_column_letter(col_idx)].width = 20

    # Group by experiment name
    groups = defaultdict(list)
    for r in all_rows:
        groups[r["experiment"]].append(r)

    for summary_row, (exp_name, items) in enumerate(groups.items(), start=2):
        dists = [i["distance_km"] for i in items]
        times = [i["time_s"] for i in items]
        stops = [i["stops"] for i in items]
        values = [
            exp_name,
            len(items),
            round(sum(stops) / len(stops), 2),
            round(sum(dists) / len(dists), 4),
            round(sum(times) / len(times), 4),
            min(dists),
            max(dists),
            round(min(times), 4),
            round(max(times), 4),
        ]
        for col_idx, val in enumerate(values, start=1):
            cell = ws2.cell(row=summary_row, column=col_idx, value=val)
            cell.border = _THIN_BORDER
            if col_idx >= 4:
                cell.number_format = "0.0000"

    ws2.auto_filter.ref = ws2.dimensions
    ws2.freeze_panes = "A2"

    wb.save(filename)
    print(f"\nResults exported to {filename}")
