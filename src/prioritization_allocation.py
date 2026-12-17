class PrioritizationAndAllocation:
    """
    The incidents and units for one dispatch round.

    I is the number of incidents and U the number of units. The class keeps one
    copy of each, so its memory grows in step with I + U: O(I + U).
    """

    SEVERITY_WEIGHT = {"critical": 3, "serious": 2, "moderate": 1}
    SERVES = {"ambulance": "medical", "rescue team": "rescue", "supply van": "supplies"}

    def __init__(self, places, incidents, fleet, dispatch_minute):
        self.places = places
        self.incidents = list(incidents)
        self.fleet = dict(fleet)
        self.dispatch_minute = dispatch_minute
        self.hospitals = [node for node, place in places.items() if place[1] == "hospital"]
        self._validate()

    # Checks each incident once and each unit once, so time is O(I + U).
    def _validate(self):
        for case in self.incidents:
            # Missing fields are allowed, incorrect or wrong ones are not.
            if case["site"] is not None and case["site"] not in self.places:
                raise ValueError(f"{case['id']}: unknown site {case['site']}")
            if case["severity"] is not None and case["severity"] not in self.SEVERITY_WEIGHT:
                raise ValueError(f"{case['id']}: unknown severity {case['severity']}")
            if case["need"] is not None and case["need"] not in self.SERVES.values():
                raise ValueError(f"{case['id']}: unknown need {case['need']}")
            if not 0 <= case["arrival"] <= self.dispatch_minute:
                raise ValueError(f"{case['id']}: arrives after the dispatch minute")
        for unit, (kind, start) in self.fleet.items():
            if kind not in self.SERVES or start not in self.places:
                raise ValueError(f"{unit}: unknown type or location")
