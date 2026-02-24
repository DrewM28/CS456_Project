import time


class GreedyRouter:
    """
    Greedy nearest-neighbor delivery router.

    Enforces pickup-before-dropoff ordering: a package's dropoff node
    only becomes a valid candidate after its pickup node has been visited.
    """

    def __init__(self, road_graph):
        self.road_graph = road_graph

    def compute_route(
        self,
        start_node: int,
        packages: list,
        return_to_depot: bool = False,
    ) -> dict:
        """
        Compute a delivery route visiting every package's pickup then dropoff.

        Parameters
        ----------
        start_node : int
            The depot / starting node id.
        packages : list[Package]
            Packages to deliver (each has pickup_node, dropoff_node, id).
        return_to_depot : bool
            If True, append the path back to *start_node* at the end.

        Returns
        -------
        dict with keys:
            route          – ordered major-stop nodes (pickups & dropoffs only)
            full_path      – road-level node sequence including intermediates
            total_distance – cumulative distance travelled (float)
            runtime_ms     – wall-clock time in milliseconds
            delivery_log   – list of (node, action, package_id) tuples
        """
        t0 = time.perf_counter()

        # -- bookkeeping ---------------------------------------------------
        picked_up = set()   # package ids whose pickup has been visited
        delivered = set()   # package ids whose dropoff has been visited

        route = []          # major stop nodes only
        full_path = [start_node]
        total_distance = 0.0
        delivery_log = []   # (node, "PICKUP" | "DROPOFF", package_id)

        current = start_node

        # -- main loop: keep going until every package is delivered ---------
        while len(delivered) < len(packages):
            best_node = None
            best_dist = float("inf")
            best_action = None
            best_pkg = None

            for pkg in packages:
                pid = pkg.id

                # --- pickup candidate ---
                if pid not in picked_up and pid not in delivered:
                    node = pkg.pickup_node
                    dist = self._safe_distance(current, node)
                    if dist < best_dist:
                        best_dist = dist
                        best_node = node
                        best_action = "PICKUP"
                        best_pkg = pkg

                # --- dropoff candidate (only if already picked up) ---
                if pid in picked_up and pid not in delivered:
                    node = pkg.dropoff_node
                    dist = self._safe_distance(current, node)
                    if dist < best_dist:
                        best_dist = dist
                        best_node = node
                        best_action = "DROPOFF"
                        best_pkg = pkg

            # If no reachable candidate was found, break to avoid an
            # infinite loop (remaining packages are unreachable).
            if best_node is None or best_dist == float("inf"):
                break

            # --- extend path with the road-level segment ------------------
            segment = self._safe_path(current, best_node)
            if segment is not None and len(segment) > 1:
                full_path.extend(segment[1:])  # skip duplicate of current

            total_distance += best_dist
            route.append(best_node)
            current = best_node

            # --- record action --------------------------------------------
            if best_action == "PICKUP":
                picked_up.add(best_pkg.id)
            else:
                delivered.add(best_pkg.id)

            delivery_log.append((best_node, best_action, best_pkg.id))

        # -- optional return to depot --------------------------------------
        if return_to_depot and current != start_node:
            depot_dist = self._safe_distance(current, start_node)
            if depot_dist < float("inf"):
                segment = self._safe_path(current, start_node)
                if segment is not None and len(segment) > 1:
                    full_path.extend(segment[1:])
                total_distance += depot_dist
                route.append(start_node)

        runtime_ms = (time.perf_counter() - t0) * 1000.0

        return {
            "route": route,
            "full_path": full_path,
            "total_distance": total_distance,
            "runtime_ms": runtime_ms,
            "delivery_log": delivery_log,
        }

    # -- helpers -----------------------------------------------------------

    def _safe_distance(self, source: int, target: int) -> float:
        """Return Dijkstra distance, or inf if the target is unreachable."""
        try:
            return self.road_graph.dijkstra_distance(source, target)
        except Exception:
            return float("inf")

    def _safe_path(self, source: int, target: int):
        """Return Dijkstra path, or None if the target is unreachable."""
        try:
            return self.road_graph.dijkstra_path(source, target)
        except Exception:
            return None
