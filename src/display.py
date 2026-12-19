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
        minutes from each unit (columns) to each incident (rows); "-" means it can't get there
        '''
        headers = ["ID", "Site", "Need",
                   *(f"{unit}\n{kind}\n{self.name(start)}" for unit, (kind, start) in fleet.items())]
        rows = []
        for case in incidents:
            minutes = [travel[unit][case["id"]] for unit in fleet]
            rows.append([case["id"], self.name(case["site"]), case["need"] or "-",
                         *("-" if m is None else m for m in minutes)])
        self.table(headers, rows, borders)

    def queue(self, order, borders=False):
        '''
        incidents in the order they will be served; "-" means the report didn't say
        '''
        rows = []
        for rank, (case, level, note) in enumerate(order, start=1):
            rows.append([rank, case["id"], self.name(case["site"]), case["need"] or "-",
                         case["arrival"], case["severity"] or "-", level, note or "-"])
        self.table(["Rank", "ID", "Site", "Need", "Minute", "Reported", "Priority", "Note"], rows, borders)

    def compare_plans(self, greedy, best, borders=False):
        '''
        the greedy and exact plans side by side, one row per job, with greedy's reason
        '''
        def sent(row):
            return "-" if row["unit"] is None else f"{row['unit']} at minute {row['arrives']}"

        rows = []
        for greedy_row, best_row in zip(greedy, best):
            case = greedy_row["case"]
            changed = "" if greedy_row["unit"] == best_row["unit"] else " *"
            rows.append([case["id"], self.name(case["site"]), greedy_row["level"],
                         sent(greedy_row), sent(best_row) + changed, greedy_row["reason"]])
        self.table(["Incident", "Site", "Priority", "Greedy sends", "Exact sends", "Why (greedy)"],
                   rows, borders)

    def summaries(self, named_summaries, borders=False):
        '''
        one row per plan: total weighted wait, critical incidents on time, longest wait
        '''
        rows = []
        for name, summary in named_summaries.items():
            rows.append([name, summary["total"], summary["critical on time"],
                         summary["longest wait"], summary["not served"]])
        self.table(["Plan", "Weighted wait", "Critical on time", "Longest wait", "Not served"],
                   rows, borders)

    def exact_reasons(self, greedy, best, borders=False):
        '''
        why the exact plan sends a different unit from greedy, one row per change
        '''
        rows = []
        for greedy_row, best_row in zip(greedy, best):
            if greedy_row["unit"] != best_row["unit"]:
                case = best_row["case"]
                rows.append([case["id"], self.name(case["site"]), best_row["unit"], best_row["reason"]])
        self.table(["Incident", "Site", "Exact sends", "Why (exact)"], rows, borders)

    def unit_timeline(self, plan, borders=False):
        '''
        each unit's jobs in order: when it sets off, arrives, and when and where it is free again
        '''
        rows = []
        for unit_id in sorted({row["unit"] for row in plan if row["unit"]}):
            for row in plan:
                if row["unit"] == unit_id:
                    case = row["case"]
                    rows.append([unit_id, case["id"], self.name(case["site"]), row["leaves"],
                                 row["arrives"], f"{row['free_at']} at {self.name(row['free_where'])}"])
        self.table(["Unit", "Incident", "Site", "Sets off", "Arrives", "Free again"], rows, borders)
