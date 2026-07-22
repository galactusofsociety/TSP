import pandas as pd
from cluster import Cluster
from TspSolver import TSP

class FleetOptimizationEngine:

    def __init__(self, raw_data, capacity, num_vehicles=None, depot_coords=(0.0, 0.0), min_capacity_ratio=0.0):
        self.raw_data = raw_data
        self.capacity = capacity
        self.num_vehicles = num_vehicles
        self.depot_coords = depot_coords
        self.min_capacity_ratio = min_capacity_ratio
        self.cluster_engine = None
        self.clusters = None

    def fit(self):
        self.cluster_engine = Cluster(
            data=self.raw_data,
            capacity=self.capacity,
            num_vehicles=self.num_vehicles,
            depot_coords=self.depot_coords,
            min_capacity_ratio=self.min_capacity_ratio
        )
        self.clusters = self.cluster_engine.solve()
        return self

    def optimize_routes(self):
        if self.clusters is None:
            self.fit()

        final_dispatch_plan = {
            "summary": {
                "total_vehicles": len(self.clusters),
                "total_fleet_distance_km": 0.0
            },
            "routes": {}
        }

        total_distance = 0.0

        for vehicle_id, payload in self.clusters.items():
            stops_df = payload['stops_df']
            coords = list(zip(stops_df['lat'], stops_df['long']))
            
            tsp_solver = TSP(cluster_size=len(coords), data=coords)
            route_distance_km, path_indices = tsp_solver.held_karp()

            ordered_stops = stops_df.iloc[path_indices].copy().reset_index(drop=True)
            total_distance += route_distance_km

            final_dispatch_plan["routes"][vehicle_id] = {
                "total_demand": payload["total_demand"],
                "capacity_limit": payload["capacity_limit"],
                "route_distance_km": round(route_distance_km, 2),
                "waypoint_sequence": path_indices,
                "ordered_stops_df": ordered_stops
            }

        final_dispatch_plan["summary"]["total_fleet_distance_km"] = round(total_distance, 2)
        return final_dispatch_plan