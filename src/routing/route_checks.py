from math import inf, isfinite
from random import Random
from statistics import median, quantiles


class RouteChecks:
    """Tests the routes under flooding and uncertain times, and checks Dijkstra against Floyd–Warshall."""

    def __init__(self, network, scenarios):
        self.network = network
        self.places = network.places
        self.segments = network.segments
        self.scenarios = scenarios

    def routing_sensitivity(self):
        for label in ("Open", "Southern flood"):
            path, duration = self.network.find_route("M", "S", self.scenarios[label])
            print(label, "→", " → ".join(self.places[node][0] for node in path), duration, "min")

        # At 8 minutes on S02, both routes take 11 minutes. Check either side of that tie.
        for value in (5, 6, 8, 9):
            path, duration = self.network.find_route("M", "B", travel_times={"S02": value})
            assert duration == min(3 + value, 11)
            via = "both routes tie" if value == 8 else self.places[path[1]][0]
            print(f"S02 = {value} min | fastest trip = {duration} min | {via}")

        # A fixed seed lets us repeat the same sequence of simulated travel times.
        rng = Random(8202)
        durations = []
        via_kalerwe = 0
        for _ in range(1000):
            # Draw one time per segment so both directions share the same conditions.
            estimates = {key: cost * rng.uniform(0.8, 1.2)
                         for key, (_, _, _, cost) in self.segments.items()}
            path, minutes = self.network.find_route("M", "B", travel_times=estimates)
            durations.append(minutes)
            via_kalerwe += path[1] == "K"
        # About 95% of the simulated trips finish within this time.
        p95 = quantiles(durations, n=100, method="inclusive")[94]
        print(f"Median {median(durations):.2f} min | 95th percentile {p95:.2f} min")
        print(f"Kalerwe selected in {via_kalerwe} of {len(durations)} trials")

    def check_snapshot(self, closed):
        graph = self.network.road_graph(closed)
        # Start with zero for each trip to itself and infinity for all other pairs.
        costs = {(a, b): (0 if a == b else inf) for a in self.places for b in self.places}
        for key, (_, a, b, minutes) in self.segments.items():
            if key not in closed:
                costs[a, b] = costs[b, a] = min(costs[a, b], minutes)
        # Floyd–Warshall checks whether passing through this location shortens a trip.
        for via in self.places:
            for a in self.places:
                for b in self.places:
                    costs[a, b] = min(costs[a, b], costs[a, via] + costs[via, b])
        for a in self.places:
            # Compare the reference times with Dijkstra and check access independently using BFS.
            connected = self.network.reachable_from(graph, a)
            for b in self.places:
                path, duration = self.network.shortest_path(graph, a, b)
                assert (b in connected) == isfinite(costs[a, b])
                if b not in connected:
                    assert (path, duration) == ([], None)
                else:
                    assert path[0] == a and path[-1] == b
                    # Sum the actual road times to catch an incorrect path even if the reported total is right.
                    total = sum(dict(graph[u])[v] for u, v in zip(path, path[1:]))
                    assert total == duration == costs[a, b], (a, b, closed)
        return len(graph) ** 2
