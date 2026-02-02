# main.py
from db.connection import get_connection
from db.repositories.map_repo import MapRepository
from db.repositories.package_repo import PackageRepository
from db.repositories.vehicle_repo import VehicleRepository
from routing.graph import RoadGraph
from experiments import *

def main():
    conn = get_connection()

    graph = MapRepository(conn).load_graph()
    road_graph = RoadGraph(graph)

    packages = PackageRepository(conn).get_all_packages()
    vehicles = VehicleRepository(conn)

    experiment_truck(road_graph, packages)
    experiment_single_bike(road_graph, packages)
    experiment_multiple_bikes(road_graph, packages)

if __name__ == "__main__":
    main()