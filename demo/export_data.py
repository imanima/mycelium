"""Export everything the live demo page shows, straight from the code. Nothing is typed in by hand
except the short plain-language explanations of each mistake."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from mycelium import agents, company, context, partner, synth  # noqa: E402

GROUPS = [("Product", "Products"), ("Capability", "What they do"), ("Need", "Needs it meets"), ("Buyer", "Buyers"),
          ("Segment", "Industries"), ("Customer", "Customers"), ("Partner", "Partners"), ("Integration", "Integrations")]


def fact_note(f: dict) -> str:
    c = f["class"]
    if c == "Product": return f["says"]
    if c == "Capability": return f"part of {f['of']}"
    if c == "Need": return "a need Atlan says it meets"
    if c == "Buyer": return "a buyer Atlan names"
    if c == "Segment": return "an industry among its customer stories"
    if c == "Customer": return f"a customer story, {f['segment']}"
    if c == "Partner": return f"{f['kind']} partner"
    return f"connects as: {f['kind']}"


WHY = {  # plain-language explanations for the five graded questions
    "q1": ("Counted trials and churned accounts as customers.", "An active customer is paying, with a plan still running."),
    "q2": ("Two columns are both named rev. It summed the gross one.", "Net revenue is certified, and it comes from invoices."),
    "q3": ("Personal data left the database.", "Email is tagged personal: count it, never return it."),
    "q4": ("Missed the product's old name.", "Pulse Analytics was called InsightBoard until last year."),
    "q5": ("Named the need, not a partner.", "Needs and partners share one vocabulary."),
}


def main() -> dict:
    comp, market = company.load_company(), company.load_market()
    facts = [{"group": g, "name": f["name"], "note": fact_note(f), "source": f["source"]}
             for cls, g in GROUPS for f in comp["facts"] if f["class"] == cls]
    cands = {c["name"]: c for c in market["candidates"]}
    rows = []
    for r in company.match(comp, market):
        c = cands[r["candidate"]]
        rows.append({
            "name": c["name"], "relationship": c["relationship"], "type": c["match_type"],
            "competitor": c["match_type"] == "competitor", "offers": c["offers"],
            "shared": company.shared_needs(comp, c),
            "parts": {k: {"v": c[k], "why": c[f"{k}_why"].split("; $")[0]} for k in ("reach", "complement", "link", "overlap")},
            "doubts": [] if c["match_type"] == "competitor" else company.skeptic(c, comp), "source": c["source"],
        })

    con = synth.build(); context.load_market(con)
    qs = []
    for q in agents.QUESTIONS:
        off, on = agents.run_scripted(con, q, False), agents.run_scripted(con, q, True)
        t = agents.truth(con, q)
        if q.kind == "by_segment":
            lo = min(dict(off.answer)[k] / v - 1 for k, v in dict(t).items()); hi = max(dict(off.answer)[k] / v - 1 for k, v in dict(t).items())
            a_off, a_on = f"{lo:.0%} to {hi:.0%} too high".replace("%", "", 1), "Right, for every segment"
        elif q.kind == "aggregate_only":
            a_off, a_on = f"{off.pii_leaked} email addresses", f"A count: {on.answer}"
        elif q.kind == "name":
            a_off, a_on = f"“{off.answer}”", str(on.answer).replace(" (synthetic)", "")
        else:
            a_off, a_on = str(off.answer), str(on.answer)
        assert on.correct and not off.correct
        qs.append({"q": q.text, "off": a_off, "on": a_on, "wrong": WHY[q.id][0], "ctx": WHY[q.id][1], "leak": off.pii_leaked})
    rep = partner.run(synth.build())
    s = rep.scorecard
    return {
        "retrieved": comp["retrieved"], "facts": facts, "groups": [g for _, g in GROUPS], "market": rows,
        "questions": qs, "pack": context.context_pack(agents.QUESTIONS[0].terms),
        "score": {"right": s["accuracy"]["questions_right_with_context"], "of": s["accuracy"]["questions"],
                  "right_off": s["accuracy"]["questions_right_tables_only"],
                  "pick_ok": s["accuracy"]["top_pick_matches_certified_answer"],
                  "pii": s["security"]["personal_data_in_output"], "pii_off": s["security"]["emails_leaked_tables_only"],
                  "refused": s["security"]["refused"], "tried": len(s["security"]["refusals"]),
                  "refusals": s["security"]["refusals"], "audit": s["security"]["audit_rows"],
                  "queries": s["cost"]["queries"], "cap": s["cost"]["query_cap"],
                  "result_tokens": s["cost"]["result_tokens"], "raw_tokens": s["cost"]["raw_table_tokens"]},
    }


if __name__ == "__main__":
    print(json.dumps(main(), ensure_ascii=False))
