class Dataset:
    """The shared synthetic road network, incident reports, vehicles and shelters."""

    def __init__(self):
        # Location ID: (name, role, diagram x, diagram y)
        self.places = {
            "M": ("Mulago", "hospital", 0, 2),
            "W": ("Wandegeya", "junction", 2, 3),
            "K": ("Kalerwe", "junction", 2, 1),
            "B": ("Bwaise", "incident", 4, 3),
            "A": ("Kawempe", "incident", 4, 1),
            "D": ("Ntinda", "depot", 6, 2),
            "Y": ("Kyambogo", "shelter", 8, 3),
            "N": ("Nakawa", "shelter", 10, 2),
            "U": ("Bukoto", "shelter", 8, 1),
            "E": ("Nakasero", "hospital", 2, -0.5),
            "S": ("Nsambya", "hospital", 4, -2),
            "R": ("Rubaga", "hospital", -2, -0.5),
            "O": ("Kololo", "shelter", 6, -0.5),
            "G": ("Mengo", "shelter", 0, -2),
            "L": ("Kibuli", "shelter", 8, -2),
            "I": ("Industrial Area", "depot", 10, -0.5),
            "T": ("Nateete", "depot", -4, -0.5),
        }
        self.roads = {"R1": "Upper link", "R2": "Lower link", "R3": "Depot link", "R4": "Shelter loop",
                      "R5": "Central link", "R6": "Southern link", "R7": "Western link", "R8": "Eastern link"}
        # Segment ID: (road ID, first location, second location, minutes)
        self.segments = {
            "S01": ("R1", "M", "W", 3), "S02": ("R1", "W", "B", 5),
            "S03": ("R2", "M", "K", 5), "S04": ("R2", "K", "B", 6),
            "S05": ("R2", "K", "A", 4), "S06": ("R3", "A", "D", 7),
            "S07": ("R4", "D", "Y", 4), "S08": ("R4", "Y", "N", 3),
            "S09": ("R4", "N", "U", 5), "S10": ("R4", "U", "D", 6),
            "S11": ("R5", "M", "E", 6), "S12": ("R5", "E", "S", 7),
            "S13": ("R6", "S", "L", 4), "S14": ("R6", "L", "I", 6),
            "S15": ("R6", "I", "N", 4), "S16": ("R7", "M", "R", 9),
            "S17": ("R7", "R", "G", 3), "S18": ("R7", "G", "S", 4),
            "S19": ("R7", "R", "T", 5), "S20": ("R8", "E", "O", 4),
            "S21": ("R8", "O", "U", 5),
        }
        self.scenarios = {"Open": frozenset(), "Detour": frozenset({"S02"}),
                          "Cut off": frozenset({"S02", "S04"}),
                          "Southern flood": frozenset({"S12", "S18"})}

        self.reports = (
            {"id": "I01", "site": "A", "severity": "moderate", "arrival": 0},
            {"id": "I02", "site": "B", "severity": "critical", "arrival": 3},
        )
        self.units = {"A01": ("ambulance", "M"), "V01": ("supply van", "D")}
        self.shelters = ("Y", "N", "U")
        self.decision_minute = 3

    def check(self):
        for road, a, b, minutes in self.segments.values():
            assert road in self.roads and a in self.places and b in self.places and minutes >= 0
        for closed in self.scenarios.values():
            assert closed <= self.segments.keys()
        assert all(case["site"] in self.places for case in self.reports)
        assert all(start in self.places for kind, start in self.units.values())
        assert all(self.places[stop][1] == "shelter" for stop in self.shelters)
        print(f"{len(self.places)} locations, {len(self.roads)} roads, {len(self.segments)} segments, {len(self.reports)} incidents")
