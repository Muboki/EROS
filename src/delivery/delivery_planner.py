from concurrent.futures import ThreadPoolExecutor
from itertools import permutations


class DeliveryPlanner:
    """Builds the travel table between delivery stops and plans the van's round trip."""

    def __init__(self, network):
        self.network = network

    def delivery_times(self, graph, base, stops, workers=1):
        nodes = (base, *stops)
        if len(set(nodes)) != len(nodes) or workers < 1:
            raise ValueError("Choose distinct stops and at least one worker")
        pairs = list(permutations(nodes, 2))

        def minutes(pair):
            # Each request reads the same graph and keeps its own search state.
            return self.network.shortest_path(graph, *pair)[1]

        if workers == 1:
            return dict(zip(pairs, map(minutes, pairs)))
        with ThreadPoolExecutor(max_workers=workers) as pool:
            # map returns results in input order even if a later request finishes first.
            return dict(zip(pairs, pool.map(minutes, pairs)))

    @staticmethod
    def delivery_plan(costs, base, stops, exact=False):
        stops = tuple(stops)
        # A closed tour needs a route to each shelter and back to the depot.
        blocked = tuple(s for s in stops if costs[base, s] is None or costs[s, base] is None)
        if blocked:
            return (), None, blocked
        if not stops:
            return (base,), 0, ()

        def tour(order):
            route = (base, *order, base)
            return sum(costs[a, b] for a, b in zip(route, route[1:])), route

        if exact:
            # Evaluate one order at a time instead of storing all possible tours.
            duration, route = min(tour(order) for order in permutations(stops))
        else:
            remaining = set(stops)
            order = []
            current = base
            while remaining:
                # Break equal travel times by location ID for reproducible results.
                current = min(remaining, key=lambda s: (costs[current, s], s))
                order.append(current)
                remaining.remove(current)
            duration, route = tour(order)
        return route, duration, ()
