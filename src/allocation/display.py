from io import BytesIO

import matplotlib.pyplot as plt
from IPython.display import Image, display
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

#colours for the maps and charts. severity uses the status colours, units the series colours.
INK, MUTED, ROAD = "#172e45", "#617485", "#c3ccd5"
SEVERITY_COLOURS = {"critical": "#dc3c3d", "serious": "#f18a59", "moderate": "#fbb315", None: "#9a9a9a"}
UNIT_COLOURS = ["#257de0", "#f47230"]
DRIVE, TO_HOSPITAL = "#257de0", "#84b9f3"
#same place markers as Emma's map, except plain places, so a cross always means an incident.
MARKERS = {"hospital": "P", "junction": "o", "incident": "o", "depot": "s", "shelter": "^"}


class Display:
    ''' 
    Class to display data on the UI
    '''
    def __init__(self, places):
        self.places = places

    def name(self, node):
        return self.places[node][0] if node else "-"

    @staticmethod
    def how_long(seconds):
        for name, size in [("years", 365 * 24 * 3600), ("days", 24 * 3600), ("hours", 3600), ("minutes", 60)]:
            if seconds >= size:
                return f"{seconds / size:,.1f} {name}"
        return f"{seconds:.3f} seconds"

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

    def _show(self, fig):
        # put the picture in the notebook, the same way Emma's map does
        buffer = BytesIO()
        fig.savefig(buffer, format="png", dpi=125, bbox_inches="tight")
        plt.close(fig)
        display(Image(data=buffer.getvalue(), format="png"))

    def _draw_roads(self, ax, segments, area=None):
        '''
        the road network in light grey with every place's name.
        area = (left, right, bottom, top) draws only that part of the map.
        '''
        if area is None:
            xs = [place[2] for place in self.places.values()]
            ys = [place[3] for place in self.places.values()]
            area = (min(xs) - 0.8, max(xs) + 0.8, min(ys) - 0.7, max(ys) + 0.7)
        left, right, bottom, top = area

        def inside(node):
            x, y = self.places[node][2:]
            return left <= x <= right and bottom <= y <= top

        for road, a, b, minutes in segments.values():
            if inside(a) or inside(b):
                (x1, y1), (x2, y2) = self.places[a][2:], self.places[b][2:]
                ax.plot([x1, x2], [y1, y2], color=ROAD, lw=1.7, zorder=1)
        for node, (name, role, x, y) in self.places.items():
            if inside(node):
                ax.scatter(x, y, marker=MARKERS[role], s=60, color=MUTED, zorder=2)
                ax.annotate(name, (x, y), xytext=(0, 12 if y >= 2 else -20), textcoords="offset points",
                            ha="center", color=INK, fontsize=9)
        ax.set_xlim(left, right)
        ax.set_ylim(bottom, top)
        ax.axis("off")

    def _draw_incidents(self, ax, incidents):
        # a cross for each incident, coloured by severity, with its ID beside it
        for case in incidents:
            if case["site"] is None:
                continue  #no location, so it can't go on the map
            x, y = self.places[case["site"]][2:]
            ax.scatter(x, y, marker="X", s=240, color=SEVERITY_COLOURS[case["severity"]],
                       edgecolor="white", linewidth=1.5, zorder=4)
            ax.annotate(case["id"], (x, y), xytext=(10, 3), textcoords="offset points",
                        color=INK, fontsize=9, weight="bold")

    def _unit_label(self, ax, place, text, edge=INK):
        # a white box with the unit IDs, on the opposite side to the place name
        x, y = self.places[place][2:]
        ax.annotate(text, (x, y), xytext=(0, -26 if y >= 2 else 16), textcoords="offset points",
                    ha="center", va="center", fontsize=9, color=INK, zorder=5,
                    bbox=dict(boxstyle="round,pad=0.3", facecolor="white", edgecolor=edge, linewidth=1.5))

    def _severity_legend(self, incidents):
        handles = []
        for severity in ["critical", "serious", "moderate", None]:
            if any(case["severity"] == severity and case["site"] for case in incidents):
                label = severity or "severity not given"
                handles.append(Line2D([], [], marker="X", linestyle="", markersize=11, markeredgecolor="white",
                                      markerfacecolor=SEVERITY_COLOURS[severity], label=label))
        return handles

    def incident_map(self, segments, incidents, fleet):
        '''
        a map of the incidents (crosses coloured by severity) and the units waiting at each place
        '''
        fig, ax = plt.subplots(figsize=(13, 6), facecolor="white")
        self._draw_roads(ax, segments)
        self._draw_incidents(ax, incidents)

        #units waiting at the same place share one box.
        waiting = {}
        for unit_id, (unit_type, base) in fleet.items():
            waiting.setdefault(base, []).append(unit_id)
        for place, unit_ids in waiting.items():
            self._unit_label(ax, place, ", ".join(sorted(unit_ids)))

        handles = self._severity_legend(incidents)
        handles.append(Patch(facecolor="white", edgecolor=INK, label="units waiting here"))
        ax.legend(handles=handles, loc="upper left", frameon=False, labelcolor=INK)
        ax.set_title("Incidents and units at the start of the busy flood day", color=INK, loc="left", weight="bold")
        self._show(fig)

    def route_maps(self, segments, incidents, titled_routes, area=None):
        '''
        one small map per plan, side by side. each unit's road to its incident is drawn in its own colour.
        titled_routes maps a title to a list of (unit, path, incident ID, minute it arrives).
        '''
        fig, axes = plt.subplots(1, len(titled_routes), figsize=(6.5 * len(titled_routes), 4.6), facecolor="white")
        unit_ids = sorted({route[0] for routes in titled_routes.values() for route in routes})
        colours = {unit_id: UNIT_COLOURS[number] for number, unit_id in enumerate(unit_ids)}
        #each route is drawn a little to the left of the way it is going (traffic keeps left in Uganda),
        #so two units on the same road don't hide each other.
        shift = {unit_id: 0.08 * (number + 1) for number, unit_id in enumerate(unit_ids)}

        for ax, (title, routes) in zip(axes, titled_routes.items()):
            self._draw_roads(ax, segments, area)
            for unit_id, path, case_id, arrives in routes:
                for a, b in zip(path, path[1:]):
                    (x1, y1), (x2, y2) = self.places[a][2:], self.places[b][2:]
                    length = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5
                    left_x, left_y = -(y2 - y1) / length * shift[unit_id], (x2 - x1) / length * shift[unit_id]
                    ax.plot([x1 + left_x, x2 + left_x], [y1 + left_y, y2 + left_y], color=colours[unit_id],
                            lw=3.5, zorder=3, solid_capstyle="round")
                #an arrow head on the last stretch, pointing at the incident.
                ax.annotate("", xy=(x2 + left_x, y2 + left_y), xytext=(x1 + left_x, y1 + left_y), zorder=3,
                            arrowprops=dict(arrowstyle="-|>", color=colours[unit_id], lw=0, mutation_scale=22))
                self._unit_label(ax, path[0], unit_id, edge=colours[unit_id])
            self._draw_incidents(ax, incidents)
            ax.set_title(title, color=INK, loc="left", weight="bold")

        handles = [Line2D([], [], color=colours[unit_id], lw=3.5, label=f"{unit_id}'s route") for unit_id in unit_ids]
        handles += self._severity_legend(incidents)
        fig.legend(handles=handles, loc="lower center", ncol=len(handles), frameon=False, labelcolor=INK)
        self._show(fig)

    def timeline_chart(self, plan, fleet, title):
        '''
        one row per unit and one bar per job: the drive to the incident, then for an ambulance the drive to hospital
        '''
        unit_ids = sorted(fleet)
        fig, ax = plt.subplots(figsize=(11, 0.45 * len(unit_ids) + 1.4), facecolor="white")
        for row_number, unit_id in enumerate(unit_ids):
            for row in plan:
                if row["unit"] != unit_id:
                    continue
                ax.barh(row_number, row["arrives"] - row["leaves"], left=row["leaves"], height=0.62,
                        color=DRIVE, edgecolor="white", linewidth=1.5)
                if row["free_at"] > row["arrives"]:
                    ax.barh(row_number, row["free_at"] - row["arrives"], left=row["arrives"], height=0.62,
                            color=TO_HOSPITAL, edgecolor="white", linewidth=1.5)
                ax.text((row["leaves"] + row["arrives"]) / 2, row_number, row["case"]["id"],
                        ha="center", va="center", color="white", fontsize=9, weight="bold")

        ax.set_yticks(range(len(unit_ids)), [f"{unit_id}  {fleet[unit_id][0]}" for unit_id in unit_ids])
        ax.invert_yaxis()
        ax.set_xlabel("Minute", color=MUTED)
        ax.tick_params(colors=MUTED)
        ax.grid(axis="x", color="#e5e5e5")
        ax.set_axisbelow(True)
        for side in ["top", "right", "left"]:
            ax.spines[side].set_visible(False)
        ax.legend(handles=[Patch(color=DRIVE, label="driving to the incident"),
                           Patch(color=TO_HOSPITAL, label="taking the patient to hospital")],
                  loc="lower right", frameon=False, labelcolor=INK)
        ax.set_title(title, color=INK, loc="left", weight="bold")
        self._show(fig)

