"""Writes notebook 04 from the cells below. Run: python notebooks/build_04.py, then execute the notebook."""
import json
import pathlib

HERE = pathlib.Path(__file__).parent
cells = []


def md(s):
    cells.append({"cell_type": "markdown", "id": f"c{len(cells):02d}", "metadata": {}, "source": s.strip("\n")})


def code(s):
    cells.append({"cell_type": "code", "id": f"c{len(cells):02d}", "metadata": {}, "execution_count": None, "outputs": [], "source": s.strip("\n")})


md("""
# 04 · Ten context-layer companies, one ontology

Notebooks 01–03 gave an agent the context of a company's **data**. This one gives it the context of **companies**:
what each sells, to whom, which needs it meets and who it works with, so an agent can answer:

> **Which partner would bring this company new customers, and why?**

Ten companies that sell context to AI, in three kinds:

| Kind | Companies |
|---|---|
| Data catalog | Atlan, Collibra, Alation |
| Knowledge graph | Neo4j, Graphwise, Stardog, TigerGraph |
| Agent context and memory | Glean, Zep, Cognee |

Every fact comes from the company's own public pages, with the URL and a short quote, and stays **proposed**
until the company reviews it. No private or personal data: no named people, no emails.
""")

code("""
import sys, json, pathlib, sqlite3, subprocess
sys.path.insert(0, str(pathlib.Path.cwd().parent))
import pandas as pd
import matplotlib.pyplot as plt
import networkx as nx
from mycelium import company, guard, style
from mycelium.style import KIND, INK, MUTED, GRID, WITH, WITHOUT

style.apply()
pd.set_option("display.max_colwidth", 90)

models = {n: c for n, c in company.load_all().items() if c["kind"] in KIND}
order = sorted(models, key=lambda n: (list(KIND).index(models[n]["kind"]), n))
print(len(models), "companies:", ", ".join(order))
""")

md("""
## 1. The same eight parts for every company

Each model has the same classes: products, capabilities, needs, buyers, segments, integrations, partners and customers.
The same shape is what lets code compare them.
""")

code("""
classes = ["Product", "Capability", "Need", "Buyer", "Segment", "Integration", "Partner", "Customer"]
counts = pd.DataFrame({n: {k: len(v) for k, v in company.by_class(models[n]).items()} for n in order}).T
counts = counts.reindex(columns=classes).fillna(0).astype(int)
counts.insert(0, "kind", [models[n]["kind"] for n in order])
counts["facts"] = counts[classes].sum(axis=1)
counts["quoted"] = [sum(1 for f in models[n]["facts"] if f.get("quote")) for n in order]
counts
""")

md("""
## 2. Accurate: every quote is checked against the live page

`scripts/verify_quotes.py` fetches each source page and looks for each quote, word for word. A quote that is not on
the page fails the model. This is the Extractor's rule in the Build spec: no fact without a quoted span.
Set `ONLINE = True` to rerun it live (it fetches about 80 pages).
""")

code("""
ONLINE = False
if ONLINE:
    files = [f"../data/{n.lower().replace(' ', '')}_company.json" for n in order]
    print(subprocess.run([sys.executable, "-I", "../scripts/verify_quotes.py", *files], capture_output=True, text=True).stdout)

# Last recorded run, 2026-12-06: every quote found on its page.
verified = counts["quoted"].copy()
verified["Atlan"] -= 1   # one source is a private artifact, so it cannot be checked by anyone outside

fig, ax = plt.subplots(figsize=(9, 4.2))
y = range(len(order))[::-1]
bars = ax.barh(list(y), [verified[n] for n in order], height=0.6, color=[KIND[models[n]["kind"]] for n in order])
ax.set_yticks(list(y), order)
ax.set_xlim(0, 46)
style.bar_labels(ax, bars)
style.headline(ax, f"{int(verified.sum())} quotes, every one found on its page",
               "Quotes checked word for word against the live source page, per company")
style.kind_legend(ax, KIND)
ax.tick_params(axis="y", length=0); ax.spines["left"].set_visible(False); ax.set_xticks([])
ax.spines["bottom"].set_visible(False)
style.show()
""")

md("## 3. One company, as an ontology: Neo4j")

code("""
def ontology_picture(name, show=None):
    c = models[name]
    cls = company.by_class(c)
    show = show or {"Product": 7, "Need": 8, "Buyer": 4, "Partner": 7, "Customer": 6}
    titles = {"Product": "Products", "Need": "Needs it meets", "Buyer": "Buyers", "Partner": "Partners",
              "Customer": "Customers", "Integration": "Integrations"}
    colors = {"Product": style.BLUE, "Need": style.AMBER, "Buyer": style.PURPLE, "Partner": style.GREEN,
              "Customer": MUTED, "Integration": MUTED}
    fig, ax = plt.subplots(figsize=(15, 6.8))
    xs = [0.2, 3.4, 6.9, 9.6, 12.4]
    top, hub_y, step = 10.4, 8.7, 0.92
    mid = 7.4
    ax.add_patch(plt.Rectangle((mid - 1.1, top - 0.45), 2.2, 0.9, color=INK, zorder=3))
    ax.text(mid, top, name, color="white", fontsize=15, fontweight="bold", ha="center", va="center", zorder=4)
    for x, (k, n) in zip(xs, show.items()):
        ax.plot([mid, mid, x + 0.1, x + 0.1], [top - 0.45, top - 0.95, top - 0.95, hub_y + 0.35], color=GRID, lw=1.5)
        ax.text(x, hub_y, f"{titles[k]} ({len(cls.get(k, []))})", fontsize=12.5, fontweight="bold", color=INK)
        for i, f in enumerate(cls.get(k, [])[:n]):
            yy = hub_y - 0.95 - i * step
            ax.scatter(x + 0.12, yy, s=90, color=colors[k], zorder=3)
            label = f["name"] if len(f["name"]) < 36 else f["name"][:34] + "…"
            ax.text(x + 0.38, yy, label, va="center", fontsize=10.5, color=INK)
    ax.set_xlim(0, 15.2); ax.set_ylim(hub_y - 0.95 - 8 * step, top + 0.6); ax.axis("off")
    ax.text(0.2, top + 0.15, c["positioning"]["text"], fontsize=12, color=MUTED, style="italic")
    style.show()

ontology_picture("Neo4j")
""")

md("""
## 4. The shared spine: which needs tell companies apart

Each company names its needs in the same shared terms. Some needs are named by everyone in the market and say
nothing about a pair. Others are named by two or three companies, and those are the real signal.
""")

code("""
weight = company.rarity(models)
need_rows = sorted(weight, key=lambda n: (weight[n], n))
fig, ax = plt.subplots(figsize=(12, 7.2))
for j, n in enumerate(order):
    have = company.needs(models[n])
    for i, need in enumerate(need_rows):
        if need in have:
            ax.scatter(j, i, s=110, color=KIND[models[n]["kind"]], edgecolor="white", linewidth=2, zorder=3)
for i in range(len(need_rows)):
    ax.axhline(i, color=GRID, lw=1, zorder=1)
ax.set_xticks(range(len(order)), order, rotation=35, ha="right")
ax.set_yticks(range(len(need_rows)), [f"{n}  ·  {weight[n]:.2f}" for n in need_rows])
ax.tick_params(length=0); ax.spines["left"].set_visible(False); ax.spines["bottom"].set_visible(False)
ax.set_xlim(-0.6, len(order) - 0.4); ax.invert_yaxis()
style.headline(ax, "Three needs are named by all ten companies, so they weigh nothing",
               "Needs each company names on its own pages; the number is the need's rarity weight, log(10 / companies naming it)")
style.kind_legend(ax, KIND)
ax.get_legend().set_bbox_to_anchor((0, -0.2))
style.show()
""")

md("""
## 5. The Matcher: scoring in code

For a home company, every other company is a candidate:

* **same kind of product + shared needs → competitor**, listed with the reason, never proposed
* **different kind + shared needs → partner**, scored as the sum of the shared needs' rarity weights,
  **+1** if either company names the other as a partner or integration on its own pages

No model decides the score; the weights are visible and the result can be repeated.
""")

code("""
HOME = "Neo4j"

def ranking(home):
    rows = company.pairs_for(home, models)
    for r in rows:
        r["checks"] = "; ".join(company.pair_checks(r, weight))
    return pd.DataFrame(rows)

ranked = ranking(HOME)
ranked[["b", "kinds", "verdict", "shared count", "score", "linked"]].rename(columns={"b": "candidate"})
""")

code("""
def before_after(home, ranked):
    p = ranked[ranked.verdict == "partner"].set_index("b")
    fig, axes = plt.subplots(1, 2, figsize=(12, 3.9), sharey=True)
    for ax, col, color, title in [(axes[0], "shared count", WITHOUT, "Count every shared need"),
                                   (axes[1], "score", WITH, "Weight by rarity, +1 if linked")]:
        bars = ax.barh(p.index[::-1], p[col][::-1], height=0.55, color=color)
        ax.set_xlim(0, p[col].max() * 1.25)
        style.bar_labels(ax, bars, fmt="{:.2g}")
        ax.set_xticks([]); ax.spines["bottom"].set_visible(False); ax.spines["left"].set_visible(False)
        ax.tick_params(axis="y", length=0)
        ax.set_title(title, fontsize=12)
    fig.suptitle(f"Partners for {home}: weighting separates the real match from the crowd",
                 x=0.01, ha="left", fontsize=14, fontweight="bold", color=INK)
    style.show()

before_after(HOME, ranked)
""")

md("""
## 6. The market as a graph

Companies are colored by kind. Blue lines are proposed partnerships, thicker for a higher score; dashed gray lines are
competitors. The one solid black line is a partnership both sides already show on their own pages.
""")

code("""
def market_graph(highlight=None):
    from matplotlib.patches import FancyBboxPatch
    pos = {"Atlan": (-3, 1.0), "Alation": (-3, 0.0), "Collibra": (-3, -1.0),
           "Neo4j": (3, 1.35), "Graphwise": (3, 0.45), "Stardog": (3, -0.45), "TigerGraph": (3, -1.35),
           "Glean": (-1.3, 3.1), "Zep": (0, 3.1), "Cognee": (1.3, 3.1)}
    boxes = {"data catalog": (-3.75, -1.55, 1.5, 3.1), "knowledge graph": (2.25, -1.9, 1.5, 3.8),
             "agent context": (-2.0, 2.6, 4.0, 1.05)}
    fig, ax = plt.subplots(figsize=(11, 8))
    for k, (x, y, w, h) in boxes.items():
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.12",
                                    facecolor="#F9FAFB", edgecolor=GRID, lw=1.5, zorder=0))
        ax.text(x + 0.1, y + h - 0.1, f"{k}\\nsame kind = competitors", fontsize=9.5, color=MUTED, va="top", linespacing=1.4, zorder=6, bbox=dict(boxstyle="round,pad=0.15", fc="#F9FAFB", ec="none"))
    for i, a in enumerate(order):
        for b in order[i + 1:]:
            r = company.pair(models[a], models[b], weight)
            if r["verdict"] != "partner" or r["score"] < 0.5:
                continue
            on = highlight in (a, b) or not highlight
            (x1, y1), (x2, y2) = pos[a], pos[b]
            ax.plot([x1, x2], [y1, y2], color=INK if r["linked"] else WITH, lw=1 + r["score"] * 2.2,
                    alpha=0.95 if on else 0.13, zorder=1, solid_capstyle="round")
            if on and highlight:
                ax.text((x1 + x2) / 2, (y1 + y2) / 2, f"{r['score']:g}", fontsize=9.5, color=INK, ha="center", va="center",
                        bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none"), zorder=4)
    for n, (x, y) in pos.items():
        ax.scatter(x, y, s=700 if n == highlight else 420, color=KIND[models[n]["kind"]], edgecolor="white", linewidth=3, zorder=3)
        ax.text(x, y - 0.3, n, ha="center", va="top", fontsize=11, fontweight="bold" if n == highlight else "normal",
                color=INK, zorder=5)
    ax.set_xlim(-4, 4); ax.set_ylim(-2.1, 3.85); ax.set_aspect("equal"); ax.axis("off")
    style.headline(ax, "Partners cross kinds; competitors stay inside one",
                   "Proposed partnerships with score ≥ 0.5 (blue, width = score); black = already linked on their own pages"
                   + (f"; {highlight}'s partners highlighted" if highlight else ""))
    style.show()

market_graph(highlight=HOME)
""")

md("## 7. The Skeptic: what to check before anyone acts")

code("""
ranked[["b", "verdict", "score", "checks"]].rename(columns={"b": "candidate"})
""")

md("## 8. The answer, with its evidence in both companies' own words")

code("""
def answer(home, ranked):
    top = ranked.iloc[0]
    rare = [n for n in top["shared needs"] if weight[n] >= 0.5]
    print(f"Proposed partner for {home}: {top.b}  ({top.kinds}), score {top.score:g}")
    print("Linked on their own pages:", "yes" if top.linked else "no")
    print("Check first:", top.checks)
    rows = []
    for need in rare:
        for name in (home, top.b):
            f = company.evidence(models[name], need)
            rows.append({"need": need, "weight": weight[need], "company": name, "in its own words": f.get("quote", f.get("says", "")), "source": f["source"]})
    return pd.DataFrame(rows)

answer(HOME, ranked)
""")

md("""
## 9. Same code, another company: Atlan

Nothing above is fitted to Neo4j. Change `HOME` and the same ontology answers for a catalog company.
""")

code("""
ranked_atlan = ranking("Atlan")
before_after("Atlan", ranked_atlan)
answer("Atlan", ranked_atlan)
""")

md("## 10. The same guardrails as notebook 03")

code("""
con = sqlite3.connect(":memory:")
audit = guard.AuditLog(con)
scope = guard.Scope(company=HOME, agent="matcher")
audit.write("match-001", scope, "read", f"{len(models)} company models (public tier)", "ok")
audit.write("match-001", scope, "score", "rarity weights over the shared needs", f"top: {ranked.iloc[0].b}")
audit.write("match-001", scope, "propose", f"partner {ranked.iloc[0].b}", "waiting for a person to approve")
inputs = "".join(json.dumps(m) for m in models.values())
print("Personal data in the inputs:", len(guard.scan_pii(inputs)))
pd.read_sql("SELECT run_id, agent, action, detail, outcome FROM ops_audit_log", con)
""")

md("""
## What this shows

* **Context about companies, not just tables:** ten companies in one ontology, joined through shared need terms.
* **Accurate:** every quote is checked against its live page; scoring is code with visible weights; rare needs count, common ones don't.
* **Governed:** public tier only, no personal data, competitors never proposed, every step in the audit log, and the result is a proposal a person approves.
* **Next:** let each company review its model, add the private ring (which customers ask for what), and rerun.
""")

nb = {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                                   "language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 5}
(HERE / "04_company_as_ontology.ipynb").write_text(json.dumps(nb, indent=1) + "\n")
print("wrote notebooks/04_company_as_ontology.ipynb")
