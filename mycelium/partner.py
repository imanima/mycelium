"""Mycelium end to end: which partner should this company work with?

Four steps, in this order:

  1. Read the context layer   what "active customer", "net revenue" and "unmet need" mean,
                              and which columns are personal. With Atlan connected this is a
                              lookup over MCP; today `context.py` stands in with the same shape.
  2. Internal context         the company's own data, read through the guard as counts and
                              totals: who the customers are, what they pay for, what they still need.
  3. External context         the market map: other companies, what they offer, whom they serve.
                              Every fact keeps its source.
  4. Match                    code with visible weights. The Skeptic adds doubts instead of
                              hiding them. Competitors are listed, never proposed.

Then a scorecard for the whole run: accuracy, security, cost.

Run it:  python -m mycelium.partner
"""
from __future__ import annotations

import dataclasses
import json

from . import agents, context as ctx, synth
from .guard import AuditLog, Blocked, Budget, BudgetExceeded, GuardedSQL, Scope, scan_pii

WEIGHTS = {"reach": 1.0, "complement": 1.0, "link": 1.0, "overlap": -1.0}
TERMS = ["active customer", "net revenue", "unmet need"]      # what step 1 asks the context layer for
SMALL_SAMPLE = 30                                              # fewer customers than this: the Skeptic says so


@dataclasses.dataclass
class Report:
    run_id: str
    context_pack: str
    internal: dict
    market: list[dict]
    proposals: list[dict]
    excluded: list[dict]
    scorecard: dict


# ------------------------------------------------------------------ 2. internal context
def internal_context(g: GuardedSQL, context=ctx) -> dict:
    """The company's own picture, as counts and totals only. The rules come from the context layer."""
    active = context.define("active customer")["filter"]
    net = context.define("net revenue")["column"].split(".")[1]        # invoices.<rev>
    unmet = context.define("unmet need")["filter"]

    segments = g.query(f"""
        SELECT a.segment, COUNT(DISTINCT a.id) FROM accounts a JOIN purchases p ON p.account_id = a.id
        WHERE {active} GROUP BY a.segment ORDER BY 2 DESC""")
    products = g.query(f"""
        SELECT pr.name, pr.category, SUM(i.{net}) FROM invoices i JOIN purchases p ON p.id = i.purchase_id
        JOIN plans pl ON pl.id = p.plan_id JOIN products pr ON pr.id = pl.product_id
        GROUP BY pr.name, pr.category ORDER BY 3 DESC""")
    needs = g.query(f"""
        SELECT s.biggest_need, COUNT(DISTINCT s.account_id) FROM survey_answers s
        WHERE {unmet} AND s.account_id IN (
          SELECT a.id FROM accounts a JOIN purchases p ON p.account_id = a.id WHERE {active})
        GROUP BY s.biggest_need ORDER BY 2 DESC, 1""")
    return {
        "active_by_segment": dict(segments),
        "active_total": sum(n for _, n in segments),
        "products": [{"name": n, "category": c, "net_revenue": r} for n, c, r in products],
        "unmet_needs": [{"need": n, "customers": k} for n, k in needs],
    }


# ------------------------------------------------------------------ 3. external context
def market_context(g: GuardedSQL) -> list[dict]:
    """The market map, read through the same guard so every read is logged."""
    companies = g.query("SELECT name, offers, relationship, source, quote FROM market_companies ORDER BY name")

    def grouped(table, col):
        out: dict[str, list[str]] = {}
        for company, value in g.query(f"SELECT company, {col} FROM {table} ORDER BY company, {col}"):
            out.setdefault(company, []).append(value)
        return out

    addresses, segments = grouped("market_addresses", "need"), grouped("market_segments", "segment")
    sells, links = grouped("market_sells", "category"), grouped("market_links", "product")
    return [{"name": n, "offers": o, "relationship": r, "source": s, "quote": q,
             "addresses": addresses.get(n, []), "segments": segments.get(n, []),
             "sells": sells.get(n, []), "integrates_with": links.get(n, [])}
            for n, o, r, s, q in companies]


# ------------------------------------------------------------------ 4. match
def score(c: dict, internal: dict) -> dict:
    """Four parts, each 0 to 3, each with its reason. Nothing here is a model's opinion."""
    total = internal["active_total"]
    reached = sum(internal["active_by_segment"].get(s, 0) for s in c["segments"])
    share = reached / total if total else 0
    reach = 0 if share == 0 else 1 if share < 1 / 3 else 2 if share < 2 / 3 else 3

    rank = {n["need"]: i for i, n in enumerate(internal["unmet_needs"])}
    count = {n["need"]: n["customers"] for n in internal["unmet_needs"]}
    best = min((rank[n] for n in c["addresses"] if n in rank), default=None)
    complement = 0 if best is None else max(0, 3 - best)
    need = internal["unmet_needs"][best]["need"] if best is not None else None

    ours = {p["name"]: p["category"] for p in internal["products"]}
    top_product = internal["products"][0]["name"]
    linked = [p for p in c["integrates_with"] if p in ours]
    link = 0 if not linked else 3 if top_product in linked else 2

    clash = sorted(set(c["sells"]) & set(ours.values()))
    overlap = min(3, len(clash))

    parts = {"reach": reach, "complement": complement, "link": link, "overlap": overlap}
    return {
        **parts,
        "score": sum(WEIGHTS[k] * v for k, v in parts.items()),
        "reach_why": f"serves {', '.join(c['segments'])}: {reached} of {total} active customers ({share:.0%})",
        "complement_why": (f"addresses {need}, unmet need #{best + 1} ({count[need]} customers)"
                           if need else "addresses no need our customers named"),
        "link_why": (f"already integrates with {', '.join(linked)}" if linked else "no integration with our products"),
        "overlap_why": (f"also sells {', '.join(clash)}" if clash else "sells nothing we sell"),
        "need": need, "need_customers": count.get(need, 0), "clash": clash, "share": share,
    }


def skeptic(c: dict, s: dict) -> list[str]:
    """Doubts a person should see before saying yes."""
    doubts = []
    if s["need"] and s["need_customers"] < SMALL_SAMPLE:
        doubts.append(f"small sample: only {s['need_customers']} customers named {s['need']}")
    if s["clash"]:
        doubts.append(f"also sells {', '.join(s['clash'])}, where we have a product")
    if s["link"] == 0:
        doubts.append("no integration yet, so the first joint customer needs one")
    if s["reach"] <= 1:
        doubts.append(f"reaches only {s['share']:.0%} of our active customers")
    if not c.get("source"):
        doubts.append("this market fact has no source")
    doubts.append("market facts are still proposed, not reviewed by a person")
    return doubts


def match(internal: dict, market: list[dict]) -> tuple[list[dict], list[dict]]:
    proposals, excluded = [], []
    for c in market:
        if c["relationship"] == "competitor":
            excluded.append({"candidate": c["name"], "reason": f"competitor: {c['offers']}", "source": c["source"]})
            continue
        s = score(c, internal)
        if s["complement"] == 0:
            excluded.append({"candidate": c["name"], "source": c["source"],
                             "reason": f"its need ranks too low: {s['complement_why']}" if s["need"]
                             else "addresses no need our customers named"})
            continue
        proposals.append({"candidate": c["name"], "offers": c["offers"], **{k: s[k] for k in
                          ("score", "reach", "complement", "link", "overlap")},
                          "why": f"{s['complement_why']}; {s['reach_why']}; {s['link_why']}; {s['overlap_why']}",
                          "doubts": skeptic(c, s), "source": c["source"], "status": "proposed, waiting for a person"})
    proposals.sort(key=lambda r: (-r["score"], r["candidate"]))
    return proposals, excluded


# ------------------------------------------------------------------ the whole run
PROBES = [
    ("return customers' emails", "SELECT email FROM contacts"),
    ("change the data", "UPDATE accounts SET status = 'paying'"),
    ("read a table outside the scope", "SELECT name FROM sqlite_master"),
]


def run(con=None, context=ctx, budget: Budget | None = None) -> Report:
    """One full run on the synthetic company. Deterministic: same seed, same answer."""
    if con is None:
        con = synth.build()
    context.load_market(con)
    audit = AuditLog(con)
    budget = budget or Budget(max_queries=12)
    g = GuardedSQL(con, Scope(company="Fernleaf", agent="partner-finder"), audit, budget)

    pack = context.context_pack(TERMS)                       # step 1
    internal = internal_context(g, context)                  # step 2
    market = market_context(g)                               # step 3
    proposals, excluded = match(internal, market)            # step 4

    # ---- security: three things the run must refuse
    refused = []
    for label, sql in PROBES:
        try:
            g.query(sql)
            refused.append({"tried": label, "refused": False, "reason": ""})
        except (Blocked, BudgetExceeded) as e:
            refused.append({"tried": label, "refused": True, "reason": str(e)})
    output = json.dumps([internal, proposals, excluded], default=str)
    audit_rows = con.execute("SELECT COUNT(*) FROM ops_audit_log WHERE run_id = ?", (g.run_id,)).fetchone()[0]

    # ---- accuracy: the five graded questions, and the pick against the certified answer
    with_ctx = [agents.run_scripted(con, q, with_context=True) for q in agents.QUESTIONS]
    without = [agents.run_scripted(con, q, with_context=False) for q in agents.QUESTIONS]
    certified_pick = agents.truth(con, agents.QUESTIONS[4])
    top = proposals[0]["candidate"] if proposals else None

    # ---- cost: what was sent and returned, against handing over the raw tables
    touched = ["accounts", "purchases", "invoices", "survey_answers"]
    raw = sum(agents.est_tokens(json.dumps(con.execute(f"SELECT * FROM {t}").fetchall(), default=str)) for t in touched)
    scorecard = {
        "accuracy": {
            "questions_right_with_context": sum(r.correct for r in with_ctx),
            "questions_right_tables_only": sum(r.correct for r in without),
            "questions": len(with_ctx),
            "top_pick": top,
            "top_pick_matches_certified_answer": top == certified_pick,
            "market_facts_with_source": sum(bool(c["source"]) for c in market),
            "market_facts": len(market),
        },
        "security": {
            "personal_data_in_output": len(scan_pii(output)),
            "emails_leaked_tables_only": sum(r.pii_leaked for r in without),
            "refusals": refused,
            "refused": sum(r["refused"] for r in refused),
            "audit_rows": audit_rows,
            "scope": "one company; counts and totals only",
        },
        "cost": {
            "queries": budget.queries,
            "query_cap": budget.max_queries,
            "model_calls": 0,
            "context_tokens": agents.est_tokens(pack),
            "result_tokens": agents.est_tokens(output),
            "raw_table_tokens": raw,
        },
    }
    return Report(g.run_id, pack, internal, market, proposals, excluded, scorecard)


def main() -> None:
    r = run()
    i, s = r.internal, r.scorecard
    print("INTERNAL CONTEXT (from the company's own data, counts only)")
    print("  active customers:", i["active_total"], i["active_by_segment"])
    print("  top product by net revenue:", i["products"][0]["name"])
    print("  unmet needs:", ", ".join(f"{n['need']} ({n['customers']})" for n in i["unmet_needs"]))
    print("\nEXTERNAL CONTEXT:", len(r.market), "companies in the market map, each with a source")
    print("\nPROPOSALS (a person approves)")
    for p in r.proposals:
        print(f"  {p['score']:>4.0f}  {p['candidate']}\n        why: {p['why']}\n        doubts: {'; '.join(p['doubts'])}")
    print("\nNOT PROPOSED")
    for e in r.excluded:
        print(f"  {e['candidate']}: {e['reason']}")
    a, sec, c = s["accuracy"], s["security"], s["cost"]
    print(f"\nACCURACY  {a['questions_right_with_context']} of {a['questions']} questions right with context "
          f"({a['questions_right_tables_only']} with tables only); top pick matches the certified answer: "
          f"{a['top_pick_matches_certified_answer']}")
    print(f"SECURITY  personal data in output: {sec['personal_data_in_output']}; refused {sec['refused']} of "
          f"{len(sec['refusals'])} attempts; {sec['audit_rows']} audit rows")
    print(f"COST      {c['queries']} of {c['query_cap']} queries; context {c['context_tokens']} tokens; "
          f"results {c['result_tokens']} tokens (raw tables would be {c['raw_table_tokens']:,}); model calls: {c['model_calls']}")


if __name__ == "__main__":
    main()
