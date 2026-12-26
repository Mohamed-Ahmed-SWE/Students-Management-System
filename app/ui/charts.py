"""The charts. Each function draws one chart on the figure that it is given."""
import textwrap

import customtkinter as ctk
from matplotlib import rcParams
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from app.graduation import SPRING, SUMMER
from app.ui import theme

rcParams["font.family"] = ["Segoe UI", "DejaVu Sans"] if theme.FAMILY else ["DejaVu Sans"]


class ChartView(ctk.CTkFrame):
    """A place for one chart. Call show() again after the data or the mode changes."""

    def __init__(self, parent, height=240):
        super().__init__(parent, fg_color="transparent")
        self.pack_propagate(False)
        self.configure(height=height)
        scale = ctk.ScalingTracker.get_window_scaling(self)
        self.figure = Figure(dpi=96 * scale, layout="constrained")
        self.canvas = FigureCanvasTkAgg(self.figure, self)
        self.canvas.get_tk_widget().configure(highlightthickness=0, bd=0)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)

    def show(self, draw, *data):
        self.figure.clear()
        self.figure.set_facecolor(theme.pick(theme.CARD))
        self.canvas.get_tk_widget().configure(bg=theme.pick(theme.CARD))
        draw(self.figure, *data)
        self.canvas.draw_idle()


def plain_axes(figure):
    axes = figure.add_subplot()
    axes.set_facecolor(theme.pick(theme.CARD))
    for side in axes.spines.values():
        side.set_visible(False)
    axes.tick_params(length=0, colors=theme.pick(theme.MUTED), labelsize=9)
    return axes


def shorten(text, length):
    return text if len(text) <= length else text[:length - 1].rstrip() + "…"


def program_colour(position):
    return theme.pick(theme.SERIES[min(position, len(theme.SERIES) - 1)])


def draw_programs(figure, programs):
    """A ring with the share of each program, and the names with their numbers under it."""
    axes = plain_axes(figure)
    totals = [sum(pair) for pair in programs.values()]
    colours = [program_colour(position) for position in range(len(totals))]
    axes.pie(totals, colors=colours, startangle=90, counterclock=False, radius=1.15,
             wedgeprops={"width": 0.36, "edgecolor": theme.pick(theme.CARD), "linewidth": 2})
    axes.text(0, 0.06, sum(totals), ha="center", va="center", fontsize=24, fontweight="bold",
              color=theme.pick(theme.TEXT))
    axes.text(0, -0.24, "students", ha="center", va="center", fontsize=10, color=theme.pick(theme.MUTED))
    everyone = sum(totals)
    names = [f"{name}   {total} ({total / everyone:.0%})" for name, total in zip(programs, totals)]
    figure.legend(axes.patches, names, loc="outside lower center", frameon=False, fontsize=10,
                  labelcolor=theme.pick(theme.TEXT), handlelength=0.9, handleheight=0.9, labelspacing=0.6)


def draw_terms(figure, programs):
    """For each program, how many graduate in spring and in summer."""
    axes = plain_axes(figure)
    names = [textwrap.fill(name, 24) for name in programs]
    spring = [pair[0] for pair in programs.values()]
    summer = [pair[1] for pair in programs.values()]
    edge = {"height": 0.5, "edgecolor": theme.pick(theme.CARD), "linewidth": 2}
    axes.barh(names, spring, color=theme.pick(theme.SPRING), label=SPRING, **edge)
    axes.barh(names, summer, left=spring, color=theme.pick(theme.SUMMER), label=SUMMER, **edge)
    for row, (first, second) in enumerate(zip(spring, summer)):
        axes.text(first + second + 1.5, row, f"{first} + {second}", va="center", fontsize=9,
                  color=theme.pick(theme.TEXT))
    axes.set_xlim(0, max(map(sum, programs.values())) * 1.18)
    axes.set_xticks([])
    axes.invert_yaxis()
    figure.legend(loc="outside upper left", ncols=2, frameon=False, fontsize=9, handlelength=0.9, handleheight=0.9,
                  labelcolor=theme.pick(theme.TEXT))


def draw_columns(figure, values, top=None):
    """One column for each name, with its number on it."""
    axes = plain_axes(figure)
    names = list(values)
    axes.bar(names, values.values(), color=theme.pick(theme.ACCENT), width=min(0.6, 0.12 * len(names)))
    highest = top or max(values.values(), default=0) or 1
    axes.set_ylim(0, highest * 1.12)
    axes.set_yticks([])
    axes.axhline(0, color=theme.pick(theme.BORDER), linewidth=1)
    for position, value in enumerate(values.values()):
        axes.text(position, value + highest * 0.02, value, ha="center", va="bottom", fontsize=9,
                  color=theme.pick(theme.TEXT))
    if len(names) > 8:
        axes.tick_params(axis="x", rotation=40)


def draw_rows(figure, values):
    """One bar for each name, the longest first."""
    axes = plain_axes(figure)
    ordered = sorted(values.items(), key=lambda item: (-item[1], item[0]))
    names = [shorten(name, 44) for name, value in ordered]
    axes.barh(names, [value for name, value in ordered], color=theme.pick(theme.ACCENT), height=0.55)
    axes.set_xlim(0, ordered[0][1] * 1.08)
    axes.set_xticks([])
    axes.invert_yaxis()
    for row, (name, value) in enumerate(ordered):
        axes.text(value + ordered[0][1] * 0.01, row, value, va="center", fontsize=9, color=theme.pick(theme.TEXT))
