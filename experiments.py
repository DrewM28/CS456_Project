import time
import os
import math
import tracemalloc
from collections import defaultdict
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter

from models.vehicle import Vehicle
from services.deliver_service import DeliveryService
from routing.greedy import GreedyRouter
from routing.dynamic import DPRouter


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _snap_packages(graph, packages):
    """Assign the nearest graph node to each package's pickup and dropoff."""
    for p in packages:
        p.pickup_node = graph.nearestNode(p.pickup_lat, p.pickup_lon)
        p.dropoff_node = graph.nearestNode(p.dropoff_lat, p.dropoff_lon)


def _route_names(graph, route):
    """Convert a list of node IDs to street-name strings."""
    names = []
    for nid in route:
        node = graph.nodes.get(nid)
        names.append(node.name if node and node.name else str(nid))
    return names


def _haversine(lat1, lon1, lat2, lon2):
    R = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat / 2) ** 2
         + math.cos(math.radians(lat1))
         * math.cos(math.radians(lat2))
         * math.sin(dlon / 2) ** 2)
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def _straight_line_distance(graph, route):
    """Sum of consecutive straight-line (haversine) distances along route."""
    total = 0.0
    for i in range(len(route) - 1):
        a = graph.nodes[route[i]]
        b = graph.nodes[route[i + 1]]
        total += _haversine(a.lat, a.lon, b.lat, b.lon)
    return total


def _route_efficiency(graph, route, actual_dist):
    """Ratio of straight-line distance to actual routed distance (1.0 = perfect)."""
    sl = _straight_line_distance(graph, route)
    if actual_dist == 0:
        return 1.0
    return round(sl / actual_dist, 4) if actual_dist > 0 else 0.0


def _run_with_metrics(graph, router_class, vehicle, packages, algo_name):
    """
    Run a single algorithm, capturing runtime, peak memory, route, distance,
    and route efficiency.  Returns a result dict.
    """
    from services.deliver_service import DeliveryService

    router = router_class(graph)
    service = DeliveryService(router)

    tracemalloc.start()
    t0 = time.perf_counter()
    route, dist = service.plan_route(vehicle, packages)
    elapsed = time.perf_counter() - t0
    _, peak_mem = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    efficiency = _route_efficiency(graph, route, dist)

    return {
        "algorithm": algo_name,
        "stops": len(route),
        "distance_km": round(dist, 4),
        "time_s": round(elapsed, 4),
        "memory_kb": round(peak_mem / 1024, 2),
        "efficiency": efficiency,
        "route": _route_names(graph, route),
        "route_ids": route,
    }


# ---------------------------------------------------------------------------
# Experiment 1 — Single Truck, 10 Packages
# ---------------------------------------------------------------------------

def experiment_1(graph, packages):
    """
    Single truck delivers all packages (pickup -> dropoff cycles).
    Greedy vs Dynamic on same packages.
    """
    _snap_packages(graph, packages)
    start_node = list(graph.nodes.keys())[0]
    truck = Vehicle(start_node=start_node, capacity=float("inf"),
                    vehicle_type="truck")

    results = []
    for algo_name, router_cls in [("Greedy Best-First", GreedyRouter),
                                   ("Dynamic (DP + A*)", DPRouter)]:
        res = _run_with_metrics(graph, router_cls, truck, packages, algo_name)
        res["experiment"] = "Exp 1 — Single Truck"
        res["vehicle"] = "Truck"
        print(f"  [Exp1 {algo_name:20s}] stops={res['stops']}  "
              f"dist={res['distance_km']:.4f} km  time={res['time_s']:.4f}s  "
              f"mem={res['memory_kb']:.1f} KB  eff={res['efficiency']:.4f}")
        results.append(res)

    return results


# ---------------------------------------------------------------------------
# Experiment 2 — Single Truck, Long-Distance Packages (min 10 km apart)
# ---------------------------------------------------------------------------

def experiment_2(graph, packages):
    """
    Single truck, but only packages with pickup-dropoff >= min distance.
    Forces algorithms to plan longer routes through more of the graph.
    """
    _snap_packages(graph, packages)
    start_node = list(graph.nodes.keys())[0]
    truck = Vehicle(start_node=start_node, capacity=float("inf"),
                    vehicle_type="truck")

    results = []
    for algo_name, router_cls in [("Greedy Best-First", GreedyRouter),
                                   ("Dynamic (DP + A*)", DPRouter)]:
        res = _run_with_metrics(graph, router_cls, truck, packages, algo_name)
        res["experiment"] = "Exp 2 — Long-Distance"
        res["vehicle"] = "Truck"
        print(f"  [Exp2 {algo_name:20s}] stops={res['stops']}  "
              f"dist={res['distance_km']:.4f} km  time={res['time_s']:.4f}s  "
              f"mem={res['memory_kb']:.1f} KB  eff={res['efficiency']:.4f}")
        results.append(res)

    return results


# ---------------------------------------------------------------------------
# Experiment 3 — Two Coordinated Trucks (no shared streets)
# ---------------------------------------------------------------------------

def _collect_edge_set(route):
    """Return the set of (min, max) edge tuples used by a route."""
    edges = set()
    for i in range(len(route) - 1):
        a, b = route[i], route[i + 1]
        edges.add((min(a, b), max(a, b)))
    return edges


def _run_truck_avoiding(graph, router_cls, start_node, packages, algo_name,
                        blocked_edges):
    """
    Run routing for a truck while temporarily removing edges used by
    the other truck (conflict avoidance).
    """
    # Temporarily remove blocked edges from adjacency list
    removed = []
    for a, b in blocked_edges:
        # Remove b from a's neighbors
        orig_a = graph.adj.get(a, [])
        new_a = [(nb, w) for nb, w in orig_a if nb != b]
        if len(new_a) != len(orig_a):
            removed.append((a, orig_a))
            graph.adj[a] = new_a
        # Remove a from b's neighbors
        orig_b = graph.adj.get(b, [])
        new_b = [(nb, w) for nb, w in orig_b if nb != a]
        if len(new_b) != len(orig_b):
            removed.append((b, orig_b))
            graph.adj[b] = new_b

    truck = Vehicle(start_node=start_node, capacity=float("inf"),
                    vehicle_type="truck")
    res = _run_with_metrics(graph, router_cls, truck, packages, algo_name)

    # Restore edges
    for node_id, orig_list in removed:
        graph.adj[node_id] = orig_list

    return res


def experiment_3(graph, packages):
    """
    Two trucks coordinate to deliver the same set of packages.
    Truck 2 cannot use streets already used by Truck 1.
    """
    _snap_packages(graph, packages)
    start_node = list(graph.nodes.keys())[0]

    # Split packages evenly between the two trucks
    half = len(packages) // 2
    pkgs_t1 = packages[:half]
    pkgs_t2 = packages[half:]

    results = []
    for algo_name, router_cls in [("Greedy Best-First", GreedyRouter),
                                   ("Dynamic (DP + A*)", DPRouter)]:
        # Truck 1 routes normally
        truck1 = Vehicle(start_node=start_node, capacity=float("inf"),
                         vehicle_type="truck")
        res1 = _run_with_metrics(graph, router_cls, truck1, pkgs_t1, algo_name)
        res1["experiment"] = "Exp 3 — Truck 1"
        res1["vehicle"] = "Truck 1"

        # Collect edges used by Truck 1
        blocked = _collect_edge_set(res1["route_ids"])

        # Truck 2 routes avoiding Truck 1's streets
        res2 = _run_truck_avoiding(graph, router_cls, start_node, pkgs_t2,
                                   algo_name, blocked)
        res2["experiment"] = "Exp 3 — Truck 2"
        res2["vehicle"] = "Truck 2"

        # Combined metrics
        combined_dist = res1["distance_km"] + res2["distance_km"]
        combined_time = res1["time_s"] + res2["time_s"]
        combined_mem = res1["memory_kb"] + res2["memory_kb"]
        max_delivery_time = max(res1["time_s"], res2["time_s"])

        # Workload balance: ratio of smaller to larger distance (1.0 = perfect)
        d1, d2 = res1["distance_km"], res2["distance_km"]
        balance = round(min(d1, d2) / max(d1, d2), 4) if max(d1, d2) > 0 else 1.0

        # Utilization per truck
        util1 = round(d1 / combined_dist, 4) if combined_dist > 0 else 0.5
        util2 = round(d2 / combined_dist, 4) if combined_dist > 0 else 0.5

        print(f"  [Exp3 {algo_name:20s}] T1: {d1:.2f} km  T2: {d2:.2f} km  "
              f"combined={combined_dist:.2f} km  balance={balance:.4f}  "
              f"time={combined_time:.4f}s")

        res1["truck_packages"] = len(pkgs_t1)
        res2["truck_packages"] = len(pkgs_t2)
        res1["workload_balance"] = balance
        res2["workload_balance"] = balance
        res1["utilization"] = util1
        res2["utilization"] = util2
        results.extend([res1, res2])

        # Also add a combined summary row
        results.append({
            "experiment": "Exp 3 — Combined",
            "vehicle": "Both Trucks",
            "algorithm": algo_name,
            "stops": res1["stops"] + res2["stops"],
            "distance_km": round(combined_dist, 4),
            "time_s": round(combined_time, 4),
            "memory_kb": round(combined_mem, 2),
            "efficiency": round((res1["efficiency"] + res2["efficiency"]) / 2, 4),
            "route": [],
            "route_ids": [],
            "workload_balance": balance,
            "utilization": 1.0,
            "truck_packages": len(packages),
        })

    return results


# ---------------------------------------------------------------------------
# Multi-run orchestrator
# ---------------------------------------------------------------------------

def run_all_experiments(graph, std_packages, long_packages, run_id, seed):
    """Run all three experiments and return result rows."""
    rows = []

    print(f"\n  --- Experiment 1: Single Truck ({len(std_packages)} packages) ---")
    for res in experiment_1(graph, std_packages):
        res["run"] = run_id
        res["seed"] = seed
        res["num_packages"] = len(std_packages)
        rows.append(res)

    print(f"\n  --- Experiment 2: Long-Distance ({len(long_packages)} packages) ---")
    for res in experiment_2(graph, long_packages):
        res["run"] = run_id
        res["seed"] = seed
        res["num_packages"] = len(long_packages)
        rows.append(res)

    print(f"\n  --- Experiment 3: Two Trucks ({len(std_packages)} packages) ---")
    for res in experiment_3(graph, std_packages):
        res["run"] = run_id
        res["seed"] = seed
        res["num_packages"] = res.get("truck_packages", len(std_packages))
        rows.append(res)

    return rows


# ---------------------------------------------------------------------------
# Excel export
# ---------------------------------------------------------------------------

_HEADER_FILL = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
_HEADER_FONT = Font(bold=True, color="FFFFFF", size=11)
_THIN_BORDER = Border(
    left=Side(style="thin"),
    right=Side(style="thin"),
    top=Side(style="thin"),
    bottom=Side(style="thin"),
)

_COLUMNS = [
    ("Run",              "run",              6),
    ("Seed",             "seed",             6),
    ("Packages",         "num_packages",     9),
    ("Experiment",       "experiment",       24),
    ("Vehicle",          "vehicle",          12),
    ("Algorithm",        "algorithm",        22),
    ("Stops",            "stops",            7),
    ("Distance (km)",    "distance_km",      14),
    ("Time (s)",         "time_s",           10),
    ("Memory (KB)",      "memory_kb",        12),
    ("Efficiency",       "efficiency",       10),
    ("Balance",          "workload_balance", 10),
    ("Utilization",      "utilization",      10),
    ("Route",            "route",            60),
]


def _mean(vals):
    return sum(vals) / len(vals) if vals else 0.0

def _stdev(vals):
    if len(vals) < 2:
        return 0.0
    m = _mean(vals)
    return math.sqrt(sum((v - m) ** 2 for v in vals) / (len(vals) - 1))

def _ci95(vals):
    """95% confidence interval half-width (t ≈ 1.96 for large n)."""
    n = len(vals)
    if n < 2:
        return 0.0
    return 1.96 * _stdev(vals) / math.sqrt(n)


def export_to_excel(all_rows, filename="experiment_results.xlsx"):
    wb = Workbook()

    # ── Sheet 1: Raw Data ──
    ws = wb.active
    ws.title = "Raw Data"
    for col_idx, (header, _key, width) in enumerate(_COLUMNS, start=1):
        cell = ws.cell(row=1, column=col_idx, value=header)
        cell.font = _HEADER_FONT
        cell.fill = _HEADER_FILL
        cell.alignment = Alignment(horizontal="center")
        cell.border = _THIN_BORDER
        ws.column_dimensions[get_column_letter(col_idx)].width = width

    for row_idx, row_data in enumerate(all_rows, start=2):
        for col_idx, (_header, key, _w) in enumerate(_COLUMNS, start=1):
            value = row_data.get(key, "")
            if key == "route":
                value = " -> ".join(str(n) for n in value) if value else ""
            cell = ws.cell(row=row_idx, column=col_idx, value=value)
            cell.border = _THIN_BORDER
            if key in ("distance_km", "time_s", "memory_kb", "efficiency",
                       "workload_balance", "utilization"):
                cell.number_format = "0.0000"
    ws.auto_filter.ref = ws.dimensions
    ws.freeze_panes = "A2"

    # ── Sheet 2: Summary with confidence intervals ──
    ws2 = wb.create_sheet("Summary")
    summary_headers = [
        "Experiment", "Algorithm", "Runs",
        "Avg Distance", "± CI (dist)",
        "Avg Time (s)", "± CI (time)",
        "Avg Memory (KB)", "± CI (mem)",
        "Avg Efficiency", "Avg Balance",
        "Min Dist", "Max Dist", "Min Time", "Max Time",
    ]
    for col_idx, header in enumerate(summary_headers, start=1):
        cell = ws2.cell(row=1, column=col_idx, value=header)
        cell.font = _HEADER_FONT
        cell.fill = _HEADER_FILL
        cell.alignment = Alignment(horizontal="center")
        cell.border = _THIN_BORDER
        ws2.column_dimensions[get_column_letter(col_idx)].width = 16

    groups = defaultdict(list)
    for r in all_rows:
        groups[(r["experiment"], r["algorithm"])].append(r)

    for s_row, ((exp, algo), items) in enumerate(groups.items(), start=2):
        dists = [i["distance_km"] for i in items]
        times = [i["time_s"] for i in items]
        mems  = [i.get("memory_kb", 0) for i in items]
        effs  = [i.get("efficiency", 0) for i in items]
        bals  = [i.get("workload_balance", 0) for i in items
                 if i.get("workload_balance") is not None]
        values = [
            exp, algo, len(items),
            round(_mean(dists), 4), round(_ci95(dists), 4),
            round(_mean(times), 4), round(_ci95(times), 4),
            round(_mean(mems), 2),  round(_ci95(mems), 2),
            round(_mean(effs), 4),
            round(_mean(bals), 4) if bals else "",
            min(dists), max(dists),
            round(min(times), 4), round(max(times), 4),
        ]
        for col_idx, val in enumerate(values, start=1):
            cell = ws2.cell(row=s_row, column=col_idx, value=val)
            cell.border = _THIN_BORDER
            if col_idx >= 4:
                cell.number_format = "0.0000"
    ws2.auto_filter.ref = ws2.dimensions
    ws2.freeze_panes = "A2"

    try:
        wb.save(filename)
    except PermissionError:
        base, ext = os.path.splitext(filename)
        alt = f"{base}_{int(time.time())}{ext}"
        print(f"\n  [warn] {filename} is locked - saving as {alt}")
        wb.save(alt)
        filename = alt

    print(f"\nResults exported to {filename}")
