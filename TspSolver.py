import math

class TSP:

    def __init__(self, cluster_size, data):
        self.cluster_size = cluster_size
        self.data = data
        self.memo = {}

    @staticmethod
    def haversine_distance(coord1, coord2):
        R = 6371.0
        lat1, lon1 = map(math.radians, coord1)
        lat2, lon2 = map(math.radians, coord2)

        dlat = lat2 - lat1
        dlon = lon2 - lon1

        a = (
            math.sin(dlat / 2) ** 2
            + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
        )
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

        return R * c

    def compute_distances(self):
        n = len(self.data)
        matrix = [[0.0] * n for _ in range(n)]

        for i in range(n):
            for j in range(n):
                if i != j:
                    matrix[i][j] = self.haversine_distance(
                        self.data[i], self.data[j]
                    )

        return matrix

    def held_karp(self):
        dist_matrix = self.compute_distances()
        n = len(self.data)
        self.memo = {}

        def _tsp(mask, current_city):
            if mask == (1 << n) - 1:
                return dist_matrix[current_city][0], [0]

            state = (mask, current_city)
            if state in self.memo:
                return self.memo[state]

            min_cost = math.inf
            best_path = []

            for next_city in range(n):
                if not (mask & (1 << next_city)):
                    new_mask = mask | (1 << next_city)
                    cost, path = _tsp(new_mask, next_city)
                    total_cost = dist_matrix[current_city][next_city] + cost

                    if total_cost < min_cost:
                        min_cost = total_cost
                        best_path = [next_city] + path

            self.memo[state] = (min_cost, best_path)
            return min_cost, best_path

        min_cost, path = _tsp(1, 0)
        full_path = [0] + path
        return min_cost, full_path