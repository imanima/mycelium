"""One look for every chart in the notebooks, matching the three architecture diagrams.

Colors have jobs, and keep them everywhere:
  KIND        the three kinds of context-layer company (validated colorblind-safe, fixed order)
  WITHOUT     gray: a run without context
  WITH        blue: a run with context
  OK, BLOCKED status only, always next to a word, never alone
"""
import matplotlib as mpl
import matplotlib.font_manager
import matplotlib.pyplot as plt

INK, MUTED, GRID, SURFACE = "#111827", "#6B7280", "#E5E7EB", "#FFFFFF"
BLUE, AMBER, PURPLE, GREEN = "#4453B5", "#C77700", "#9A3F8C", "#2F7D4F"
SERIES = [BLUE, AMBER, PURPLE, GREEN]          # categorical order, never cycled
WITHOUT, WITH = "#9CA3AF", BLUE
OK, BLOCKED = "#2F7D4F", "#B3261E"
KIND = {"data catalog": BLUE, "knowledge graph": AMBER, "agent context": PURPLE}


def _fonts():
    installed = {f.name for f in mpl.font_manager.fontManager.ttflist}
    return [f for f in ["Inter", "Helvetica Neue", "Helvetica", "Arial"] if f in installed] + ["sans-serif"]


def apply():
    """Call once at the top of a notebook."""
    mpl.rcParams.update({
        "figure.dpi": 110, "savefig.dpi": 160, "figure.facecolor": SURFACE, "axes.facecolor": SURFACE,
        "font.family": _fonts(), "font.size": 11,
        "text.color": INK, "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED,
        "axes.edgecolor": GRID, "axes.linewidth": 1, "axes.grid": False, "grid.color": GRID, "grid.linewidth": 1,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.titlesize": 14, "axes.titleweight": "bold", "axes.titlelocation": "left", "axes.titlepad": 26,
        "legend.frameon": False, "lines.linewidth": 2, "lines.solid_capstyle": "round",
    })


def headline(ax, title, subtitle=""):
    """A title that states the finding, and a gray line that says what is plotted."""
    ax.set_title(title)
    if subtitle:
        ax.text(0, 1.02, subtitle, transform=ax.transAxes, color=MUTED, fontsize=10.5, va="bottom")


def bar_labels(ax, bars, fmt="{:g}", pad=0.02):
    """Value at the tip of each horizontal bar, in the text color."""
    span = ax.get_xlim()[1] - ax.get_xlim()[0]
    for b in bars:
        w = b.get_width()
        ax.text(b.get_x() + w + span * pad, b.get_y() + b.get_height() / 2, fmt.format(w),
                va="center", color=INK, fontsize=10)


def kind_legend(ax, kinds, **kw):
    handles = [mpl.patches.Patch(color=KIND[k], label=k) for k in kinds]
    ax.legend(handles=handles, ncol=len(handles), loc="upper left", bbox_to_anchor=(0, -0.04), **kw)


def show():
    plt.tight_layout()
    plt.show()
