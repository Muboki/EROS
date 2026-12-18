class Display:
    ''' 
    Class to display data on the UI
    '''
    def __init__(self, places):
        self.places = places

    def name(self, node):
        return self.places[node][0] if node else "-"

    def table(self, headers, rows, borders=False):  # O(rows × columns)
        rows = [[str(value) for value in row] for row in rows]
        widths = [max(len(text) for text in column) for column in zip(headers, *rows)]

        def line(row):
            cells = [text.ljust(width) for text, width in zip(row, widths)]
            return "| " + " | ".join(cells) + " |" if borders else "  ".join(cells)

        rule = "+" + "+".join("-" * (width + 2) for width in widths) + "+"
        if borders:
            print(rule)
        print(line(headers))
        if borders:
            print(rule)
        for row in rows:
            print(line(row))
        if borders:
            print(rule)

    def incidents(self, incidents, borders=False):
        '''
        marks a field the report left out 
        '''
        self.table(["ID", "Site", "Severity", "Need", "Minute", "Units"],
                   [[case["id"], self.name(case["site"]), case["severity"] or "-",
                     case["need"] or "-", case["arrival"], case["units_needed"]]
                    for case in incidents], borders)

    def fleet(self, fleet, borders=False):
        self.table(["Unit", "Type", "Location"],
                   [[unit, kind, self.name(start)] for unit, (kind, start) in fleet.items()],
                   borders)

    def travel_table(self, travel, borders=False):
        ''' 
        minutes from each unit to each incident; "-" means it can't get there
        '''
        incident_ids = list(next(iter(travel.values())))
        self.table(["Unit", *incident_ids],
                   [[unit, *("-" if minutes is None else minutes for minutes in row.values())]
                    for unit, row in travel.items()], borders)
