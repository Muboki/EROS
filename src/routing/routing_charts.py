from io import BytesIO

import matplotlib.pyplot as plt
from IPython.display import Image, display


class RoutingCharts:
    """Draws the route map and the routing time chart."""

    def __init__(self, network):
        self.network = network
        self.places = network.places
        self.segments = network.segments

    def draw_route(self, closed):
        path, minutes = self.network.find_route("M", "B", closed)
        # Treat M to K and K to M as the same road when highlighting the route.
        chosen = {frozenset(pair) for pair in zip(path, path[1:])}
        xs = [x for _, _, x, _ in self.places.values()]
        ys = [y for _, _, _, y in self.places.values()]
        size = (1.12 * (max(xs) - min(xs) + 1.6), 1.4 * (max(ys) - min(ys) + 1.2))
        fig, ax = plt.subplots(figsize=size, facecolor="white")
        for key, (_, a, b, cost) in self.segments.items():
            x, y = self.places[a][2:]
            u, v = self.places[b][2:]
            # Draw closed segments as dashed lines so the reason for the detour is visible.
            blocked = key in closed
            used = not blocked and frozenset((a, b)) in chosen
            colour = "#9c3425" if blocked else ("#007454" if used else "#617485")
            ax.plot([x, u], [y, v], "--" if blocked else "-", color=colour,
                    lw=4 if used else 1.7, zorder=1)
            label = f"{key} closed" if blocked else f"{key} · {cost} min"
            ax.text((x+u)/2, (y+v)/2, label, ha="center", va="center", color=colour,
                    bbox=dict(facecolor="white", edgecolor="none", pad=2))
        markers = {"hospital": "P", "junction": "o", "incident": "X", "depot": "s", "shelter": "^"}
        for node, (name, role, x, y) in self.places.items():
            colour = "#007454" if node in path else "#172e45"
            ax.scatter(x, y, marker=markers[role], s=160, color=colour, zorder=3)
            ax.annotate(name, (x, y), xytext=(0, 13 if y >= 2 else -22), color="#172e45",
                        textcoords="offset points", ha="center", weight="bold")
        duration = "unreachable" if minutes is None else f"{minutes} minutes"
        ax.set_title(f"Mulago to Bwaise  /  {duration}", color="#172e45", loc="left", weight="bold")
        ax.set(xlim=(min(xs) - 0.8, max(xs) + 0.8), ylim=(min(ys) - 0.55, max(ys) + 0.65))
        ax.axis("off")
        # Embed the map in the notebook so it can be viewed without a separate image file.
        buffer = BytesIO()
        fig.savefig(buffer, format="png", dpi=125, bbox_inches="tight")
        plt.close(fig)
        display(Image(data=buffer.getvalue(), format="png"))

    @staticmethod
    def plot_timings(summary):
        sizes, heap_times, scan_times = zip(*summary)
        fig, ax = plt.subplots(figsize=(8, 3.6), layout="constrained", facecolor="white")
        ax.set_facecolor("white")
        ax.plot(sizes, heap_times, "o-", color="#007454", label="Minimum heap")
        ax.plot(sizes, scan_times, "s--", color="#9c3425", label="Linear scan")
        # A logarithmic scale keeps the smaller heap times visible alongside the scan times.
        ax.set_yscale("log")
        ax.set_xticks(sizes)
        ax.set_xlabel("Locations")
        ax.set_ylabel("Milliseconds per request (log scale)")
        ax.set_title("Routing time on sparse synthetic networks", loc="left")
        ax.grid(axis="y", alpha=0.25)
        ax.legend()
        buffer = BytesIO()
        fig.savefig(buffer, format="png", dpi=120)
        plt.close(fig)
        display(Image(data=buffer.getvalue(), format="png"))
