from math import inf
from random import Random
from time import perf_counter_ns


class RoutingBenchmark:
    """Times Dijkstra with a minimum heap against a linear-scan baseline on synthetic networks."""

    def __init__(self, network):
        self.network = network

    @staticmethod
    def scan_route(graph, start, end):
        remaining = set(graph)
        times = {node: inf for node in graph}
        times[start] = 0
        previous = {}
        while remaining:
            # The baseline scans all remaining locations to choose the next one.
            node = min(remaining, key=times.get)
            # Every remaining location is unreachable from the start.
            if times[node] == inf:
                break
            if node == end:
                path = [end]
                while path[-1] != start:
                    path.append(previous[path[-1]])
                return path[::-1], times[end]
            remaining.remove(node)
            for neighbour, cost in graph[node]:
                arrival = times[node] + cost
                if arrival < times[neighbour]:
                    times[neighbour] = arrival
                    previous[neighbour] = node
        return [], None

    @staticmethod
    def benchmark_network(size, seed):
        if size < 7:
            raise ValueError("At least seven nodes are needed for 3V distinct links.")
        rng = Random(seed)
        # Link each new location to an earlier one so the network starts connected.
        edges = {(rng.randrange(node), node) for node in range(1, size)}
        # Sorted endpoints keep a two-way link from being counted twice.
        while len(edges) < 3 * size:
            edges.add(tuple(sorted(rng.sample(range(size), 2))))
        graph = {node: [] for node in range(size)}
        for a, b in sorted(edges):
            cost = rng.randint(1, 20)
            graph[a].append((b, cost))
            graph[b].append((a, cost))
        requests = [rng.sample(range(size), 2) for _ in range(10)]
        return graph, requests

    def measure_routes(self):
        samples = []
        methods = [("Heap", self.network.shortest_path), ("Scan", self.scan_route)]
        for size in (50, 200, 500):
            for seed in (41, 42, 43):
                graph, requests = self.benchmark_network(size, seed)
                # Check both methods on identical trips before starting the timer.
                for start, end in requests:
                    assert self.network.shortest_path(graph, start, end)[1] == self.scan_route(graph, start, end)[1]
                for repeat in range(5):
                    # Alternate the running order so one method does not always go first.
                    order = methods if (seed + repeat) % 2 else methods[::-1]
                    for name, search in order:
                        before = perf_counter_ns()
                        for start, end in requests:
                            search(graph, start, end)
                        # Convert the batch time from nanoseconds to milliseconds per request.
                        ms = (perf_counter_ns() - before) / 1_000_000 / len(requests)
                        samples.append((size, seed, repeat, name, ms))
        return samples
