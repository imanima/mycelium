"""Three slide-sized pictures of the agents, drawn as HTML and rendered to PNG.

Run:  python docs/diagrams/build_agents.py
Needs Playwright's Chromium and the Inter font. Output: 1920x1080 at 2x.
"""
import pathlib

HERE = pathlib.Path(__file__).parent

CSS = """
*{box-sizing:border-box;margin:0;padding:0}
body{width:1920px;height:1080px;background:#F6F4EE;color:#13202E;
  font-family:'Inter',Arial,sans-serif;padding:64px 88px 52px;display:flex;flex-direction:column}
h1{font-family:'Inter Display','Inter',Arial,sans-serif;font-size:58px;font-weight:700;letter-spacing:-1px;line-height:1.08}
.sub{font-size:29px;color:#46535F;margin-top:12px;line-height:1.3}
.foot{font-size:24px;color:#46535F;margin-top:auto;padding-top:22px;line-height:1.35}
.foot b{color:#13202E}
.card{border-radius:18px;padding:20px 24px;display:flex;flex-direction:column;justify-content:center;
  background:#FFFFFF;border:3px solid #13202E}
.card h3{font-size:33px;font-weight:700;line-height:1.15}
.card p{font-size:25px;line-height:1.28;margin-top:8px;color:#33414E}
.kind{font-size:19px;font-weight:700;letter-spacing:2px;text-transform:uppercase;margin-bottom:8px}
.model{background:#13202E;border-color:#13202E;color:#FFFFFF}
.model p{color:#D5DCE3}.model .kind{color:#F0B95A}
.code .kind{color:#5B6875}
.person{background:#F4C56A;border-color:#B87610;border-radius:999px;padding:18px 40px;align-items:center;text-align:center}
.person .kind{color:#6B4300}.person p{color:#3B2600}
.arr{flex:0 0 56px;align-self:center}
.legend{display:flex;gap:36px;align-items:center;font-size:24px;color:#33414E}
.legend span{display:inline-block;width:34px;height:24px;border-radius:6px;border:3px solid #13202E;margin-right:10px;vertical-align:-5px;background:#fff}
.legend .m{background:#13202E}.legend .p{background:#F4C56A;border-color:#B87610;border-radius:12px}
"""

ARR = ('<svg class="arr" width="56" height="28" viewBox="0 0 56 28"><path d="M2 14H44" stroke="#13202E" '
       'stroke-width="4" stroke-linecap="round"/><path d="M38 4L52 14L38 24Z" fill="#13202E"/></svg>')
LEGEND = ('<div class="legend"><div><span class="m"></span>Model step</div><div><span></span>Code step</div>'
          '<div><span class="p"></span>A person decides</div></div>')


def card(kind, title, body, extra=""):
    label = {"model": "Model", "code": "Code", "person": "Person"}[kind]
    return (f'<div class="card {kind}" style="{extra}"><div class="kind">{label}</div>'
            f'<h3>{title}</h3><p>{body}</p></div>')


# ------------------------------------------------------------------ 1. the team
def team():
    rows = [
        ("1", "Understand the company", [
            card("model", "Profiler", "reads the company’s public pages"),
            card("model", "Extractor", "pulls facts, each with its quote"),
            card("model", "Mapper", "fits the facts into the ontology"),
            card("person", "Owner approves", "the company model"),
        ]),
        ("2", "Find partners", [
            card("model", "Scout", "finds candidates in the market map"),
            card("code", "Matcher", "scores each one with visible rules"),
            card("model", "Skeptic", "adds a doubt to check on every match"),
            card("person", "Both founders opt in", "field by field"),
        ]),
        ("3", "Introduce", [
            card("model", "Introducer", "drafts the intro from agreed fields only"),
            card("person", "Owner approves", "the text"),
            card("code", "Sender", "adds contact details and sends"),
            '<div class="end"><h3>Introduction made</h3><p>logged, with who approved it</p></div>',
        ]),
    ]
    out = []
    for n, name, cells in rows:
        inner = ARR.join(cells)
        out.append(f'<div class="lane"><div class="stage"><div class="num">{n}</div><h2>{name}</h2></div>'
                   f'<div class="steps">{inner}</div></div>')
    css = """
    .lanes{display:flex;flex-direction:column;gap:22px;margin-top:34px}
    .lane{display:flex;align-items:stretch;gap:28px;background:#ECE8DC;border-radius:24px;padding:22px 26px}
    .stage{flex:0 0 250px;display:flex;flex-direction:column;justify-content:center}
    .num{font-family:'Inter Display','Inter';font-size:60px;font-weight:700;color:#B87610;line-height:1}
    .stage h2{font-size:33px;font-weight:700;line-height:1.15;margin-top:6px}
    .steps{flex:1;display:flex;align-items:stretch}
    .steps .card{flex:1 1 0;min-height:178px}
    .end{flex:1 1 0;display:flex;flex-direction:column;justify-content:center;padding:0 12px 0 20px}
    .end h3{font-size:31px;font-weight:700;line-height:1.15}
    .end p{font-size:25px;color:#33414E;margin-top:8px;line-height:1.28}
    """
    body = (f'<h1>The agents: three stages, three approvals</h1>'
            f'<p class="sub">Each agent does one small job. Code runs the order. Nothing moves on until a person says yes.</p>'
            f'<div class="lanes">{"".join(out)}</div>'
            f'<div class="foot" style="display:flex;justify-content:space-between;align-items:center">{LEGEND}'
            f'<div><b>Agents never see names, emails or phone numbers.</b></div></div>')
    return css, body


# ------------------------------------------------------------------ 2. one run
def run():
    steps = [
        ("code", "1 Scope", "one company and one product, set by code"),
        ("code", "2 Context", "the certified meaning of the words in the question"),
        ("model", "3 Model", "writes the query, with allowed tools only"),
        ("code", "4 Validator", "read-only, in scope, no personal data in the result"),
        ("model", "5 Skeptic", "re-runs the query and grades the sample size"),
        ("person", "6 Approval", "a person approves every write"),
    ]
    cells = ARR.join(card(k, t, b) for k, t, b in steps)
    css = """
    .io{display:flex;justify-content:space-between;align-items:flex-end;margin-top:44px}
    .src{width:516px;border-radius:18px;padding:16px 22px;border:3px solid #B87610;background:#FFF6E3}
    .src.data{border-color:#13202E;background:#FFFFFF}
    .src h3{font-size:30px;font-weight:700}
    .src p{font-size:24px;color:#33414E;margin-top:6px;line-height:1.28}
    .down{display:flex;margin-top:6px;height:72px}
    .down div{display:flex;flex-direction:column;align-items:center;font-size:24px;font-weight:600;color:#33414E}
    .steps{display:flex;align-items:stretch}
    .steps .card{flex:1 1 0;min-height:310px;padding:20px 20px}
    .steps .person{border-radius:40px;padding:20px 20px}
    .steps .arr{flex:0 0 40px}
    .ends{display:flex;justify-content:space-between;font-size:26px;font-weight:700;margin-bottom:10px}
    .ticks{display:flex;justify-content:space-around;height:52px;padding:0 60px}
    .ticks i{width:0;border-left:4px dashed #5B6875;height:52px}
    .log{background:#13202E;color:#FFFFFF;border-radius:18px;padding:26px 30px;font-size:29px;line-height:1.35}
    .log b{color:#F0B95A}
    """
    varr = ('<svg width="28" height="34" viewBox="0 0 28 34"><path d="M14 0V22" stroke="{c}" stroke-width="4"/>'
            '<path d="M4 18L14 32L24 18Z" fill="{c}"/></svg>')
    # step centres: card width w and arrow 40 -> column i centre = i*(w+40)+w/2, w=(1744-200)/6
    w = (1744 - 5 * 40) / 6
    c2, c3 = 1 * (w + 40) + w / 2, 2 * (w + 40) + w / 2
    body = (
        '<h1>Inside one agent run</h1>'
        '<p class="sub">Every question passes the same six checkpoints, in the same order.</p>'
        '<div class="io" style="position:relative;height:150px">'
        f'<div class="src" style="position:absolute;left:0;width:{c2+70:.0f}px;bottom:0"><h3>Context layer · Atlan’s role</h3>'
        '<p>glossary, certified metrics, personal-data tags, lineage</p></div>'
        f'<div class="src data" style="position:absolute;left:{c3-70:.0f}px;bottom:0"><h3>Data · Supabase</h3>'
        '<p>read-only, and only through approved functions</p></div></div>'
        '<div class="down" style="position:relative">'
        f'<div style="position:absolute;left:{c2-14:.0f}px;top:2px;flex-direction:row;gap:12px">{varr.format(c="#B87610")}</div>'
        f'<div style="position:absolute;left:{c2-136:.0f}px;top:8px">meaning</div>'
        f'<div style="position:absolute;left:{c3-14:.0f}px;top:2px">{varr.format(c="#13202E")}</div>'
        f'<div style="position:absolute;left:{c3+28:.0f}px;top:8px">rows</div></div>'
        f'<div class="steps">{cells}</div>'
        '<div class="ticks"><i></i><i></i><i></i><i></i><i></i><i></i></div>'
        '<div class="log"><b>Audit log.</b> Every step writes one row: who asked, what scope, which tools, the cost, '
        'the outcome. The database refuses any edit or delete.</div>'
        f'<div class="foot" style="display:flex;justify-content:space-between;align-items:center">{LEGEND}'
        '<div>A failed check retries once, then goes to a person.</div></div>')
    return css, body


# ------------------------------------------------------------------ 3. context
def context():
    css = """
    .grid{display:grid;grid-template-columns:640px 150px 400px 150px 1fr;margin-top:34px;flex:1;align-items:stretch}
    .col{display:flex;flex-direction:column;gap:26px}
    .panel{border-radius:22px;padding:22px 26px;flex:1;display:flex;flex-direction:column;justify-content:center}
    .ctx{background:#FFF6E3;border:3px solid #B87610}
    .dat{background:#FFFFFF;border:3px solid #13202E}
    .panel h2{font-size:34px;font-weight:700}
    .panel .tag{font-size:23px;color:#6B4300;font-weight:600;margin-top:2px}
    .dat .tag{color:#5B6875}
    .panel ul{list-style:none;margin-top:14px}
    .panel li{font-size:26px;line-height:1.3;padding:7px 0;border-top:2px solid rgba(19,32,46,.14)}
    .panel li b{font-weight:700}
    .wire{display:flex;flex-direction:column;justify-content:space-around;align-items:center}
    .wire div{display:flex;flex-direction:column;align-items:center;font-size:24px;font-weight:600;color:#33414E;text-align:center;line-height:1.2;gap:8px}
    .agent{background:#13202E;color:#fff;border-radius:22px;display:flex;flex-direction:column;justify-content:center;padding:26px 28px;align-self:center;height:330px}
    .agent h2{font-size:42px;font-weight:700}
    .agent p{font-size:26px;line-height:1.3;color:#D5DCE3;margin-top:12px}
    .res{display:flex;flex-direction:column;gap:26px;justify-content:center}
    .r{border-radius:22px;padding:22px 26px}
    .r h3{font-size:27px;font-weight:700}
    .r .big{font-family:'Inter Display','Inter';font-size:64px;font-weight:700;line-height:1.05;margin-top:6px}
    .r p{font-size:25px;margin-top:4px}
    .bad{background:#ECE8DC;color:#33414E}
    .good{background:#F4C56A;color:#3B2600;border:3px solid #B87610}
    """
    big = ('<svg width="110" height="30" viewBox="0 0 110 30"><path d="M2 15H94" stroke="{c}" stroke-width="5" '
           'stroke-linecap="round"/><path d="M88 3L107 15L88 27Z" fill="{c}"/></svg>')
    body = (
        '<h1>What the agent is given before it answers</h1>'
        '<p class="sub">Two things, kept apart: what the business means, and the rows themselves.</p>'
        '<div class="grid">'
        '<div class="col">'
        '<div class="panel ctx"><h2>Context layer</h2><div class="tag">Atlan’s role. A stand-in file in the repo today.</div><ul>'
        '<li><b>Glossary:</b> what “active customer” means</li>'
        '<li><b>Certified metrics:</b> one definition of revenue</li>'
        '<li><b>Personal-data tags:</b> which columns to protect</li>'
        '<li><b>Lineage:</b> where a number came from</li></ul></div>'
        '<div class="panel dat"><h2>Data</h2><div class="tag">Supabase Postgres, with row-level security</div><ul>'
        '<li><b>Market:</b> public facts, each with its source</li>'
        '<li><b>Private:</b> the owner’s customers and sales</li>'
        '<li><b>Ops:</b> runs, audit log, test results</li></ul></div>'
        '</div>'
        f'<div class="wire"><div>meaning{big.format(c="#B87610")}over MCP</div>'
        f'<div>rows{big.format(c="#13202E")}read-only</div></div>'
        '<div class="agent"><h2>Agent</h2><p>one company and one product per run</p><p>sees IDs, never names or emails</p></div>'
        f'<div class="wire"><div>answer{big.format(c="#13202E")}with its query</div></div>'
        '<div class="res">'
        '<div class="r bad"><h3>Tables only</h3><div class="big">0 of 5 right</div><p>20 emails leaked</p></div>'
        '<div class="r good"><h3>Tables + context</h3><div class="big">5 of 5 right</div><p>0 emails leaked</p></div>'
        '</div></div>'
        '<div class="foot">Result from five scripted questions on a synthetic company (notebook 02). '
        'Not yet run with a live model or a real Atlan workspace.</div>')
    return css, body


def main():
    from playwright.sync_api import sync_playwright
    pages = [("4-agent-team", team), ("5-agent-run", run), ("6-agent-context", context)]
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for name, fn in pages:
            css, body = fn()
            html = f'<html><head><meta charset="utf-8"><style>{CSS}{css}</style></head><body>{body}</body></html>'
            (HERE / f"{name}.html").write_text(html)
            pg = b.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=2)
            pg.set_content(html)
            over = pg.evaluate("[document.body.scrollWidth, document.body.scrollHeight]")
            pg.screenshot(path=str(HERE / f"{name}.png"))
            print(name, "page size", over)
        b.close()


if __name__ == "__main__":
    main()
