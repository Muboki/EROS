from heapq import heappop, heappush


class PrioritizationAndAllocation:
    """
    Holds the incidents and units for one dispatch round.

    I = number of incidents, U = number of units.
    The class keeps one copy of each, so memory is O(I + U).
    """

    #how urgent each severity is. A bigger number is more urgent.
    SEVERITY_WEIGHT = {"critical": 3, "serious": 2, "moderate": 1}

    #the kind of call each type of unit can answer.
    SERVES = {"ambulance": "medical", "rescue team": "rescue", "supply van": "supplies"}

    def __init__(self, places, incidents, fleet, dispatch_minute):
        self.places = places
        self.incidents = list(incidents)
        self.fleet = dict(fleet)
        self.dispatch_minute = dispatch_minute

        # Pick out the hospitals from the list of places.
        self.hospitals = []
        for place_id, place in places.items():
            role = place[1]
            if role == "hospital":
                self.hospitals.append(place_id)

        self._validate()

    def _validate(self):
        """
        Stop with an error if a record is wrong
        """
        # A missing field (None) is allowed. A wrong value is not.
        for case in self.incidents:
            case_id = case["id"]
            site = case["site"]
            severity = case["severity"]
            need = case["need"]

            if site is not None and site not in self.places:
                raise ValueError(f"{case_id}: unknown site {site}")
            if severity is not None and severity not in self.SEVERITY_WEIGHT:
                raise ValueError(f"{case_id}: unknown severity {severity}")
            if need is not None and need not in self.SERVES.values():
                raise ValueError(f"{case_id}: unknown need {need}")
            if case["arrival"] < 0 or case["arrival"] > self.dispatch_minute:
                raise ValueError(f"{case_id}: arrival must be between minute 0 "
                                 f"and the dispatch minute")

        for unit_id, (unit_type, location) in self.fleet.items():
            if unit_type not in self.SERVES:
                raise ValueError(f"{unit_id}: unknown unit type {unit_type}")
            if location not in self.places:
                raise ValueError(f"{unit_id}: unknown location {location}")

    def travel_times_from(self, graph, start):
        """
        From Dijkstra's, the quickest time from start to every place it can reach.
        NB: places that can't be reached are left out.
        """
        quickest = {start: 0}    #best time found so far for each place
        to_visit = [(0, start)]  #heap of minutes and place, the smallest comes out first

        while to_visit:
            minutes_here, place = heappop(to_visit)

            #this means a quicker way to this place was already found.
            if minutes_here > quickest[place]:
                continue

            for neighbour, road_minutes in graph[place]:
                new_time = minutes_here + road_minutes
                old_time = quickest.get(neighbour, float("inf"))
                if new_time < old_time:
                    quickest[neighbour] = new_time
                    heappush(to_visit, (new_time, neighbour))

        return quickest

    def build_travel_table(self, graph):
        """
        minutes from every unit to every incident.
        one search per start place, the unit bases and hospitals
        """
        #searching start where response units wait and at every hospital.
        start_places = set(self.hospitals)
        for unit_type, location in self.fleet.values():
            start_places.add(location)

        #one search from each start place.
        self.distances = {}
        for place in start_places:
            self.distances[place] = self.travel_times_from(graph, place)

        #look up each units time to each incident.
        #none means the incident has no site, or no open road reaches it.
        self.travel = {}
        for unit_id, (unit_type, location) in self.fleet.items():
            times_from_here = self.distances[location]
            self.travel[unit_id] = {}
            for case in self.incidents:
                self.travel[unit_id][case["id"]] = times_from_here.get(case["site"])

        return self.travel
