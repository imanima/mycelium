"""Draws the three architecture diagrams as hand-placed SVG, then renders PNGs.

Run:  python docs/diagrams/build.py
SVG needs nothing extra. PNG export uses Playwright's Chromium if it is installed.
"""
import pathlib
from html import escape

HERE = pathlib.Path(__file__).parent
FONT = "Inter, 'Helvetica Neue', Helvetica, Arial, sans-serif"

KIND = {  # fill, border, text
    "public": ("#E8F3EC", "#2F7D4F", "#0F2A1A"),
    "private": ("#FDECEA", "#B3261E", "#3B0D0A"),
    "synthetic": ("#EEF0FB", "#4453B5", "#14193D"),
    "ops": ("#F3F4F6", "#6B7280", "#111827"),
    "atlan": ("#FFF4E0", "#C77700", "#3A2400"),
    "agent": ("#1F2937", "#1F2937", "#FFFFFF"),
    "model": ("#EEF0FB", "#4453B5", "#14193D"),
    "code": ("#E8F3EC", "#2F7D4F", "#0F2A1A"),
    "human": ("#FFF4E0", "#C77700", "#3A2400"),
    "step": ("#FFFFFF", "#1F2937", "#111827"),
}
PILLAR = {"Security": "#B3261E", "Accuracy": "#2F7D4F", "Observability": "#4453B5", "Cost": "#6B7280"}


class Canvas:
    def __init__(self, w, h, title):
        self.w, self.h, self.title = w, h, title
        self.back, self.front = [], []
        self.boxes = {}

    # ---- primitives
    def cluster(self, x, y, w, h, label, line="#D1D5DB", fill="#FFFFFF", dash=False):
        d = ' stroke-dasharray="6 4"' if dash else ""
        self.back.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="{fill}" stroke="{line}" stroke-width="1.6"{d}/>')
        self.back.append(f'<text x="{x+16}" y="{y+24}" font-size="14" font-weight="700" fill="#111827">{escape(label)}</text>')

    def box(self, key, x, y, w, h, title, sub="", kind="ops", shape="rect", size=14):
        fill, line, color = KIND[kind]
        sub_color = "#D1D5DB" if kind == "agent" else "#4B5563"
        out = []
        if shape == "cyl":
            ry = 7
            out.append(f'<path d="M{x},{y+ry} v{h-2*ry} a{w/2},{ry} 0 0,0 {w},0 v{-(h-2*ry)}" fill="{fill}" stroke="{line}" stroke-width="1.6"/>')
            out.append(f'<ellipse cx="{x+w/2}" cy="{y+ry}" rx="{w/2}" ry="{ry}" fill="{fill}" stroke="{line}" stroke-width="1.6"/>')
            top = y + 2 * ry
        elif shape == "pill":
            out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{h/2}" fill="{fill}" stroke="{line}" stroke-width="1.8"/>')
            top = y
        else:
            out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="9" fill="{fill}" stroke="{line}" stroke-width="1.6"/>')
            top = y
        lines = [l for l in sub.split("\n") if l] if sub else []
        n = 1 + len(lines)
        block = 17 + 14 * (n - 1)
        cy = top + (y + h - top) / 2 - block / 2 + 13
        out.append(f'<text x="{x+w/2}" y="{cy}" text-anchor="middle" font-size="{size}" font-weight="700" fill="{color}">{escape(title)}</text>')
        for i, l in enumerate(lines):
            out.append(f'<text x="{x+w/2}" y="{cy+16+14*i}" text-anchor="middle" font-size="11.5" fill="{sub_color}">{escape(l)}</text>')
        self.front += out
        self.boxes[key] = (x, y, w, h)

    def anchor(self, key, side, t=0.5):
        x, y, w, h = self.boxes[key]
        return {"l": (x, y + h * t), "r": (x + w, y + h * t), "t": (x + w * t, y), "b": (x + w * t, y + h)}[side]

    def arrow(self, pts, label="", color="#4B5563", width=1.6, dash=False, head=True, lpos=None, lanchor="middle"):
        d = "M" + " L".join(f"{px},{py}" for px, py in pts)
        mk = f' marker-end="url(#ah{color[1:]})"' if head else ""
        da = ' stroke-dasharray="6 5"' if dash else ""
        self.back.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width}"{da}{mk}/>')
        self._markers.add(color)
        if label:
            if lpos is None:
                (x1, y1), (x2, y2) = pts[len(pts) // 2 - 1], pts[len(pts) // 2]
                lpos = ((x1 + x2) / 2, (y1 + y2) / 2 - 6)
            for i, part in enumerate(label.split("\n")):
                self.front.append(f'<text x="{lpos[0]}" y="{lpos[1]+13*i}" text-anchor="{lanchor}" font-size="11" fill="#374151" '
                                  f'paint-order="stroke" stroke="#FFFFFF" stroke-width="4">{escape(part)}</text>')

    def text(self, x, y, s, size=12, color="#374151", weight="400", anchor="start"):
        self.front.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" font-weight="{weight}" fill="{color}">{escape(s)}</text>')

    def tag(self, x, y, label, color):
        w = 9 + 6.6 * len(label)
        self.front.append(f'<rect x="{x}" y="{y}" width="{w}" height="18" rx="9" fill="{color}"/>')
        self.front.append(f'<text x="{x+w/2}" y="{y+12.5}" text-anchor="middle" font-size="10.5" font-weight="600" fill="#FFFFFF">{escape(label)}</text>')
        return w

    def legend(self, x, y, items):
        for label, kind in items:
            fill, line, _ = KIND[kind]
            self.front.append(f'<rect x="{x}" y="{y}" width="16" height="12" rx="3" fill="{fill}" stroke="{line}" stroke-width="1.4"/>')
            self.text(x + 22, y + 10.5, label, 11.5)
            x += 34 + 6.4 * len(label)

    _markers = set()

    def svg(self):
        defs = "".join(
            f'<marker id="ah{c[1:]}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
            f'<path d="M0,0 L10,5 L0,10 z" fill="{c}"/></marker>' for c in sorted(self._markers))
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}" '
                f'font-family="{FONT}"><title>{escape(self.title)}</title><defs>{defs}</defs>'
                f'<rect width="100%" height="100%" fill="#FFFFFF"/>'
                + "\n".join(self.back + self.front) + "</svg>")


# --------------------------------------------------------------------------- 1. data
def data():
    c = Canvas(1400, 880, "Mycelium: data architecture")
    c.text(40, 34, "Data architecture", 20, "#111827", "700")
    c.text(40, 56, "Every source gets a tier when it enters. Agents reach data only through ask functions, and get meaning from Atlan.", 12.5, "#4B5563")

    c.cluster(30, 80, 220, 720, "Sources")
    c.box("pub", 45, 114, 190, 62, "Public", "websites, pricing, news,\nevents, marketplaces", "public")
    c.box("prv_s", 45, 388, 190, 62, "Private to the owner", "CRM, sales, surveys,\ntickets, referrals", "private")
    c.box("syn", 45, 556, 190, 52, "Synthetic company", "generated, fixed seed", "synthetic")
    c.box("rr", 45, 634, 190, 52, "Research Room", "events and surveys", "private")

    c.cluster(270, 80, 220, 720, "Ingest")
    c.box("fetch", 285, 119, 190, 52, "Fetch", "within robots.txt", "public")
    c.box("ext", 285, 200, 190, 52, "Extractor", "facts + quoted spans", "public")
    c.box("conn", 285, 388, 190, 62, "Read-only connector", "emails hashed at entry;\nonly the owner's rows", "private")

    c.cluster(510, 80, 560, 720, "Supabase", line="#3ECF8E")
    c.box("sto", 530, 119, 200, 52, "Storage", "page snapshots + hash", "ops")
    c.cluster(522, 180, 280, 604, "Postgres  (RLS on every table)", line="#9CA3AF", fill="#FAFAFA")
    sx, sw = 545, 235
    c.box("evd", sx, 214, sw, 52, "evidence", "proposed facts, snapshots", "public", "cyl")
    c.box("mkt", sx, 292, sw, 66, "market", "companies, offerings,\nterms, claims, edges", "public", "cyl")
    c.box("prv", sx, 386, sw, 66, "private", "customers, purchases,\ninteractions, by company", "private", "cyl")
    c.box("mat", sx, 478, sw, 52, "matching", "candidates, consents, intros", "ops", "cyl")
    c.box("demo", sx, 556, sw, 52, "demo", "the synthetic company", "synthetic", "cyl")
    c.box("res", sx, 634, sw, 52, "research", "23 Research Room tables", "private", "cyl")
    c.box("ops", sx, 712, sw, 52, "ops", "runs, audit_log, budgets, evals", "ops", "cyl")
    c.box("vec", 840, 296, 210, 58, "pgvector", "offerings, capabilities,\nneeds by meaning", "ops")
    c.box("fn", 840, 470, 210, 76, "ask functions", "the only door for agents;\naggregates, minimum counts,\nscoped to company + product", "ops")

    c.cluster(1100, 80, 270, 330, "Atlan: the context layer", line="#C77700", fill="#FFFDF8")
    c.box("cat", 1118, 116, 234, 50, "Catalog + lineage", "every table and column", "atlan")
    c.box("glo", 1118, 178, 234, 50, "Glossary", "terms from the ontology", "atlan")
    c.box("met", 1118, 240, 234, 50, "Certified metrics", "active customer, net revenue", "atlan")
    c.box("pii", 1118, 302, 234, 50, "PII tags + policies", "carried along lineage", "atlan")

    c.box("ag", 1135, 474, 200, 68, "Agents", "one company, one product\nper run", "agent")

    A = c.anchor
    c.arrow([A("pub", "r"), A("fetch", "l")])
    c.arrow([A("fetch", "r"), A("sto", "l")])
    c.arrow([A("fetch", "b"), A("ext", "t")])
    c.arrow([A("ext", "r"), (510, 226), (510, 240), A("evd", "l")])
    c.arrow([A("evd", "b"), A("mkt", "t")], "reviewer approves", lpos=(718, 286))
    c.arrow([A("prv_s", "r"), A("conn", "l")])
    c.arrow([A("conn", "r"), A("prv", "l")])
    c.arrow([A("syn", "r"), A("demo", "l")])
    c.arrow([A("rr", "r"), A("res", "l")])
    c.arrow([A("mkt", "r"), A("vec", "l")])
    for k in ["mkt", "prv", "mat", "demo", "res"]:
        x0, y0 = A(k, "r")
        c.arrow([(x0, y0), (812, y0), (812, 508), A("fn", "l")], color="#9CA3AF", width=1.3, head=(k == "res"))
    c.arrow([A("fn", "r"), A("ag", "l")], "data", width=2.4, color="#1F2937", lpos=(1092, 500))
    c.arrow([(1070, 140), A("cat", "l")], "crawled", dash=True, color="#C77700", lpos=(1084, 132))
    c.arrow([(1235, 410), A("ag", "t")], "context over MCP", width=2.4, color="#C77700", lpos=(1240, 446), lanchor="start")
    c.arrow([A("ag", "b"), (1235, 738), A("ops", "r")], "every step logged", dash=True, lpos=(1100, 732))

    c.legend(40, 840, [("Public", "public"), ("Private to the owner", "private"), ("Synthetic", "synthetic"),
                       ("Shared or operational", "ops"), ("Atlan", "atlan")])
    c.text(1360, 850, "Agents write only proposals; a person approves before anything reaches reviewed data.", 11.5, "#4B5563", anchor="end")
    return c


# --------------------------------------------------------------------------- 2. agents
def agents():
    c = Canvas(1400, 812, "Mycelium: agent architecture")
    c.text(40, 34, "Agent architecture", 20, "#111827", "700")
    c.text(40, 56, "Code runs the workflow. Models fill one typed step at a time. People approve at three gates.", 12.5, "#4B5563")

    c.cluster(30, 76, 1340, 104, "Orchestrator: code, not a model  (the Conference of the Birds' nine elements)", line="#2F7D4F", fill="#F7FBF8")
    names = ["Tool registry", "Model adapter", "Loop controller", "Context assembler", "State ledger",
             "Approval gate", "Validator", "Tracer", "Memory"]
    x = 48
    for i, n in enumerate(names):
        c.box(f"o{i}", x, 114, 136, 46, n, "", "code", size=13)
        x += 147

    c.cluster(30, 210, 880, 420, "Partner Matching workflow, version 1")
    W, G = 190, 34
    xs = [55 + i * (W + G) for i in range(4)]
    row = [("pro", "Profiler", "large model", "model"), ("ext", "Extractor", "small model, no tools", "model"),
           ("map", "Mapper", "small; large on hard cases", "model"), ("h1", "Owner approves", "the company model", "human")]
    for (k, t, s, kd), x in zip(row, xs):
        c.box(k, x, 252, W, 58, t, s, kd, "pill" if kd == "human" else "rect")
    row = [("sco", "Scout", "rules, then small model", "model"), ("mch", "Matcher", "SQL scoring, no model", "code"),
           ("skp", "Skeptic", "rules + small model", "model"), ("h2", "Both founders opt in", "mutual, field by field", "human")]
    for (k, t, s, kd), x in zip(row, xs):
        c.box(k, x, 392, W, 58, t, s, kd, "pill" if kd == "human" else "rect")
    row = [("int", "Introducer", "large model;\nconsented fields only", "model"), ("h3", "Owner approves", "the text", "human"),
           ("send", "Sending service", "adds contact details", "code")]
    for (k, t, s, kd), x in zip(row, xs):
        c.box(k, x, 532, W, 62, t, s, kd, "pill" if kd == "human" else "rect")
    A = c.anchor
    for a, b in [("pro", "ext"), ("ext", "map"), ("map", "h1"), ("sco", "mch"), ("mch", "skp"), ("skp", "h2"), ("int", "h3"), ("h3", "send")]:
        c.arrow([A(a, "r"), A(b, "l")])
    hx, _ = A("h1", "b")
    c.arrow([A("h1", "b"), (hx, 350), (150, 350), A("sco", "t")])
    hx2, _ = A("h2", "b")
    c.arrow([A("h2", "b"), (hx2, 490), (150, 490), A("int", "t")])
    c.text(xs[3] + 12, 560, "Every step: typed input,", 11.5, "#4B5563")
    c.text(xs[3] + 12, 576, "tool allowlist, output schema,", 11.5, "#4B5563")
    c.text(xs[3] + 12, 592, "budget.", 11.5, "#4B5563")

    c.cluster(940, 210, 430, 420, "Atlan showcase: same question, two runs", line="#C77700", fill="#FFFDF8")
    c.box("q", 965, 250, 190, 52, "Business question", "from the 20-question set", "ops")
    c.box("an", 965, 340, 190, 58, "Analyst", "large model, read-only", "model")
    c.box("sk2", 965, 436, 190, 52, "Skeptic", "re-runs the SQL", "model")
    c.box("ans", 965, 526, 190, 62, "Scored answer", "accuracy, PII leaks,\nqueries, tokens, time", "ops")
    c.box("r1", 1190, 300, 160, 56, "Run 1", "schema only", "ops")
    c.box("r2", 1190, 382, 160, 56, "Run 2", "+ Atlan over MCP", "atlan")
    c.arrow([A("q", "b"), A("an", "t")])
    c.arrow([A("an", "b"), A("sk2", "t")], "SQL + result", lpos=(1068, 422), lanchor="start")
    c.arrow([A("sk2", "b"), A("ans", "t")])
    c.arrow([A("an", "r", 0.35), (1172, 360), (1172, 328), A("r1", "l")], dash=True)
    c.arrow([A("an", "r", 0.65), (1172, 378), (1172, 410), A("r2", "l")], dash=True, color="#C77700")

    c.cluster(30, 660, 1340, 110, "Supabase runtime", line="#3ECF8E")
    rt = [("Queues", "one per step; resume after a gate"), ("Edge Functions", "model calls"), ("Cron", "Watcher, nightly evals"),
          ("Vault", "model and API keys"), ("Postgres ops schema", "runs, audit_log, budgets")]
    for i, (t, s) in enumerate(rt):
        c.box(f"rt{i}", 50 + i * 264, 698, 244, 52, t, s, "ops")

    c.arrow([(470, 180), (470, 210)], width=2.4, color="#2F7D4F")
    c.arrow([(1155, 180), (1155, 210)], width=2.4, color="#2F7D4F")
    c.arrow([(470, 630), (470, 660)], width=2.4, color="#3ECF8E")
    c.arrow([(1155, 630), (1155, 660)], width=2.4, color="#3ECF8E")

    c.legend(40, 784, [("Model step", "model"), ("Code", "code"), ("Human gate", "human"), ("Infrastructure", "ops")])
    return c


# --------------------------------------------------------------------------- 3. trust
def trust():
    c = Canvas(1400, 760, "Mycelium: security, accuracy and observability")
    c.text(40, 34, "Security, accuracy and observability", 20, "#111827", "700")
    c.text(40, 56, "Every agent run passes the same six checkpoints. The tags show which property each checkpoint protects.", 12.5, "#4B5563")

    c.cluster(30, 76, 1340, 210, "One agent run")
    steps = [
        ("s1", "1. Scope set by code", "company + product in\na short-lived token", ["Security"]),
        ("s2", "2. Context pack", "only the scope's data;\ncertified definitions", ["Security", "Accuracy", "Cost"]),
        ("s3", "3. Model step", "tool allowlist;\nweb text treated as data", ["Security", "Observability", "Cost"]),
        ("s4", "4. Validator", "schema, quoted sources,\nrules, PII scan", ["Accuracy", "Security"]),
        ("s5", "5. Skeptic", "re-runs the SQL;\nsample-size grade", ["Accuracy"]),
        ("s6", "6. Approval gate", "a person approves\nevery write", ["Security", "Observability"]),
    ]
    W, G = 196, 26
    for i, (k, t, s, tags) in enumerate(steps):
        x = 48 + i * (W + G)
        c.box(k, x, 118, W, 72, t, s, "human" if k == "s6" else "step")
        tx = x
        for tg in tags:
            tx += c.tag(tx, 202, tg, PILLAR[tg]) + 5
        if i:
            px = 48 + (i - 1) * (W + G) + W
            c.arrow([(px, 154), (x, 154)], width=2, color="#1F2937")
    x3 = 48 + 2 * (W + G) + W / 2
    x4 = 48 + 3 * (W + G) + W / 2
    c.arrow([(x4, 230), (x4, 258), (x3, 258), (x3, 226)], "fails: retry once, then a person", dash=True, lpos=((x3 + x4) / 2, 252))
    c.text(48, 276, "Every step writes a trace span and one audit_log row.", 11.5, "#4453B5", "600")

    cols = [
        ("Security", "#B3261E", "#FFFAFA", "private", [
            ("Row-level security by company", "on every private table"),
            ("Functions are the only door", "agents' role has no table grants"),
            ("Hashed emails; contacts apart", "agents see IDs, never addresses"),
            ("Consent checked twice", "at match time and at send time"),
            ("Keys in Vault", "no service key ever reaches an agent")]),
        ("Accuracy", "#2F7D4F", "#F7FBF8", "public", [
            ("Certified metrics + glossary", "from Atlan; a metrics table until then"),
            ("SQL computes, the model explains", "answers carry their SQL"),
            ("Every fact quotes its source", "checked against the snapshot"),
            ("Evals on a Supabase branch", "before any change merges"),
            ("Corrections become test cases", "the same mistake never twice")]),
        ("Observability and cost", "#4453B5", "#F8F9FE", "synthetic", [
            ("Trace span per step", "scope, tools, tokens, cost, outcome"),
            ("audit_log, insert-only", "pgaudit underneath"),
            ("Budgets per run", "stop with a labeled partial result"),
            ("Alerts", "blocked reads, planted instructions"),
            ("Unit cost", "per company, per match, per answer")]),
    ]
    for j, (title, line, fill, kind, items) in enumerate(cols):
        x = 30 + j * 460
        c.cluster(x, 316, 420, 400, title, line=line, fill=fill)
        for i, (t, s) in enumerate(items):
            c.box(f"{j}{i}", x + 18, 352 + i * 70, 384, 58, t, s, kind)
    c.text(40, 742, "Guardrails sit in three tiers: never broken (database rules), flagged (the Skeptic), flexible (prompts and the owner's edits).", 11.5, "#4B5563")
    return c


def main():
    outs = []
    for name, fn in [("1-data", data), ("2-agents", agents), ("3-trust", trust)]:
        c = fn()
        p = HERE / f"{name}.svg"
        p.write_text(c.svg())
        outs.append((p, c.w, c.h))
        print("svg", p.name)
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("Playwright not installed: SVGs only")
        return
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for p, w, h in outs:
            page = b.new_page(viewport={"width": w, "height": h}, device_scale_factor=2)
            page.set_content(f'<html><body style="margin:0">{p.read_text()}</body></html>')
            page.locator("svg").screenshot(path=str(p.with_suffix(".png")))
            print("png", p.with_suffix(".png").name)
        b.close()


if __name__ == "__main__":
    main()
