import pandas as pd
from DataIngest import generate_data
from model import FleetOptimizationEngine

def run_pipeline():
    STOPS_COUNT = 20
    CENTER_LAT = 20.00
    CENTER_LNG = 20.00
    
    VEHICLE_CAPACITY = 10
    NUM_VEHICLES = 3
    DEPOT_COORDINATES = (CENTER_LAT, CENTER_LNG)

    raw_stops_df = generate_data(
        stops=STOPS_COUNT, 
        clt=CENTER_LAT, 
        clg=CENTER_LNG
    )

    engine = FleetOptimizationEngine(
        raw_data=raw_stops_df,
        capacity=VEHICLE_CAPACITY,
        num_vehicles=NUM_VEHICLES,
        depot_coords=DEPOT_COORDINATES
    )

    dispatch_plan = engine.optimize_routes()

    print(f"Total Fleet Distance: {dispatch_plan['summary']['total_fleet_distance_km']} km")
    print(f"Total Active Vehicles: {dispatch_plan['summary']['total_vehicles']}")
    
    for vehicle_id, details in dispatch_plan["routes"].items():
        print(f"\n--- {vehicle_id} ---")
        print(f"Distance: {details['route_distance_km']} km")
        print(f"Demand Load: {details['total_demand']} / {details['capacity_limit']}")
        print("Sequence:")
        print(details["ordered_stops_df"][['id', 'name', 'lat', 'long', 'demand']])

if __name__ == "__main__":
    run_pipeline()