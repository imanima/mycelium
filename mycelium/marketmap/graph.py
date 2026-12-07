"""The first view of the graph: what the mapped companies have in common, from checked facts only.

Left: the companies we have profiled. Right: every company or tool that two or more of them name as a
partner or an integration. A line is one checked fact. No model is involved in drawing this.
"""
from __future__ import annotations

import pathlib

OUT = pathlib.Path(__file__).resolve().parents[2] / "docs" / "shared-links.png"
INK, MUTED, GRID = "#111827", "#6B7280", "#E5E7EB"
KIND = {"Partner": "#C77700", "Integration": "#4453B5"}
DIRECT = "#9A3F8C"


def shared_links(con) -> dict:
    """Named links from valid facts: {"companies": [...], "shared": {name: [(company, kind)]}, "direct": [(a, b)]}."""
    companies = [r["name"] for r in con.execute("SELECT name FROM companies ORDER BY name")]
    rows = con.execute("""SELECT DISTINCT company, class, name FROM observations
                          WHERE status IN ('valid', 'approved') AND class IN ('Partner', 'Integration')""").fetchall()
    by_name, label = {}, {}
    for r in rows:
        key = r["name"].strip().lower()
        label.setdefault(key, r["name"].strip())
        by_name.setdefault(key, set()).add((r["company"], r["class"]))
    mapped = {c.lower(): c for c in companies}
    direct = sorted((c, mapped[k]) for k, links in by_name.items() if k in mapped for c, _ in links)
    shared = {label[k]: sorted(v) for k, v in by_name.items() if k not in mapped and len({c for c, _ in v}) >= 2}
    return {"companies": companies, "shared": shared, "direct": direct, "named": len(by_name)}


def draw(con, out: pathlib.Path = OUT) -> dict:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    from matplotlib.patches import FancyArrowPatch

    g = shared_links(con)
    right = sorted(g["shared"], key=lambda n: (-len({c for c, _ in g["shared"][n]}), n))
    spread = lambda items: {name: 1 - (i + 0.5) / len(items) for i, name in enumerate(items)}
    y_left, y_right = spread(g["companies"]), spread(right)

    fig, ax = plt.subplots(figsize=(9, 6.4), dpi=160)
    for name in right:
        for company, kind in g["shared"][name]:
            both = sum(1 for c, _ in g["shared"][name] if c == company) > 1   # partner and integration: draw side by side
            shift = (0.006 if kind == "Partner" else -0.006) if both else 0
            ax.plot([0.26, 0.74], [y_left[company] + shift, y_right[name] + shift], color=KIND[kind], lw=1.6, alpha=0.75, solid_capstyle="round")
    for a, b in g["direct"]:
        ax.add_patch(FancyArrowPatch((0.268, y_left[a] + 0.02), (0.268, y_left[b] - 0.02), connectionstyle="arc3,rad=0.45",
                                     arrowstyle="-|>", mutation_scale=11, color=DIRECT, lw=1.6))
    for name, y in y_left.items():
        ax.plot(0.26, y, "o", ms=11, color=INK, mec="white", mew=2, zorder=3)
        ax.text(0.235, y, name, ha="right", va="center", fontsize=12, fontweight="bold", color=INK)
    for name, y in y_right.items():
        n = len({c for c, _ in g["shared"][name]})
        ax.plot(0.74, y, "o", ms=8, color=MUTED, mec="white", mew=2, zorder=3)
        ax.text(0.765, y, name, ha="left", va="center", fontsize=11, color=INK)
        ax.text(1.06, y, f"{n} of {len(g['companies'])}", ha="right", va="center", fontsize=10, color=MUTED)
    ax.text(0.26, 1.03, "Profiled companies", ha="right", fontsize=10, color=MUTED)
    ax.text(0.74, 1.03, "Named by two or more of them", ha="left", fontsize=10, color=MUTED)
    ax.legend(handles=[Line2D([], [], color=KIND["Partner"], lw=2, label="names it as a partner"),
                       Line2D([], [], color=KIND["Integration"], lw=2, label="integrates with it"),
                       Line2D([], [], color=DIRECT, lw=2, label="one profiled company integrates with another")],
              loc="upper center", bbox_to_anchor=(0.5, 0.0), ncol=3, frameon=False, fontsize=9.5, labelcolor=INK)
    ax.set_xlim(0, 1.07), ax.set_ylim(-0.02, 1.08), ax.axis("off")
    fig.savefig(out, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return g
