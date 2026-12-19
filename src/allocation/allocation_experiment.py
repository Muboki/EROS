from random import Random
from time import perf_counter

from .prioritization_allocation import PrioritizationAndAllocation


class AllocationExperiment:
    """made-up busy days, planned with first-come, priority (greedy) and exact, to compare waits and speed."""

    SIZES = [4, 8, 12, 16, 20, 24]
    DAYS_PER_SIZE = 20
    EXACT_UP_TO = 16  #the exact plan gets too slow after this (see 2.6)

    def __init__(self, places, fleet, network):
        self.places = places
        self.fleet = fleet
        self.network = network
        self.results = []  #one row for each day and method, filled in by run

        #incidents can happen anywhere except at a hospital.
        self.incident_sites = [place for place, (name, role, x, y) in places.items() if role != "hospital"]

    def random_day(self, size, seed):
        """a made-up busy day with size incidents, reported between minute 0 and minute 10."""
        rng = Random(seed)
        day = []
        for number in range(1, size + 1):
            day.append({"id": f"I{number:02d}",
                        "site": rng.choice(self.incident_sites),
                        "severity": rng.choices(["critical", "serious", "moderate"], weights=[2, 3, 5])[0],
                        "need": rng.choices(["medical", "rescue", "supplies"], weights=[6, 2, 2])[0],
                        "arrival": rng.randint(0, 10),
                        "units_needed": 1})
        return day

    def run(self):
        graph = self.network.road_graph()
        self.results = []  #one row for each day and method
        for size in self.SIZES:
            for day_number in range(self.DAYS_PER_SIZE):
                day = self.random_day(size, seed=size * 100 + day_number)
                for method in ["First-come", "Priority", "Exact"]:
                    if method == "Exact" and size > self.EXACT_UP_TO:
                        continue
                    planner = PrioritizationAndAllocation(self.places, day, self.fleet, dispatch_minute=10)
                    planner.build_travel_table(graph)
                    planner.build_queue(minute=10, first_come=(method == "First-come"))

                    start = perf_counter()
                    plan = planner.best_plan(explain=False) if method == "Exact" else planner.greedy_plan()
                    milliseconds = (perf_counter() - start) * 1000

                    waits = planner.waits(plan)
                    self.results.append({"size": size, "method": method,
                                         "critical": [waits[case["id"]] for case in day if case["severity"] == "critical"],
                                         "others": [waits[case["id"]] for case in day if case["severity"] != "critical"],
                                         "score": planner.plan_summary(plan)["total"], "ms": milliseconds,
                                         "nodes": planner.nodes_explored if method == "Exact" else 0})

    @staticmethod
    def average(values):
        return sum(values) / len(values) if values else 0

    def rows_for(self, size, method):
        return [row for row in self.results if row["size"] == size and row["method"] == method]

    def wait_rows(self):
        """who waits: first-come against priority."""
        wait_rows = []
        for size in self.SIZES:
            for method in ["First-come", "Priority"]:
                rows = self.rows_for(size, method)
                critical = [wait for row in rows for wait in row["critical"]]
                others = [wait for row in rows for wait in row["others"]]
                on_time = sum(1 for wait in critical if wait <= PrioritizationAndAllocation.TARGET_CRITICAL_MINUTES)
                wait_rows.append([size, method, f"{self.average(critical):.1f}", f"{100 * on_time / len(critical):.0f}%",
                                  f"{self.average(others):.1f}", max(others)])
        return wait_rows

    def speed_rows(self):
        """how good and how fast: greedy against exact."""
        speed_rows = []
        for size in self.SIZES:
            if size > self.EXACT_UP_TO:
                continue
            greedy_rows, exact_rows = self.rows_for(size, "Priority"), self.rows_for(size, "Exact")
            greedy_score = self.average([row["score"] for row in greedy_rows])
            exact_score = self.average([row["score"] for row in exact_rows])
            speed_rows.append([size, f"{greedy_score:.0f}", f"{exact_score:.0f}",
                               f"{100 * (greedy_score - exact_score) / exact_score:.1f}%",
                               f"{self.average([row['ms'] for row in greedy_rows]):.2f}",
                               f"{self.average([row['ms'] for row in exact_rows]):,.1f}",
                               f"{max(row['ms'] for row in exact_rows):,.1f}",
                               f"{self.average([row['nodes'] for row in exact_rows]):,.0f}"])
        return speed_rows
