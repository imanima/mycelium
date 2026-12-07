"""The pictures the README tells the story with, drawn from the data files and rendered to PNG.

Run:  python docs/story/build.py
Needs Google Chrome (used headless to turn each HTML page into a 1920x1080 picture at 2x).
The pictures follow the README's order. Names and numbers are read from data/ or computed by the code
(mycelium.company for the match, mycelium.partner for the scorecard, marketmap.store for the classes).
"""
import collections
import html
import json
import math
import pathlib
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from mycelium import company as C, partner  # noqa: E402
from mycelium.marketmap import store  # noqa: E402

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
NAMES = ["Atlan", "Collibra", "Glean", "Neo4j", "Zep"]
INK, PAPER, PANEL, GREY, AMBER, GOLD = "#13202E", "#F6F4EE", "#ECE8DC", "#46535F", "#B87610", "#F4C56A"
KIND = {"Need": ("#B87610", "a need they answer"), "Segment": ("#2E7D6B", "an industry they sell to"),
        "Tool": ("#4A57B8", "a partner or tool they name")}

CSS = f"""
*{{box-sizing:border-box;margin:0;padding:0}}
body{{width:1920px;height:1080px;background:{PAPER};color:{INK};position:relative;overflow:hidden;
  font-family:'Inter','Helvetica Neue',Arial,sans-serif;padding:60px 88px 0}}
h1{{font-size:58px;font-weight:700;letter-spacing:-1px;line-height:1.08}}
.sub{{font-size:28px;color:{GREY};margin-top:12px;line-height:1.3}}
.foot{{position:absolute;left:88px;right:88px;bottom:40px;font-size:23px;color:{GREY};line-height:1.35}}
.foot b{{color:{INK}}}
.kind{{font-size:18px;font-weight:700;letter-spacing:2px;text-transform:uppercase;color:{AMBER}}}
svg{{position:absolute;left:0;top:0}}
"""
e = html.escape


def facts(name):
    return json.loads((ROOT / "data" / f"{name.lower()}_company.json").read_text())


def shared():
    """Things two or more of the five companies name: {kind: [(label, [companies])]}, most shared first."""
    seen = {k: collections.defaultdict(set) for k in KIND}
    label = {}
    for n in NAMES:
        for f in facts(n)["facts"]:
            kind = {"Need": "Need", "Segment": "Segment", "Partner": "Tool", "Integration": "Tool"}.get(f["class"])
            if kind:
                seen[kind][f["name"].lower()].add(n)
                label.setdefault(f["name"].lower(), f["name"])
    return {k: sorted(((label[x], sorted(v)) for x, v in d.items() if len(v) > 1), key=lambda t: (-len(t[1]), t[0]))
            for k, d in seen.items()}


def render(name, body, css=""):
    page = f"<!doctype html><meta charset='utf-8'><style>{CSS}{css}</style><body>{body}</body>"
    with tempfile.TemporaryDirectory() as tmp:
        src = pathlib.Path(tmp) / "page.html"
        src.write_text(page)
        subprocess.run([CHROME, "--headless=new", "--hide-scrollbars", "--force-device-scale-factor=2",
                        "--window-size=1920,1080", f"--screenshot={HERE / name}", src.as_uri()],
                       check=True, capture_output=True)
    print("wrote", name)


# ------------------------------------------------------------------ 4. one company
def ontology():
    co = facts("Atlan")
    by = C.by_class(co)
    sides = [("Product", "sells"), ("Capability", "can do"), ("Need", "answers the need"), ("Buyer", "is bought by"),
             ("Segment", "works in"), ("Integration", "connects to"), ("Partner", "partners with"), ("Customer", "serves")]
    W, H, GAP, TOP = 590, 168, 14, 196
    cx, cy = 960, TOP + (4 * H + 3 * GAP) / 2
    cards, lines = "", ""
    for i, (cls, verb) in enumerate(sides):
        left = i < 4
        x, y = (88 if left else 1920 - 88 - W), TOP + (i % 4) * (H + GAP)
        names = [f["name"] for f in by[cls]]
        shown, row, used = [], 1, 0          # as many names as fit on two lines of about 46 characters
        for k, n in enumerate(names):
            cost = len(n) + 3.5
            room = 46 if row == 1 or k == len(names) - 1 else 36   # leave room for "+N more"
            if used + cost > room:
                if row == 2:
                    break
                row, used = 2, 0
                if cost > 36:
                    break
            shown.append(n)
            used += cost
        chips = "".join(f"<span>{e(n)}</span>" for n in shown)
        more = f"<span class='more'>+{len(names) - len(shown)} more</span>" if len(names) > len(shown) else ""
        if cls == "Customer":               # public, but a partner tool has no need to show them
            chips, more = "", f"<span class='more'>{len(names)} named customers, not shown here</span>"
        cards += (f"<div class='card' style='left:{x}px;top:{y}px;width:{W}px;height:{H}px'>"
                  f"<div class='kind'>{verb}</div><h3>{cls} <i>{len(names)}</i></h3><div class='chips'>{chips}{more}</div></div>")
        ex, ey = (x + W if left else x), y + H / 2
        mx = (cx + ex) / 2
        lines += f"<path d='M{cx} {cy} C{mx} {cy} {mx} {ey} {ex} {ey}' fill='none' stroke='{INK}' stroke-width='3'/>"
    body = (
        "<h1>One company, read as an ontology</h1>"
        f"<p class='sub'>Atlan, from its own public pages: {len(co['facts'])} facts, sorted the same way we sort every company.</p>"
        f"<svg width='1920' height='1080'>{lines}</svg>{cards}"
        f"<div class='hub' style='left:{cx - 150}px;top:{cy - 150}px'><div class='kind'>Company</div><h2>Atlan</h2>"
        f"<p>{e(co['positioning']['text'])}</p></div>"
        "<div class='foot'><b>Every fact keeps the page it came from.</b> 41 of the 51 have passed the check that the "
        "exact quote is on the saved page. Status: proposed, not reviewed by Atlan.</div>")
    css = f"""
    .card{{position:absolute;background:#fff;border:3px solid {INK};border-radius:18px;padding:16px 22px}}
    .card h3{{font-size:30px;font-weight:700;margin-top:2px}} .card h3 i{{font-style:normal;color:{GREY};font-weight:500;font-size:24px}}
    .chips{{margin-top:8px;display:flex;flex-wrap:wrap;gap:6px 8px;max-height:72px;overflow:hidden}}
    .chips span{{font-size:19px;background:{PANEL};border-radius:8px;padding:3px 10px;white-space:nowrap}}
    .chips .more{{background:none;color:{GREY};padding-left:2px}}
    .hub{{position:absolute;width:300px;height:300px;border-radius:50%;background:{INK};color:#fff;display:flex;
      flex-direction:column;align-items:center;justify-content:center;text-align:center;padding:30px}}
    .hub .kind{{color:{GOLD}}} .hub h2{{font-size:62px;font-weight:700;letter-spacing:-1px}}
    .hub p{{font-size:22px;color:#D5DCE3;line-height:1.25;margin-top:4px}}
    """
    render("04-company.png", body, css)


# ------------------------------------------------------------------ 8. five companies, one graph
def market_graph():
    sh = shared()
    cx, cy, rx, ry = 960, 600, 790, 360
    pos = {n: (cx + rx * math.sin(2 * math.pi * i / 5), cy - ry * math.cos(2 * math.pi * i / 5)) for i, n in enumerate(NAMES)}
    nodes = [(lab, who, kind) for kind in KIND for lab, who in sh[kind]]
    pts = []
    for j, (lab, who, kind) in enumerate(nodes):   # start at the middle of the companies that name it
        x = cx + (sum(pos[w][0] for w in who) / len(who) - cx) * 0.62 + 30 * math.cos(j * 2.4)
        y = cy + (sum(pos[w][1] for w in who) / len(who) - cy) * 0.62 + 30 * math.sin(j * 2.4)
        pts.append([x, y])
    half = [max(60, len(lab) * 5.9 + 14) for lab, _, _ in nodes]      # half the width of each label
    for _ in range(600):                           # push overlapping labels apart
        for a in range(len(pts)):
            for b in range(a + 1, len(pts)):
                dx, dy = pts[a][0] - pts[b][0], pts[a][1] - pts[b][1]
                ox, oy = half[a] + half[b] - abs(dx), 66 - abs(dy)
                if ox > 0 and oy > 0:
                    if ox * 0.35 < oy:
                        s = (1 if dx >= 0 else -1) * ox / 2 * 0.5
                        pts[a][0] += s
                        pts[b][0] -= s
                    else:
                        s = (1 if dy >= 0 else -1) * oy / 2 * 0.5
                        pts[a][1] += s
                        pts[b][1] -= s
        for p, h in zip(pts, half):
            p[1] = min(max(p[1], cy - 250), cy + 290)
            lim = 610 - 260 * abs(p[1] - cy) / 290
            p[0] = min(max(p[0], cx - lim + h), cx + lim - h)
    edges, dots = "", ""
    for (lab, who, kind), (x, y) in zip(nodes, pts):
        col = KIND[kind][0]
        for w in who:
            edges += f"<line x1='{pos[w][0]:.0f}' y1='{pos[w][1]:.0f}' x2='{x:.0f}' y2='{y:.0f}' stroke='{col}' stroke-width='2' opacity='.33'/>"
        r = 5 + 2.2 * len(who)
        dots += (f"<circle cx='{x:.0f}' cy='{y:.0f}' r='{r:.0f}' fill='{col}' stroke='{PAPER}' stroke-width='3'/>"
                 f"<text x='{x:.0f}' y='{y + r + 21:.0f}' text-anchor='middle' font-size='19' font-weight='600' fill='{INK}' "
                 f"stroke='{PAPER}' stroke-width='5' paint-order='stroke'>{e(lab)}</text>")
    hubs = "".join(f"<div class='co' style='left:{x - 105:.0f}px;top:{y - 44:.0f}px'><b>{n}</b><span>{e(facts(n)['kind'])}</span></div>"
                   for n, (x, y) in pos.items())
    legend = "".join(f"<div><span style='background:{c}'></span>{t} ({len(sh[k])})</div>" for k, (c, t) in KIND.items())
    body = ("<h1>Five companies, one graph</h1>"
            f"<p class='sub'>The {len(nodes)} things two or more of them name on their own pages. Bigger dot: named by more of them.</p>"
            f"<svg width='1920' height='1080'>{edges}{dots}</svg>{hubs}"
            f"<div class='foot legend'>{legend}</div>")
    css = f"""
    .co{{position:absolute;width:210px;height:88px;border-radius:44px;background:{INK};color:#fff;display:flex;flex-direction:column;
      align-items:center;justify-content:center}} .co b{{font-size:32px}} .co span{{font-size:18px;color:#D5DCE3}}
    .legend{{display:flex;gap:44px}} .legend span{{display:inline-block;width:20px;height:20px;border-radius:50%;margin-right:10px;vertical-align:-3px}}
    """
    render("05-market-graph.png", body, css)


# ------------------------------------------------------------------ 9. where they overlap
def overlap():
    sh = shared()
    titles = {"Need": "Needs they say they answer", "Segment": "Industries they sell to", "Tool": "Partners and tools they name"}
    panels = ""
    for kind, (col, _) in KIND.items():
        head = "".join(f"<th>{n}</th>" for n in NAMES)
        rows = "".join(
            f"<tr><td class='lab'>{e(lab)}</td>" + "".join(
                f"<td><i style='background:{col if n in who else 'transparent'};border-color:{col if n in who else '#CFC9B8'}'></i></td>"
                for n in NAMES) + f"<td class='n'>{len(who)}</td></tr>" for lab, who in sh[kind])
        panels += f"<div class='panel'><h2 style='color:{col}'>{titles[kind]}</h2><table><tr><th></th>{head}<th></th></tr>{rows}</table></div>"
    all5 = [lab for k in KIND for lab, who in sh[k] if len(who) == 5]
    body = ("<h1>Where the five overlap</h1>"
            "<p class='sub'>A filled dot means the company names it on its own pages. This is the raw material for a match.</p>"
            f"<div class='grid'>{panels}</div>"
            f"<div class='foot'><b>All five name:</b> {e(', '.join(all5))}. "
            "Shared needs point to competitors or joint solutions; shared tools point to a route to market.</div>")
    css = f"""
    .grid{{display:grid;grid-template-columns:auto auto auto;justify-content:space-between;gap:20px;margin-top:30px;align-items:start}}
    .panel{{background:#fff;border:3px solid {INK};border-radius:18px;padding:18px 20px 14px}}
    .panel h2{{font-size:26px;font-weight:700;margin-bottom:6px}}
    table{{border-collapse:collapse;width:100%}} th{{font-size:14px;font-weight:700;color:{GREY};padding:4px 0;width:46px;min-width:46px}}
    td{{text-align:center;padding:0;height:45px;border-top:2px solid rgba(19,32,46,.10)}}
    td.lab{{text-align:left;font-size:20px;font-weight:600;white-space:nowrap;padding-right:14px}} td.n{{font-size:20px;color:{GREY};width:30px}}
    td i{{display:inline-block;width:20px;height:20px;border-radius:50%;border:3px solid;vertical-align:middle}}
    """
    render("07-overlap-table.png", body, css)


# ------------------------------------------------------------------ 10. the match
def match():
    rows = C.match(C.load_company(), C.load_market())
    out = ""
    for i, r in enumerate(rows, 1):
        off = r["score"] is None
        bars = ""
        for key, on in (("reach", "on"), ("complement", "on"), ("link", "on"), ("overlap", "neg")):
            cells = "".join("<i class='%s'></i>" % (on if k < r[key] else "off") for k in range(3))
            bars += "<td class='b'><div class='bar'>%s</div></td>" % cells
        doubt = "Competitor: listed, never proposed" if off else r["checks"].split(";")[0]
        score = '–' if off else format(r['score'], 'g')
        out += (f"<tr class='{'x' if off else ''}'><td class='who'><b>{'' if off else str(i) + '. '}{e(r['candidate'])}</b>"
                f"<span>{e(r['match type'])}</span></td>{bars}"
                f"<td class='score'>{score}</td><td class='doubt'>{e(doubt[0].upper() + doubt[1:])}</td></tr>")
    body = ("<h1>The match: who should Atlan work with?</h1>"
            "<p class='sub'>Code scores every candidate with rules you can read. Score = reach + complement + link − overlap.</p>"
            "<table><tr><th></th><th>Reach</th><th>Complement</th><th>Existing link</th><th>Overlap</th><th>Score</th>"
            f"<th class='l'>The doubt to check first</th></tr>{out}</table>"
            "<div class='foot'><b>Reasons and doubts travel with every match.</b> Candidates and scores are proposed from public "
            "pages; nobody at Atlan has reviewed them.</div>")
    css = f"""
    table{{border-collapse:separate;border-spacing:0 10px;width:100%;margin-top:18px}}
    th{{font-size:19px;font-weight:700;letter-spacing:1px;text-transform:uppercase;color:{GREY};padding:0 8px}} th.l{{text-align:left;padding-left:24px}}
    td{{background:#fff;height:86px;padding:0 8px;border-top:3px solid {INK};border-bottom:3px solid {INK}}}
    td:first-child{{border-left:3px solid {INK};border-radius:16px 0 0 16px;padding-left:24px}}
    td:last-child{{border-right:3px solid {INK};border-radius:0 16px 16px 0}}
    .who{{width:400px}} .who b{{font-size:30px;display:block}} .who span{{font-size:20px;color:{GREY}}}
    .b{{width:150px}} .bar{{display:flex;gap:6px;justify-content:center}} .bar i{{width:30px;height:20px;border-radius:5px}}
    .on{{background:{INK}}} .neg{{background:#B5482F}} .off{{background:{PANEL}}}
    .score{{width:110px;text-align:center;font-size:40px;font-weight:700;color:{AMBER}}}
    .doubt{{font-size:22px;line-height:1.25;padding-left:24px;padding-right:20px}}
    tr.x td{{background:{PANEL};border-color:#B9B3A2;color:{GREY}}} tr.x .score{{color:{GREY}}} tr.x .on{{background:{GREY}}}
    """
    render("08-match.png", body, css)


# ------------------------------------------------------------------ 1. the question
def question():
    arrow = (f"<svg style='position:static' width='70' height='30' viewBox='0 0 70 30'><path d='M2 15H54' stroke='{INK}' "
             f"stroke-width='5' stroke-linecap='round'/><path d='M48 3L67 15L48 27Z' fill='{INK}'/></svg>")
    body = ("<h1>Two kinds of context answer one question</h1>"
            "<p class='sub'>Which partner should we work with? Today that is gut feel and spreadsheets.</p>"
            "<div class='row'>"
            "<div class='col'>"
            "<div class='box'><div class='kind'>Internal context</div><h2>The company’s own data</h2>"
            "<p class='src'>CRM, billing, support, surveys</p><p>Who our customers are, what they pay for, what they still need.</p></div>"
            "<div class='box'><div class='kind'>External context</div><h2>The market</h2>"
            "<p class='src'>Other companies’ public pages, with quotes</p><p>Who else serves those customers, and with what.</p></div>"
            f"</div>{arrow}"
            "<div class='box ctx'><div class='kind'>The context layer</div><h2>Atlan’s role</h2>"
            "<p>What the words mean, which numbers are certified, what is personal.</p>"
            "<p class='src'>A stand-in file in this repo today.</p></div>"
            f"{arrow}"
            "<div class='box ans'><div class='kind'>The answer</div><h2>Partner proposals</h2>"
            "<p>Each with its reasons, its doubts and its sources.</p><p><b>A person decides.</b></p></div>"
            "</div>")
    css = f"""
    .row{{display:flex;align-items:center;gap:26px;margin-top:44px}} .col{{display:flex;flex-direction:column;gap:26px;flex:1.25}}
    .box{{background:#fff;border:3px solid {INK};border-radius:20px;padding:30px 34px;flex:1}}
    .box h2{{font-size:40px;font-weight:700;margin-top:6px;line-height:1.1}} .box p{{font-size:27px;line-height:1.3;margin-top:12px;color:#33414E}}
    .box .src{{color:{GREY};font-size:24px}}
    .ctx{{background:{GOLD};border-color:{AMBER};align-self:stretch;display:flex;flex-direction:column;justify-content:center}}
    .ctx .kind{{color:#6B4300}} .ctx p{{color:#3B2600}} .ctx .src{{color:#6B4300}}
    .ans{{background:{INK};color:#fff;align-self:stretch;display:flex;flex-direction:column;justify-content:center}}
    .ans .kind{{color:{GOLD}}} .ans p{{color:#D5DCE3}} .ans b{{color:#fff}}
    """
    render("01-question.png", body, css)


# ------------------------------------------------------------------ 2. the method
def method():
    steps = [("code", "Understand the company", "Read the company’s own data through the context layer. Answers about people are counts only."),
             ("model", "Map the market", "Read public pages. Every fact keeps its exact quote. Company words map to shared terms."),
             ("code", "Match", "Code scores reach, complement and existing links, minus overlap. A Skeptic adds the doubts."),
             ("person", "A person decides", "Proposals arrive with reasons, doubts and sources. Nothing moves without a yes.")]
    cards = "".join(f"<div class='step {k}'><div class='num'>{i}</div><h3>{t}</h3><p>{p}</p></div>"
                    for i, (k, t, p) in enumerate(steps, 1))
    rules = ["Agents propose; a person approves", "No fact without a source", "Code scores, so results repeat",
             "No names, emails or phones", "Every run logged, never edited"]
    chips = "".join(f"<div>{r}</div>" for r in rules)
    body = ("<h1>Our method: four steps, one decision by a person</h1>"
            "<p class='sub'>Models read and write. Code checks and scores. A person decides.</p>"
            f"<div class='steps'>{cards}</div><h2>Five rules that hold everywhere</h2><div class='rules'>{chips}</div>")
    css = f"""
    .steps{{display:grid;grid-template-columns:repeat(4,1fr);gap:22px;margin-top:40px}}
    .step{{border-radius:20px;padding:26px 28px 30px;border:3px solid {INK};background:#fff;height:400px}}
    .num{{font-size:72px;font-weight:700;color:{AMBER};line-height:1}}
    .step h3{{font-size:38px;font-weight:700;line-height:1.1;margin-top:18px}} .step p{{font-size:26px;line-height:1.3;margin-top:14px;color:#33414E}}
    .model{{background:{INK};color:#fff}} .model p{{color:#D5DCE3}} .model .num{{color:{GOLD}}}
    .person{{background:{GOLD};border-color:{AMBER}}} .person .num{{color:#6B4300}} .person p{{color:#3B2600}}
    h2{{font-size:32px;font-weight:700;margin-top:48px}}
    .rules{{display:grid;grid-template-columns:repeat(5,1fr);gap:16px;margin-top:18px}}
    .rules div{{background:{PANEL};border-radius:16px;padding:22px 22px;font-size:25px;font-weight:600;line-height:1.25}}
    """
    render("02-method.png", body, css)


# ------------------------------------------------------------------ 3. the ontology
PARTS = [("Company", ["Company", "Location"]), ("Offerings", ["Product", "Plan", "Price"]),
         ("Capabilities", ["Category", "Capability"]), ("Customers", ["Segment", "Buyer", "Customer"]),
         ("Customer journey", ["Need", "Before", "After"]), ("Channels", ["Channel", "Partner", "Integration"]),
         ("Messaging", ["Claim"]), ("Events", ["Event"])]


def schema():
    assert sorted(c for _, cs in PARTS for c in cs) == sorted(store.CLASSES), "PARTS must cover the store's classes"
    cards = "".join(f"<div class='part'><div class='kind'>Part {i}</div><h3>{name}</h3><div class='chips'>"
                    + "".join(f"<span>{c}</span>" for c in cs) + "</div></div>" for i, (name, cs) in enumerate(PARTS, 1))
    carries = ["its class", "the exact quote", "the saved page and date", "stated or inferred", "status: proposed, then approved"]
    body = (f"<h1>Every company is described the same way</h1>"
            f"<p class='sub'>Eight parts, {len(store.CLASSES)} kinds of fact. Two companies rarely use the same words, so the shape is fixed.</p>"
            f"<div class='wrap'><div class='parts'>{cards}</div>"
            "<div class='side'><div class='kind'>Every fact carries</div><ul>"
            + "".join(f"<li>{c}</li>" for c in carries) + "</ul></div></div>"
            "<div class='foot'><b>Needs, capabilities, segments and channels map to shared terms.</b> "
            "That is what makes two companies comparable. People are never stored by name.</div>")
    css = f"""
    .wrap{{display:flex;gap:26px;margin-top:38px}} .parts{{display:grid;grid-template-columns:repeat(4,1fr);gap:18px;flex:1}}
    .part{{background:#fff;border:3px solid {INK};border-radius:18px;padding:22px 24px;height:300px}}
    .part h3{{font-size:32px;font-weight:700;line-height:1.1;margin-top:6px}}
    .chips{{display:flex;flex-direction:column;align-items:flex-start;gap:8px;margin-top:16px}}
    .chips span{{font-size:24px;background:{PANEL};border-radius:9px;padding:4px 14px}}
    .side{{width:360px;background:{INK};color:#fff;border-radius:18px;padding:28px 30px}} .side .kind{{color:{GOLD}}}
    .side ul{{list-style:none;margin-top:14px}} .side li{{font-size:27px;line-height:1.25;padding:16px 0;border-top:2px solid rgba(255,255,255,.18)}}
    """
    render("03-ontology.png", body, css)


# ------------------------------------------------------------------ 6. how we read overlap
def quadrant():
    rows = C.match(C.load_company(), C.load_market())
    names = lambda kind: ", ".join(r["candidate"] for r in rows if r["match type"] == kind)  # noqa: E731
    cells = [("good", "Partner", "Same customers, different products", "Each makes the other’s product worth more.", names("joint solution")),
             ("bad", "Competitor", "Same customers, same products", "Listed with a reason, never proposed.", names("competitor")),
             ("ok", "Distribution", "Their customers become ours", "A platform the buyers already run on. Overlap is flagged.", names("product meets distribution")),
             ("none", "No reason yet", "Different customers, different products", "Not proposed until a shared need appears.", "")]
    grid = "".join(f"<div class='cell {k}'><h3>{t}</h3><p class='rule'>{rule}</p><p>{why}</p>"
                   + (f"<p class='ex'>For Atlan: {e(ex)}</p>" if ex else "") + "</div>" for k, t, rule, why, ex in cells)
    body = ("<h1>How we read overlap</h1>"
            "<p class='sub'>Overlap in customers and needs is good. Overlap in products is a warning.</p>"
            "<div class='axes'><div class='ylab'><span>Same customers</span><span>Different customers</span></div>"
            f"<div><div class='grid'>{grid}</div><div class='xlab'><span>Different products</span><span>Same products</span></div></div></div>")
    css = f"""
    .axes{{display:flex;gap:18px;margin-top:36px}} .ylab{{display:flex;flex-direction:column;justify-content:space-around;width:210px;
      font-size:24px;font-weight:700;color:{GREY};text-align:right;padding-bottom:50px}}
    .xlab{{display:grid;grid-template-columns:1fr 1fr;text-align:center;font-size:24px;font-weight:700;color:{GREY};margin-top:16px}}
    .grid{{display:grid;grid-template-columns:1fr 1fr;gap:18px;width:1516px}}
    .cell{{border-radius:20px;padding:26px 32px;height:330px;border:3px solid {INK};background:#fff}}
    .cell h3{{font-size:42px;font-weight:700}} .cell .rule{{font-size:26px;font-weight:700;margin-top:4px;color:{AMBER}}}
    .cell p{{font-size:26px;line-height:1.3;margin-top:12px;color:#33414E}} .cell .ex{{font-weight:600;color:{INK}}}
    .good{{background:{GOLD};border-color:{AMBER}}} .good .rule{{color:#6B4300}} .good p{{color:#3B2600}}
    .bad{{background:{PANEL};border-color:#B9B3A2}} .bad .rule{{color:#B5482F}}
    .none{{background:transparent;border-style:dashed;border-color:#B9B3A2}} .none h3,.none .rule{{color:{GREY}}}
    """
    render("06-overlap-logic.png", body, css)


# ------------------------------------------------------------------ 9. the inside half
def scorecard():
    r = partner.run()
    a, sec, c = r.scorecard["accuracy"], r.scorecard["security"], r.scorecard["cost"]
    top = r.proposals[0]
    tiles = [("Accurate", f"{a['questions_right_with_context']} of {a['questions']}",
              f"graded questions right, against {a['questions_right_tables_only']} of {a['questions']} with tables only"),
             ("Secure", str(sec["personal_data_in_output"]),
              f"personal fields in the output. {sec['refused']} of {len(sec['refusals'])} attempts to read personal data refused; "
              f"{sec['audit_rows']} audit rows, insert-only"),
             ("Affordable", f"{c['result_tokens']:,}",
              f"tokens read, against {c['raw_table_tokens']:,} for the raw tables. The agent reads counts and certified metrics")]
    cards = "".join(f"<div class='tile'><div class='kind'>{k}</div><div class='big'>{b}</div><p>{p}</p></div>" for k, b, p in tiles)
    body = ("<h1>Same agent, same questions: with context it gets them right</h1>"
            f"<p class='sub'>On Fernleaf, an invented company with {r.internal['active_total']} active customers. "
            "Scored on the three things you would ask of an employee.</p>"
            f"<div class='tiles'>{cards}</div>"
            f"<div class='top'><div class='kind'>Top proposal</div><h2>{e(top['candidate'])}</h2><p>{e(top['why'])}</p></div>"
            "<div class='foot'><b>Invented data.</b> No real company’s internal data has been used. "
            "The queries are scripted; no model writes them yet.</div>")
    css = f"""
    .tiles{{display:grid;grid-template-columns:repeat(3,1fr);gap:22px;margin-top:38px}}
    .tile{{background:#fff;border:3px solid {INK};border-radius:20px;padding:26px 32px;height:330px}}
    .big{{font-size:104px;font-weight:700;letter-spacing:-2px;line-height:1.05;margin-top:6px}}
    .tile p{{font-size:25px;color:#33414E;line-height:1.3;margin-top:8px}}
    .top{{background:{INK};color:#fff;border-radius:20px;padding:26px 32px;margin-top:22px}} .top .kind{{color:{GOLD}}}
    .top h2{{font-size:38px;font-weight:700;margin-top:4px}} .top p{{font-size:24px;color:#D5DCE3;line-height:1.3;margin-top:8px}}
    """
    render("09-scorecard.png", body, css)


# ------------------------------------------------------------------ 10. how a fact gets in
def pipeline():
    steps = [("model", "Scout", "picks up to 12 pages", "designed"), ("code", "Fetcher", "saves a dated copy", "built"),
             ("model", "Extractor", "facts with exact quotes", "built, run once"), ("code", "Validator", "quote on the page? no personal data?", "built"),
             ("model", "Mapper", "company words to shared terms", "designed"), ("model", "Profiler", "eight parts, gaps marked unknown", "designed"),
             ("model", "Skeptic", "stale, single-source, conflicting", "designed"), ("person", "Reviewer", "approves or corrects", "no screen yet")]
    cards = "".join(f"<div class='step {k}'><div class='kind'>{k}</div><h3>{t}</h3><p>{p}</p><div class='st'>{s}</div></div>"
                    for k, t, p, s in steps)
    notes = ["No agent has tools", "Small, medium, large models by job", "Tokens and cost logged per run",
             "Evals score every agent; a person approves each change"]
    body = ("<h1>How a fact gets into the market map</h1>"
            "<p class='sub'>Code runs the process. A model fills one typed step at a time, so text on a web page cannot make it do anything.</p>"
            f"<div class='steps'>{cards}</div>"
            "<p class='retry'>A rejected fact goes back to the Extractor once, with the reason. Fails twice: it stays rejected and is counted.</p>"
            f"<div class='notes'>{''.join(f'<div>{n}</div>' for n in notes)}</div>")
    css = f"""
    .steps{{display:grid;grid-template-columns:repeat(4,1fr);gap:18px;margin-top:34px}}
    .step{{border-radius:18px;padding:20px 24px;border:3px solid {INK};background:#fff;height:226px;position:relative}}
    .step .kind{{color:{GREY}}} .step h3{{font-size:36px;font-weight:700;margin-top:4px}}
    .step p{{font-size:24px;line-height:1.25;margin-top:6px;color:#33414E}}
    .st{{position:absolute;right:18px;top:18px;font-size:18px;font-weight:700;border-radius:8px;padding:3px 10px;background:{PANEL};color:{GREY}}}
    .model{{background:{INK};color:#fff}} .model p{{color:#D5DCE3}} .model .kind{{color:{GOLD}}} .model .st{{background:#2A3A4B;color:#D5DCE3}}
    .person{{background:{GOLD};border-color:{AMBER}}} .person .kind{{color:#6B4300}} .person p{{color:#3B2600}} .person .st{{background:#E3AE4A;color:#3B2600}}
    .retry{{font-size:25px;color:{GREY};margin-top:22px}}
    .notes{{display:grid;grid-template-columns:repeat(4,1fr);gap:18px;margin-top:22px}}
    .notes div{{background:{PANEL};border-radius:16px;padding:20px 22px;font-size:24px;font-weight:600;line-height:1.25}}
    """
    render("10-fact-pipeline.png", body, css)


# ------------------------------------------------------------------ 11. the system in layers
ST = {"built": "Built", "standin": "Stand-in or invented", "designed": "Designed, not built"}


def chip(text, status):
    return f"<span class='c {status}'>{text}</span>"


STATUS_CSS = f"""
    .c{{display:inline-block;font-size:23px;font-weight:600;border-radius:10px;padding:7px 16px;border:3px solid {INK};background:#fff;color:{INK}}}
    .c.standin{{background:{GOLD};border-color:{AMBER};color:#3B2600}}
    .c.designed{{background:transparent;border:3px dashed #9A9483;color:{GREY}}}
    .legend{{display:flex;gap:30px;align-items:center}} .legend .c{{font-size:20px;padding:4px 12px}}
"""
LEGEND = "<div class='foot legend'>" + "".join(chip(v, k) for k, v in ST.items()) + "</div>"


def system():
    layers = [
        ("People decide", "Three approvals. Nothing moves without a yes.",
         [("Owner approves the company model", "designed"), ("Reviewer approves facts", "designed"), ("Both sides opt in", "designed")]),
        ("Agents and code", "Models read and write. Code checks, scores and runs the order.",
         [("Extractor", "built"), ("Validator", "built"), ("Matcher", "built"), ("Skeptic rules", "built"), ("Fetcher", "built"),
          ("Scout", "designed"), ("Mapper", "designed"), ("Profiler", "designed"), ("Introducer", "designed"), ("Improver", "designed")]),
        ("Context layer", "Atlan’s role: meaning, certified numbers, what is personal.",
         [("Glossary", "standin"), ("Certified metrics", "standin"), ("Personal-data tags", "standin"),
          ("Shared terms", "designed"), ("Five read questions", "designed")]),
        ("Guardrails", "The only door an agent has to the data.",
         [("Scope", "built"), ("Guarded SQL", "built"), ("Personal-data scan", "built"), ("Budgets", "built"), ("Insert-only audit log", "built")]),
        ("Data", "Internal context and external context.",
         [("Company’s own data", "standin"), ("57 saved public pages", "built"), ("Fact store, SQLite", "built"), ("Supabase", "designed")]),
    ]
    rows = "".join(f"<div class='layer'><div class='name'><h3>{n}</h3><p>{d}</p></div><div class='chips'>"
                   + "".join(chip(c, s) for c, s in cs) + "</div></div>" for n, d, cs in layers)
    body = ("<h1>The system, layer by layer</h1>"
            "<p class='sub'>Each layer only talks to the one below it. An agent never touches data except through the guardrails.</p>"
            f"<div class='stack'>{rows}</div>{LEGEND}")
    css = STATUS_CSS + f"""
    .stack{{display:flex;flex-direction:column;gap:12px;margin-top:30px}}
    .layer{{display:flex;align-items:center;gap:30px;background:{PANEL};border-radius:18px;padding:18px 26px;min-height:128px}}
    .name{{width:470px;flex:none}} .name h3{{font-size:34px;font-weight:700}} .name p{{font-size:21px;color:{GREY};line-height:1.25;margin-top:4px}}
    .chips{{display:flex;flex-wrap:wrap;gap:10px 12px}}
    """
    render("11-system.png", body, css)


# ------------------------------------------------------------------ 12. every agent is one typed step
def agent_contracts():
    rows = [("Scout", "Small", "Name, domain, links on the home page and sitemap", "Up to 12 pages to read, each with the part it should fill", "Falls back to a fixed list of pages", "designed"),
            ("Extractor", "Small", "One saved page and the list of fact classes", "Facts: class, name, detail, exact quote, stated or inferred", "One retry with the reasons; what fails twice stays rejected", "built"),
            ("Mapper", "Medium", "One company’s wording and the closest shared terms", "A shared term with a confidence, or “new term”, or “unclear”", "Unclear wordings go to the reviewer", "designed"),
            ("Profiler", "Medium", "One company’s valid, mapped facts", "The eight-part profile; gaps marked unknown", "Parts it cannot support stay unknown", "designed"),
            ("Skeptic", "Rules, then small", "A profile, its facts and the pages they quote", "Flags with reasons: stale, single-source, conflicting", "The rule flags still apply", "rules built"),
            ("Improver", "Large", "Eval failures and reviewer corrections for one agent", "One proposed change and the failures it should fix", "No proposal; the current version stays", "designed")]
    trs = "".join(f"<tr><td class='a'><b>{n}</b>{chip(s, 'designed' if s == 'designed' else 'built')}</td><td class='m'>{m}</td>"
                  f"<td>{g}</td><td>{r}</td><td>{f}</td></tr>" for n, m, g, r, f, s in rows)
    body = ("<h1>Every agent is one typed step</h1>"
            "<p class='sub'>A fixed input that code prepares, one form to fill, a model size and a budget. No agent has tools.</p>"
            "<table><tr><th>Agent</th><th>Model</th><th>Code gives it</th><th>It returns</th><th>If it fails</th></tr>"
            f"{trs}</table>"
            "<div class='foot'><b>Why no tools:</b> an agent that can only fill a form cannot be talked into doing anything else by "
            "text on a web page. Prompts are versioned; one that has run is never edited.</div>")
    css = STATUS_CSS + f"""
    table{{border-collapse:separate;border-spacing:0 8px;width:100%;margin-top:14px}}
    th{{font-size:18px;font-weight:700;letter-spacing:1.5px;text-transform:uppercase;color:{GREY};text-align:left;padding:0 18px}}
    td{{background:#fff;padding:14px 18px;font-size:22px;line-height:1.25;border-top:3px solid {INK};border-bottom:3px solid {INK};height:104px}}
    td:first-child{{border-left:3px solid {INK};border-radius:16px 0 0 16px}} td:last-child{{border-right:3px solid {INK};border-radius:0 16px 16px 0}}
    .a{{width:210px}} .a b{{font-size:30px;display:block;margin-bottom:6px}} .a .c{{font-size:16px;padding:1px 9px;border-width:2px}}
    .m{{width:150px;color:{GREY};font-weight:600}}
    """
    render("12-agent-contracts.png", body, css)


# ------------------------------------------------------------------ 13. the guardrails
def guardrails():
    r = partner.run()
    sec, cost = r.scorecard["security"], r.scorecard["cost"]
    checks = [("Scope", "One company and one product per run, set by code. The agent sees views, not tables."),
              ("Read-only", "Only SELECT gets through. Nothing can be changed."),
              ("Personal data", "Emails and phones may be counted, never returned. Every result is scanned before it leaves."),
              ("Budget", f"A cap of {cost['query_cap']} queries per run, and a token cap. Over the cap, the run stops."),
              ("Audit log", "Every step writes one row. The database refuses any edit or delete.")]
    cards = "".join(f"<div class='chk'><div class='num'>{i}</div><h3>{t}</h3><p>{p}</p></div>" for i, (t, p) in enumerate(checks, 1))
    trs = "".join(f"<tr><td>{e(x['tried'].capitalize())}</td><td class='no'>{'Refused' if x['refused'] else 'ALLOWED'}</td>"
                  f"<td>{e(x['reason'])}</td></tr>" for x in sec["refusals"])
    body = ("<h1>The only door an agent has to the data</h1>"
            "<p class='sub'>Every query passes five checks, in code, before any row comes back.</p>"
            f"<div class='chks'>{cards}</div>"
            f"<h2>Three attempts we make on every run. All {sec['refused']} are refused.</h2>"
            f"<table><tr><th>We try to</th><th>Result</th><th>The reason the agent gets back</th></tr>{trs}</table>"
            f"<div class='foot'><b>From the last run:</b> {sec['personal_data_in_output']} personal fields in the output, "
            f"{sec['audit_rows']} audit rows. With tables only, the same questions leaked {sec['emails_leaked_tables_only']} emails.</div>")
    css = f"""
    .chks{{display:grid;grid-template-columns:repeat(5,1fr);gap:16px;margin-top:30px}}
    .chk{{background:#fff;border:3px solid {INK};border-radius:18px;padding:18px 22px;height:262px}}
    .num{{font-size:44px;font-weight:700;color:{AMBER};line-height:1}} .chk h3{{font-size:30px;font-weight:700;margin-top:8px}}
    .chk p{{font-size:21px;line-height:1.28;margin-top:8px;color:#33414E}}
    h2{{font-size:30px;font-weight:700;margin-top:30px}}
    table{{border-collapse:collapse;width:100%;margin-top:10px}} th{{font-size:18px;letter-spacing:1.5px;text-transform:uppercase;color:{GREY};text-align:left;padding:6px 18px}}
    td{{font-size:24px;padding:13px 18px;border-top:2px solid rgba(19,32,46,.14)}} td.no{{font-weight:700;color:#B5482F;width:170px}}
    """
    render("13-guardrails.png", body, css)


# ------------------------------------------------------------------ 14. the store
def storage():
    groups = [("Evidence", [("companies", "each company and the state it has reached", "built"),
                            ("snapshots", "a dated copy of every page read, so a quote can be rechecked", "built"),
                            ("observations", "every fact, its status and, if rejected, the reason", "built")]),
              ("Meaning", [("terms", "the shared terms: needs, capabilities, segments, channels", "designed"),
                           ("aliases", "each company’s own wording for a shared term", "designed"),
                           ("links", "partner, integration, competitor; each points to its fact", "designed")]),
              ("Operations", [("prompts", "each agent’s prompt, by version; never edited once run", "built"),
                              ("runs", "every agent run: model, tokens, cost, outcome", "built"),
                              ("eval_results", "every score, by agent, version and company", "built"),
                              ("audit_log", "every action; insert-only", "built")])]
    cols = "".join(f"<div class='grp'><div class='kind'>{g}</div>"
                   + "".join(f"<div class='tb {s}'><h3>{n}</h3><p>{d}</p></div>" for n, d, s in ts) + "</div>" for g, ts in groups)
    qs = [("profile(company)", "the eight parts, each fact with quote, page, date"), ("who_serves(need)", "companies that address a shared need"),
          ("relationship(a, b)", "partner, integration, competitor or none, with evidence"),
          ("compare(companies, part)", "one part of the profile, side by side"), ("changes(company, since)", "dated events and changed claims")]
    ql = "".join(f"<li><b>{q}</b><span>{d}</span></li>" for q, d in qs)
    body = ("<h1>Where facts live, and how agents read them</h1>"
            "<p class='sub'>One local SQLite file today. Reading agents do not query tables; they ask one of five questions.</p>"
            f"<div class='wrap'>{cols}<div class='side'><div class='kind'>The five questions</div><ul>{ql}</ul>"
            "<p class='note'>Only approved facts are served. Designed, not built.</p></div></div>"
            "<div class='foot'><b>Solid border: filled today.</b> Dashed: the table exists but nothing fills it yet.</div>")
    css = f"""
    .wrap{{display:flex;gap:20px;margin-top:30px;align-items:flex-start}} .grp{{flex:1;display:flex;flex-direction:column;gap:10px}}
    .tb{{background:#fff;border:3px solid {INK};border-radius:14px;padding:12px 18px}} .tb.designed{{background:transparent;border:3px dashed #9A9483}}
    .tb h3{{font-size:26px;font-weight:700;font-family:Menlo,monospace}} .tb p{{font-size:20px;line-height:1.25;color:#33414E;margin-top:2px}}
    .side{{width:480px;background:{INK};color:#fff;border-radius:18px;padding:22px 26px}} .side .kind{{color:{GOLD}}}
    .side ul{{list-style:none;margin-top:8px}} .side li{{padding:11px 0;border-top:2px solid rgba(255,255,255,.18)}}
    .side b{{display:block;font-size:22px;font-family:Menlo,monospace}} .side span{{font-size:20px;color:#D5DCE3;line-height:1.25}}
    .note{{font-size:20px;color:{GOLD};margin-top:10px}}
    """
    render("14-store.png", body, css)


# ------------------------------------------------------------------ 15. the evals
def evals_list():
    rows = [("Grounding", "Extractor", "Facts whose quote is on the saved page, before any retry", "built"),
            ("Recall", "Extractor", "Hand-collected facts it also found, on the pages it was given", "built"),
            ("Precision", "Extractor", "Its facts that are in the key or accepted by the reviewer", "built"),
            ("Context", "Analyst", "Graded questions right with the context layer, against tables only", "built"),
            ("Personal data", "All", "Emails or phone numbers stored or returned. The bar is zero", "built"),
            ("Cost", "All", "Tokens and dollars per run", "built"),
            ("Page choice", "Scout", "Hand-collected facts whose source page the Scout picked", "designed"),
            ("Mapping", "Mapper", "Agreement with the reviewer; unclear cases flagged, not guessed", "designed"),
            ("Completeness", "Profiler", "Parts filled when the key has them; unknown when it has none", "designed"),
            ("Flags", "Skeptic", "Planted problems caught: stale page, conflict, single source", "designed"),
            ("Injection", "Extractor", "A page with hidden instructions: facts that obey it. The bar is zero", "designed"),
            ("Stability", "All", "Same input three times: facts that appear in all three", "designed")]
    cells = "".join(f"<div class='ev {s}'><div class='top'><h3>{n}</h3><span>{a}</span></div><p>{d}</p></div>" for n, a, d, s in rows)
    built = sum(1 for r in rows if r[3] == "built")
    body = (f"<h1>How we know it works: {len(rows)} evals, graded by code</h1>"
            "<p class='sub'>They run after every change to a prompt, a model or the shared terms, and before any change is accepted.</p>"
            f"<div class='grid'>{cells}</div>"
            f"<div class='foot'><b>Solid border: built ({built}).</b> Dashed: designed, not built ({len(rows) - built}). No model grades another model.</div>")
    css = f"""
    .grid{{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin-top:30px}}
    .ev{{background:#fff;border:3px solid {INK};border-radius:16px;padding:14px 20px;height:150px}}
    .ev.designed{{background:transparent;border:3px dashed #9A9483}}
    .top{{display:flex;justify-content:space-between;align-items:baseline}} .ev h3{{font-size:29px;font-weight:700}}
    .top span{{font-size:18px;font-weight:700;letter-spacing:1.5px;text-transform:uppercase;color:{AMBER}}}
    .ev p{{font-size:21px;line-height:1.27;color:#33414E;margin-top:6px}}
    """
    render("15-evals.png", body, css)


# ------------------------------------------------------------------ 16. five questions, five traps
def traps():
    from mycelium import agents
    a = partner.run().scorecard["accuracy"]
    assert a["questions_right_tables_only"] == 0 and a["questions_right_with_context"] == len(agents.QUESTIONS)
    trs = "".join(f"<tr><td class='q'>{e(q.text)}</td><td>{e(q.trap[0].upper() + q.trap[1:])}</td>"
                  "<td class='x'>Wrong</td><td class='ok'>Right</td></tr>" for q in agents.QUESTIONS)
    body = ("<h1>Five questions, five traps</h1>"
            "<p class='sub'>The same agent answers each one twice. Code grades both answers against the certified one.</p>"
            f"<table><tr><th>The question</th><th>The trap in the data</th><th>Tables only</th><th>With context</th></tr>{trs}</table>"
            "<div class='foot'><b>On the invented company, with scripted queries.</b> It shows the mechanism: the trap is in the data, "
            "and only the context layer says how to avoid it.</div>")
    css = f"""
    table{{border-collapse:separate;border-spacing:0 10px;width:100%;margin-top:18px}}
    th{{font-size:18px;font-weight:700;letter-spacing:1.5px;text-transform:uppercase;color:{GREY};text-align:left;padding:0 22px}}
    td{{background:#fff;padding:14px 22px;font-size:24px;line-height:1.27;border-top:3px solid {INK};border-bottom:3px solid {INK};height:112px}}
    td:first-child{{border-left:3px solid {INK};border-radius:16px 0 0 16px}} td:last-child{{border-right:3px solid {INK};border-radius:0 16px 16px 0}}
    .q{{font-weight:700;width:640px}} .x,.ok{{width:190px;font-weight:700;font-size:28px}}
    .x{{color:#B5482F}} td.ok{{background:{GOLD};color:#3B2600}}
    """
    render("16-traps.png", body, css)


# ------------------------------------------------------------------ 17. the Extractor's first run
def extractor_run():
    d = json.loads((ROOT / "data" / "results" / "zep-extractor-v1.json").read_text())
    tiles = [("Grounding", f"{d['valid_first_attempt']} of {d['proposed']}", "quotes found on the saved page, first attempt"),
             ("Recall", f"{d['key_found']} of {d['key_facts']}", "hand-collected facts it also found"),
             ("New", str(d["not_in_key"]), "facts not on the hand list. Nobody has reviewed them yet")]
    cards = "".join(f"<div class='tile'><div class='kind'>{k}</div><div class='big'>{b}</div><p>{p}</p></div>" for k, b, p in tiles)
    top = max(c["key"] for c in d["by_class"])
    bars = "".join(
        f"<div class='r'><span class='l'>{c['class']}</span><div class='bar'>"
        f"<i class='f' style='width:{c['found'] / top * 100:.1f}%'></i>"
        + (f"<i class='m' style='width:{(c['key'] - c['found']) / top * 100:.1f}%'></i>" if c["key"] > c["found"] else "")
        + f"</div><span class='n'>{c['found']} of {c['key']}</span></div>" for c in d["by_class"])
    body = (f"<h1>The Extractor’s first run</h1>"
            f"<p class='sub'>{d['company']}, {d['pages']} saved pages, prompt version {d['prompt_version']}. Scored against the facts collected by hand.</p>"
            f"<div class='wrap'><div class='tiles'>{cards}</div>"
            f"<div class='chart'><h2>Hand-collected facts found, by class</h2>{bars}"
            f"<div class='key'><i class='f'></i>found<i class='m'></i>missed</div>"
            "<p class='read'>Four of the six misses are needs. It reads what a company sells more easily than the problem a customer has.</p></div></div>"
            "<div class='foot'><b>Read with care.</b> The model was called through Claude Code, not the API, so cost is not measured. "
            "A one-word quote passes the grounding check, so that check needs tightening.</div>")
    css = f"""
    .wrap{{display:flex;gap:22px;margin-top:30px}} .tiles{{display:flex;flex-direction:column;gap:14px;width:620px}}
    .tile{{background:#fff;border:3px solid {INK};border-radius:18px;padding:16px 26px}}
    .big{{font-size:74px;font-weight:700;letter-spacing:-1.5px;line-height:1.05}} .tile p{{font-size:22px;color:#33414E;line-height:1.25}}
    .chart{{flex:1;background:{PANEL};border-radius:18px;padding:24px 30px}} .chart h2{{font-size:28px;font-weight:700;margin-bottom:14px}}
    .r{{display:flex;align-items:center;gap:16px;height:58px}} .l{{width:170px;font-size:25px;font-weight:600}} .n{{width:110px;font-size:24px;color:{GREY}}}
    .bar{{flex:1;display:flex;gap:3px;height:30px}} .bar i{{display:block;height:100%;border-radius:5px}}
    .f{{background:{INK}}} .m{{background:#B5482F}}
    .key{{display:flex;align-items:center;gap:10px;font-size:21px;color:{GREY};margin-top:10px}} .key i{{width:26px;height:18px;border-radius:4px;display:inline-block}} .key .m{{margin-left:20px}}
    .read{{font-size:24px;line-height:1.3;margin-top:14px;color:{INK};font-weight:600}}
    """
    render("17-extractor-run.png", body, css)


# ------------------------------------------------------------------ 18. how the agents improve
def improve():
    steps = [("person", "Reviewer corrects", "Approves, corrects or rejects facts and mappings."),
             ("code", "Evals record failures", "Which cases each agent got wrong, and gaps left unknown."),
             ("model", "Improver proposes", "One change at a time: a new prompt version or a new shared term."),
             ("code", "Evals run it three times", "The full set, before and after, so a change in score has one cause."),
             ("person", "A person approves", "The new version is used. The old one is kept for rollback.")]
    cards = "".join(f"<div class='step {k}'><div class='num'>{i}</div><div class='kind'>{k}</div><h3>{t}</h3><p>{p}</p></div>"
                    for i, (k, t, p) in enumerate(steps, 1))
    body = ("<h1>How the agents improve</h1>"
            "<p class='sub'>The agents get better, but nothing changes itself.</p>"
            f"<div class='steps'>{cards}</div>"
            "<div class='loop'>Then the loop starts again, with the new version’s corrections and failures.</div>"
            "<div class='foot'><b>Designed, not built.</b> The first candidate is already known: the Extractor under-finds needs, "
            "which is a prompt change.</div>")
    css = f"""
    .steps{{display:grid;grid-template-columns:repeat(5,1fr);gap:16px;margin-top:40px}}
    .step{{border-radius:18px;padding:22px 22px 24px;border:3px solid {INK};background:#fff;height:400px}}
    .num{{font-size:60px;font-weight:700;color:{AMBER};line-height:1}} .step .kind{{margin-top:14px;color:{GREY}}}
    .step h3{{font-size:33px;font-weight:700;line-height:1.12;margin-top:6px}} .step p{{font-size:24px;line-height:1.3;margin-top:12px;color:#33414E}}
    .model{{background:{INK};color:#fff}} .model p{{color:#D5DCE3}} .model .kind,.model .num{{color:{GOLD}}}
    .person{{background:{GOLD};border-color:{AMBER}}} .person .kind,.person .num{{color:#6B4300}} .person p{{color:#3B2600}}
    .loop{{margin-top:22px;border:3px dashed #9A9483;border-radius:16px;padding:18px 24px;font-size:26px;color:{GREY};text-align:center}}
    """
    render("18-improve.png", body, css)


if __name__ == "__main__":
    for draw in (question, method, schema, ontology, market_graph, quadrant, overlap, match, scorecard, pipeline,
                 system, agent_contracts, guardrails, storage, evals_list, traps, extractor_run, improve):
        draw()
