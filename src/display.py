class Display:
    ''' 
    Class to display data on the UI
    '''
    def __init__(self, places):
        self.places = places

    def name(self, node):
        return self.places[node][0] if node else "-"

    def table(self, headers, rows, borders=False):  # O(rows × columns)
        # a header can span several lines, separated by "\n"
        header_lines = [str(text).split("\n") for text in headers]
        depth = max(len(lines) for lines in header_lines)
        header_rows = [[lines[i] if i < len(lines) else "" for lines in header_lines]
                       for i in range(depth)]
        rows = [[str(value) for value in row] for row in rows]
        widths = [max(len(text) for text in column) for column in zip(*header_rows, *rows)]

        def line(row):
            cells = [text.ljust(width) for text, width in zip(row, widths)]
            return "| " + " | ".join(cells) + " |" if borders else "  ".join(cells)

        rule = "+" + "+".join("-" * (width + 2) for width in widths) + "+"
        if borders:
            print(rule)
        for row in header_rows:
            print(line(row))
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

    def travel_table(self, travel, incidents, fleet, borders=False):
        '''
        minutes from each unit (columns) to each call (rows); "-" means it can't get there
        '''
        headers = ["ID", "Site", "Need",
                   *(f"{unit}\n{kind}\n{self.name(start)}" for unit, (kind, start) in fleet.items())]
        rows = []
        for case in incidents:
            minutes = [travel[unit][case["id"]] for unit in fleet]
            rows.append([case["id"], self.name(case["site"]), case["need"] or "-",
                         *("-" if m is None else m for m in minutes)])
        self.table(headers, rows, borders)
