from collections import deque
from heapq import heappop, heappush
from math import inf, isfinite


class RoadNetwork:
    """The road map as an adjacency list, with Dijkstra for routes and BFS for reachability."""

    def __init__(self, places, segments):
        self.places = places
        self.segments = segments

    def road_graph(self, closed=(), travel_times=None):
        closed = set(closed)
        changes = {} if travel_times is None else dict(travel_times)
        # Check road IDs first so a typing error cannot silently leave a road open.
        unknown = (closed | changes.keys()) - self.segments.keys()
        if unknown:
            raise ValueError(f"Unknown segments: {sorted(unknown)}")

        # Keep every location in the graph, even if all its access roads close.
        graph = {node: [] for node in self.places}
        for key, (_, start, end, normal) in self.segments.items():
            minutes = changes.get(key, normal)
            if not isfinite(minutes) or minutes < 0:
                raise ValueError(f"Invalid travel time for {key}")
            # Add both directions of each open road using the same travel time.
            if key not in closed:
                graph[start].append((end, minutes))
                graph[end].append((start, minutes))
        return graph

    @staticmethod
    def shortest_path(graph, start, end):
        if start not in graph or end not in graph:
            raise ValueError("Unknown start or destination")
        best = {start: 0}
        previous = {}
        # The heap stores (minutes from the start, location ID) so the quickest option comes first.
        pending = [(0, start)]

        while pending:
            elapsed, node = heappop(pending)
            if elapsed > best[node]:
                continue  # A shorter route has replaced this heap entry.
            # With non-negative times, the destination is settled when its best entry leaves the heap.
            if node == end:
                # Trace the route back to the start, then reverse it for the crew.
                path = [end]
                while path[-1] != start:
                    path.append(previous[path[-1]])
                return path[::-1], elapsed

            for neighbour, minutes in graph[node]:
                arrival = elapsed + minutes
                # Record the new arrival time and the location that led to it together.
                if arrival < best.get(neighbour, inf):
                    best[neighbour] = arrival
                    previous[neighbour] = node
                    heappush(pending, (arrival, neighbour))
        # An empty heap means there is no open route to the destination.
        return [], None

    def find_route(self, start, end, closed=(), travel_times=None):
        return self.shortest_path(self.road_graph(closed, travel_times), start, end)

    @staticmethod
    def reachable_from(graph, start):
        visited = {start}
        queue = deque([start])
        while queue:
            node = queue.popleft()
            # For reachability, only the connection matters. Travel time can be ignored.
            for neighbour, _ in graph[node]:
                if neighbour not in visited:
                    visited.add(neighbour)
                    queue.append(neighbour)
        return visited
