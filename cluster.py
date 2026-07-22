import numpy as np
import pandas as pd
import pulp

class Cluster: 
    def __init__(self, data, capacity, num_vehicles=None, depot_coords=(0.0, 0.0), min_capacity_ratio=0.0):
        self.data = data 
        self.capacity = capacity
        self.depot_coords = depot_coords
        self.processed_data = None
        self.num_vehicles = num_vehicles
        self.min_capacity_ratio = min_capacity_ratio

    def preprocess(self):
        data = self.data.copy()
        
        data = data[
            data['lat'].between(-90, 90) &
            data['long'].between(-180, 180) &
            (data['lat'] != 0.0) &
            (data['long'] != 0.0)
        ]
        
        new_data = []
        for (lat, lon), group in data.groupby(['lat', 'long']):
            total_demand = group['demand'].sum()
            new_data.append([
                len(new_data) + 1,
                f"Customer_{len(new_data) + 1}",
                lat,
                lon,
                total_demand
            ])

        self.processed_data = pd.DataFrame(new_data, columns=['id', 'name', 'lat', 'long', 'demand'])
        return self.processed_data

    def solve(self):
        if self.processed_data is None:
            self.preprocess()
            
        stops = self.processed_data.to_dict('records')
        N = len(stops)

        if N == 0:
            raise ValueError("No valid stops found after preprocessing.")

        total_demand = self.processed_data['demand'].sum()
        min_vehicles_needed = int(np.ceil(total_demand / self.capacity))
        
        # Ensure K never exceeds total number of stops N
        if self.num_vehicles is None:
            K = min(min_vehicles_needed, N)
        else:
            K = min(max(self.num_vehicles, min_vehicles_needed), N)

        coords = np.array([[s['lat'], s['long']] for s in stops])
        dist_matrix = np.linalg.norm(coords[:, np.newaxis] - coords, axis=2)

        prob = pulp.LpProblem("Capacitated_Clustering", pulp.LpMinimize)

        X = pulp.LpVariable.dicts("Assign", ((i, k) for i in range(N) for k in range(N)), cat=pulp.LpBinary)
        Y = pulp.LpVariable.dicts("Center", (k for k in range(N)), cat=pulp.LpBinary)

        prob += pulp.lpSum(dist_matrix[i][k] * X[i, k] for i in range(N) for k in range(N))

        for i in range(N):
            prob += pulp.lpSum(X[i, k] for k in range(N)) == 1

        min_load = self.capacity * self.min_capacity_ratio

        for k in range(N):
            cluster_demand = pulp.lpSum(stops[i]['demand'] * X[i, k] for i in range(N))
            prob += cluster_demand <= self.capacity * Y[k]
            prob += cluster_demand >= min_load * Y[k]

        for i in range(N):
            for k in range(N):
                prob += X[i, k] <= Y[k]

        prob += pulp.lpSum(Y[k] for k in range(N)) == K

        prob.solve(pulp.PULP_CBC_CMD(msg=False))

        if pulp.LpStatus[prob.status] != 'Optimal':
            raise ValueError(
                f"Infeasible: Cannot allocate {N} stops across {K} vehicles with capacity {self.capacity}. "
                f"Try lowering min_capacity_ratio to 0 or increasing vehicle capacity."
            )

        cluster_payload = {}
        cluster_count = 0
        
        depot_row = pd.DataFrame([{
            'id': 'DEPOT',
            'name': 'Warehouse',
            'lat': self.depot_coords[0],
            'long': self.depot_coords[1],
            'demand': 0
        }])

        for k in range(N):
            if pulp.value(Y[k]) == 1:
                assigned_indices = [i for i in range(N) if pulp.value(X[i, k]) == 1]
                cluster_df = self.processed_data.iloc[assigned_indices].copy()
                full_route_df = pd.concat([depot_row, cluster_df], ignore_index=True)
                
                cluster_name = f"Vehicle_{cluster_count + 1}"
                cluster_payload[cluster_name] = {
                    "total_demand": int(cluster_df['demand'].sum()),
                    "capacity_limit": self.capacity,
                    "stops_df": full_route_df
                }
                cluster_count += 1

        return cluster_payload