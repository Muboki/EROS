from io import BytesIO

import matplotlib.pyplot as plt
from IPython.display import Image, display
from matplotlib.ticker import FuncFormatter


class ExperimentCharts:
    """the two charts for the 2.7 experiment: who waits, and how long planning takes."""

    #colours: priority (blue), first-come (orange) and exact (aqua) keep the same colour in both charts.
    COLOURS = {"Priority": "#257de0", "First-come": "#f47230", "Exact": "#00b894"}
    INK, MUTED, GRID = "#191919", "#666666", "#e5e5e5"

    def __init__(self, experiment):
        self.experiment = experiment

    def tidy(self, ax, title, ylabel):
        ax.set_title(title, color=self.INK, loc="left", weight="bold")
        ax.set_xlabel("Incidents in the day", color=self.MUTED)
        ax.set_ylabel(ylabel, color=self.MUTED)
        ax.set_xticks(self.experiment.SIZES)
        ax.grid(axis="y", color=self.GRID)
        ax.set_axisbelow(True)
        ax.tick_params(colors=self.MUTED)
        for side in ["top", "right"]:
            ax.spines[side].set_visible(False)

    def end_label(self, ax, xs, ys, text):
        ax.annotate(text, (xs[-1], ys[-1]), xytext=(8, 0), textcoords="offset points", va="center", color=self.INK)

    @staticmethod
    def show_figure(fig):
        buffer = BytesIO()
        fig.savefig(buffer, format="png", dpi=125, bbox_inches="tight")
        plt.close(fig)
        display(Image(data=buffer.getvalue(), format="png"))

    def waits_chart(self):
        """chart 1: average wait for critical and lower-priority incidents, by rule."""
        experiment = self.experiment
        SIZES = experiment.SIZES
        fig, axes = plt.subplots(1, 2, figsize=(11, 4), sharey=True, facecolor="white")
        for ax, group, title in [(axes[0], "critical", "Critical incidents"), (axes[1], "others", "Lower-priority incidents")]:
            for method in ["First-come", "Priority"]:
                ys = [experiment.average([wait for row in experiment.rows_for(size, method) for wait in row[group]]) for size in SIZES]
                ax.plot(SIZES, ys, color=self.COLOURS[method], lw=2, marker="o", ms=6)
                self.end_label(ax, SIZES, ys, method)
            self.tidy(ax, title, "Average wait (minutes)")
            ax.set_xlim(SIZES[0] - 1, SIZES[-1] + 6)
        axes[0].set_ylim(0, max(axes[0].get_ylim()[1], axes[1].get_ylim()[1]))
        self.show_figure(fig)

    def planning_time_chart(self):
        """chart 2: time to make one plan, greedy against exact (log scale)."""
        experiment = self.experiment
        SIZES = experiment.SIZES
        fig, ax = plt.subplots(figsize=(7, 4), facecolor="white")
        for method, label in [("Priority", "Greedy"), ("Exact", "Exact")]:
            sizes = [size for size in SIZES if experiment.rows_for(size, method)]
            ys = [experiment.average([row["ms"] for row in experiment.rows_for(size, method)]) for size in sizes]
            ax.plot(sizes, ys, color=self.COLOURS[method], lw=2, marker="o", ms=6)
            self.end_label(ax, sizes, ys, label)
        ax.set_yscale("log")
        ax.yaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value:g}"))
        self.tidy(ax, "Time to plan one day", "Milliseconds (log scale)")
        ax.set_xlim(SIZES[0] - 1, SIZES[-1] + 4)
        self.show_figure(fig)
