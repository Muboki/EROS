from io import BytesIO
from statistics import median

import matplotlib.pyplot as plt
from IPython.display import Image, display


class DeliveryFigures:
    """Draws the van travel time and route calculation graphs."""

    def __init__(self, planner, depot, shelters):
        self.planner = planner
        self.network = planner.network
        self.depot = depot
        self.shelters = shelters

    def delivery_figures(self, samples):
        graph = self.network.road_graph()
        groups = [self.shelters, (*self.shelters, "O", "G"), (*self.shelters, "O", "G", "L", "A")]
        minutes = {False: [], True: []}
        for stops in groups:
            costs = self.planner.delivery_times(graph, self.depot, stops)
            for exact in minutes:
                route, duration, blocked = self.planner.delivery_plan(costs, self.depot, stops, exact)
                assert not blocked and route[0] == route[-1] == self.depot
                minutes[exact].append(duration)
            assert minutes[True][-1] <= minutes[False][-1]

        fig, (left, right) = plt.subplots(1, 2, figsize=(11, 4.8), layout="constrained")
        for ax in (left, right):
            ax.set_axisbelow(True)
            ax.grid(axis="y", color="#dedede", linewidth=0.7)
            ax.spines[["top", "right"]].set_visible(False)

        # Driving time and computer time have different units and need separate axes.
        for exact, offset, label, color in [(False, -0.19, "Nearest neighbour", "#255877"),
                                             (True, 0.19, "Exact", "#bb522b")]:
            bars = left.bar([i + offset for i in range(3)], minutes[exact], width=0.36,
                            label=label, color=color)
            left.bar_label(bars, padding=3)
        left.set_xticks(range(3), [str(len(group)) for group in groups])
        left.set(xlabel="Delivery stops", ylabel="Round trip (minutes)", ylim=(0, max(minutes[False])*1.4))
        left.set_title("Van travel time", loc="left", fontweight="bold")
        left.legend(frameon=False, loc="upper left")

        for count, marker, color in [(1, "o", "#255877"), (2, "s", "#bb522b"),
                                     (4, "^", "#167361"), (8, "D", "#754597")]:
            values = [median(methods[count]) for methods in samples.values()]
            right.plot(range(len(samples)), values, marker=marker, color=color,
                       label="Sequential" if count == 1 else f"{count} threads")
        right.set_xticks(range(len(samples)), [str(n) for n in samples])
        right.set(xlabel="Requests per batch", ylabel="Median batch time (ms)")
        right.set_ylim(0, right.get_ylim()[1] * 1.38)
        right.set_title("Route calculation", loc="left", fontweight="bold")
        right.legend(frameon=False, loc="upper left", ncol=2, fontsize=9)
        output = BytesIO()
        fig.savefig(output, format="png", dpi=140)
        plt.close(fig)
        display(Image(data=output.getvalue(), format="png"))
