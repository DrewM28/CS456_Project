import math
import random
from models.package import Package

# Lat/Lon bounds for the St. Louis metro area
MIN_LAT = 38.48234770
MAX_LAT = 38.85645240
MIN_LON = -90.57799270
MAX_LON = -89.86317400


def _haversine(lat1, lon1, lat2, lon2):
    """Great-circle distance in km between two lat/lon points."""
    R = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat / 2) ** 2
         + math.cos(math.radians(lat1))
         * math.cos(math.radians(lat2))
         * math.sin(dlon / 2) ** 2)
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def make_random_packages(count, seed=None):
    """Generate `count` packages with random pickup/dropoff within bounds."""
    if seed is not None:
        random.seed(seed)

    packages = []
    for i in range(count):
        pickup_lat  = random.uniform(MIN_LAT, MAX_LAT)
        pickup_lon  = random.uniform(MIN_LON, MAX_LON)
        dropoff_lat = random.uniform(MIN_LAT, MAX_LAT)
        dropoff_lon = random.uniform(MIN_LON, MAX_LON)
        weight      = random.randint(1, 5)

        packages.append(Package(
            pickup_lat=pickup_lat,
            pickup_lon=pickup_lon,
            dropoff_lat=dropoff_lat,
            dropoff_lon=dropoff_lon,
            weight=weight,
            package_id=i + 1,
        ))

    return packages


def make_long_distance_packages(count, min_km=10.0, seed=None):
    """Generate packages where pickup→dropoff straight-line distance ≥ min_km."""
    if seed is not None:
        random.seed(seed)

    packages = []
    attempts = 0
    while len(packages) < count and attempts < count * 200:
        attempts += 1
        pickup_lat  = random.uniform(MIN_LAT, MAX_LAT)
        pickup_lon  = random.uniform(MIN_LON, MAX_LON)
        dropoff_lat = random.uniform(MIN_LAT, MAX_LAT)
        dropoff_lon = random.uniform(MIN_LON, MAX_LON)
        dist = _haversine(pickup_lat, pickup_lon, dropoff_lat, dropoff_lon)
        if dist < min_km:
            continue
        weight = random.randint(1, 5)
        packages.append(Package(
            pickup_lat=pickup_lat,
            pickup_lon=pickup_lon,
            dropoff_lat=dropoff_lat,
            dropoff_lon=dropoff_lon,
            weight=weight,
            package_id=len(packages) + 1,
        ))

    return packages


def get_bounding_box(packages, padding=0.01):
    """Compute a single lat/lon bounding box that covers every package location."""
    all_lats = []
    all_lons = []
    for p in packages:
        all_lats.extend([p.pickup_lat, p.dropoff_lat])
        all_lons.extend([p.pickup_lon, p.dropoff_lon])

    return {
        "minLat": min(all_lats) - padding,
        "maxLat": max(all_lats) + padding,
        "minLon": min(all_lons) - padding,
        "maxLon": max(all_lons) + padding,
    }


def get_point_boxes(packages, radius=0.005):
    """
    Create a small bounding box around each pickup and dropoff point.

    radius ≈ 0.005 degrees ~ 0.55 km, so each box covers roughly a
    1.1 km × 1.1 km neighbourhood — enough to snap each point to
    nearby streets without pulling in too many nodes for Floyd-Warshall.

    Returns a list of (minLat, maxLat, minLon, maxLon) tuples,
    deduplicated so nearby points share a box.
    """
    points = set()
    for p in packages:
        # Round to 3 decimals (~100 m) so nearby points share a box
        points.add((round(p.pickup_lat, 3),  round(p.pickup_lon, 3)))
        points.add((round(p.dropoff_lat, 3), round(p.dropoff_lon, 3)))

    # Main boxes
    boxes = [(lat - radius, lat + radius, lon - radius, lon + radius) for lat, lon in points]

    # Add connector boxes between each pair of points
    point_list = list(points)
    for i in range(len(point_list)):
        for j in range(i + 1, len(point_list)):
            lat1, lon1 = point_list[i]
            lat2, lon2 = point_list[j]
            # If boxes overlap, skip
            if abs(lat1 - lat2) < 2 * radius and abs(lon1 - lon2) < 2 * radius:
                continue
            # Connector box: covers the straight line between centers, with some padding
            minLat = min(lat1, lat2) - 0.5 * radius
            maxLat = max(lat1, lat2) + 0.5 * radius
            minLon = min(lon1, lon2) - 0.5 * radius
            maxLon = max(lon1, lon2) + 0.5 * radius
            boxes.append((minLat, maxLat, minLon, maxLon))

    # Deduplicate boxes
    unique_boxes = list({(round(b[0], 5), round(b[1], 5), round(b[2], 5), round(b[3], 5)) for b in boxes})
    return unique_boxes
