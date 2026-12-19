from math import factorial
from statistics import median
from time import perf_counter, perf_counter_ns


class DeliveryExperiments:
    """Compares request batches, tour orders, shelter access and worker counts for the delivery planner."""

    def __init__(self, planner, depot, shelters, trial_cost):
        self.planner = planner
        self.network = planner.network
        self.depot = depot
        self.shelters = shelters
        self.trial_cost = trial_cost

    @staticmethod
    def median_ms(task, repeats=5):
        samples = []
        for _ in range(repeats):
            start = perf_counter()
            task()
            samples.append(1000 * (perf_counter() - start))
        return median(samples)

    def compare_requests(self):
        graph = self.network.road_graph()
        # Use additional existing nodes in the synthetic network as temporary delivery points.
        for stops in (self.shelters, (*self.shelters, "O", "G", "L", "A"), tuple(n for n in graph if n != self.depot)):
            reference = self.planner.delivery_times(graph, self.depot, stops)
            for workers in (1, 4):
                def run():
                    return self.planner.delivery_times(graph, self.depot, stops, workers)
                assert run() == reference
                print(f"{len(reference):3} requests | {workers} worker(s) | {self.median_ms(run):.3f} ms per batch")

    def compare_orders(self):
        graph = self.network.road_graph()
        # Kololo, Mengo and Kibuli are shelters. Kawempe is a temporary fourth extra stop.
        for stops in (self.shelters, (*self.shelters, "O", "G"), (*self.shelters, "O", "G", "L", "A")):
            costs = self.planner.delivery_times(graph, self.depot, stops)
            greedy_trip = self.planner.delivery_plan(costs, self.depot, stops)
            optimal = self.planner.delivery_plan(costs, self.depot, stops, exact=True)
            assert optimal[1] <= greedy_trip[1]
            if len(stops) == 3:
                assert optimal[1] <= self.trial_cost
            print(f"{len(stops)} stops | {factorial(len(stops))} orders | extra minutes {greedy_trip[1] - optimal[1]}")
            for exact, label in [(False, "Nearest"), (True, "Exact")]:
                route, duration, blocked = self.planner.delivery_plan(costs, self.depot, stops, exact)
                assert not blocked and route[0] == route[-1] == self.depot
                assert sorted(route[1:-1]) == sorted(stops)
                elapsed = self.median_ms(lambda: self.planner.delivery_plan(costs, self.depot, stops, exact))
                print(f"  {label:7} {' → '.join(route)} | {duration} min | {elapsed:.4f} ms to plan")

    def check_shelter_access(self):
        # The two closures disconnect Kyambogo without isolating the other shelters.
        for closed in [(), ("S07", "S08"), ()]:
            graph = self.network.road_graph(closed)
            costs = self.planner.delivery_times(graph, self.depot, self.shelters, workers=4)
            assert costs == self.planner.delivery_times(graph, self.depot, self.shelters)
            for exact in (False, True):
                route, duration, blocked = self.planner.delivery_plan(costs, self.depot, self.shelters, exact)
                if closed:
                    assert blocked == ("Y",) and not route and duration is None
                else:
                    assert not blocked and duration == 18
            print("Roads closed:", closed or "none", "|", "Review Kyambogo" if blocked else "18 min")

    def worker_experiment(self):
        graph = self.network.road_graph()
        groups = [self.shelters, (*self.shelters, "O", "G", "L", "A"),
                  tuple(node for node in graph if node != self.depot)]
        limits = [1, 2, 4, 8]
        results = {}
        for stops in groups:
            expected = self.planner.delivery_times(graph, self.depot, stops)
            assert len(expected) == len(stops) * (len(stops) + 1)
            samples = {w: [] for w in limits}
            for turn in range(8):
                shift = turn % len(limits)
                for w in limits[shift:] + limits[:shift]:
                    start = perf_counter_ns()
                    table = self.planner.delivery_times(graph, self.depot, stops, workers=w)
                    elapsed = (perf_counter_ns() - start) / 1_000_000
                    # A faster result only counts if every journey has the same cost.
                    assert table == expected, (len(expected), w)
                    samples[w].append(elapsed)
            results[len(expected)] = samples
        return results
