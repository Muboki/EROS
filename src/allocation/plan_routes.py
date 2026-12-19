class PlanRoutes:
    """the roads each unit drives in a plan, found with emma's road network."""

    def __init__(self, network):
        self.network = network

    def routes(self, plan, units):
        """the roads each unit takes to its incident, using Emma's find_route."""
        result = []
        for row in plan:
            #each ambulance only does one job here, so it starts from its base.
            path, minutes = self.network.find_route(units[row["unit"]][1], row["case"]["site"], frozenset())
            result.append((row["unit"], path, row["case"]["id"], row["arrives"]))
        return result
