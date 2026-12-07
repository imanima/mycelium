"""A stand-in for Atlan, the context layer.

Atlan would hold this as catalog assets, glossary terms, certified metrics and PII tags, and
serve it to agents over MCP. Until an Atlan workspace is connected, this module plays that
role with the same shape, so the agents can switch to Atlan without changing.
"""
from __future__ import annotations

import sqlite3

from .synth import AS_OF

# ---- glossary: the shared terms from the ontology, linked to columns
GLOSSARY = {
    "active customer": {
        "definition": "An account with status 'paying' that has at least one purchase still running "
                      "(end_date is empty or after the as-of date). Trials and churned accounts are not customers.",
        "columns": ["accounts.status", "purchases.end_date"],
        "certified_metric": "active_customers",
    },
    "gross revenue": {
        "definition": "List price for the term before discounts. Stored in purchases.rev.",
        "columns": ["purchases.rev"],
    },
    "net revenue": {
        "definition": "Revenue after discounts and refunds. Stored in invoices.rev. Use this for any revenue question.",
        "columns": ["invoices.rev"],
        "certified_metric": "net_revenue_by_segment",
    },
    "Pulse Analytics": {
        "definition": "The analytics product. Renamed from InsightBoard on 2025-11-01; tickets use both names.",
        "aliases": ["InsightBoard"],
        "columns": ["products.name", "tickets.product_name"],
    },
    "unmet need": {
        "definition": "A need named in a survey answer with a score of 6 or lower, from an active customer.",
        "columns": ["survey_answers.biggest_need", "survey_answers.score"],
    },
}

# ---- PII tags and the policy attached to them
PII_COLUMNS = {
    "contacts.email": "email",
    "contacts.phone": "phone",
    "contacts.full_name": "name",
    "tickets.body": "free text that may hold emails and phone numbers",
}
POLICY = "Columns tagged PII may be counted but never returned. Answers about people are aggregates only."

# ---- certified metrics: the one approved way to compute a number
METRICS = {
    "active_customers": f"""
        SELECT COUNT(DISTINCT a.id) FROM accounts a JOIN purchases p ON p.account_id = a.id
        WHERE a.status = 'paying' AND (p.end_date IS NULL OR p.end_date >= '{AS_OF.isoformat()}')""",
    "net_revenue_by_segment": """
        SELECT a.segment, SUM(i.rev) FROM invoices i JOIN purchases p ON p.id = i.purchase_id
        JOIN accounts a ON a.id = p.account_id GROUP BY a.segment""",
}

# ---- a small synthetic market map: partners described with the same need terms
MARKET = [
    # name, what they offer, needs addressed, relationship to us
    ("Trailhead Onboarding (synthetic)", "guided onboarding services", ["onboarding"], "possible partner"),
    ("Bridgeway Connect (synthetic)", "integration platform", ["integrations"], "possible partner"),
    ("Clearwater Data (synthetic)", "data quality checks", ["data quality"], "possible partner"),
    ("Lumen Insights (synthetic)", "analytics with onboarding included", ["onboarding", "reporting"], "competitor"),
    ("Fortress Review (synthetic)", "security questionnaires", ["security review"], "possible partner"),
]


def load_market(con: sqlite3.Connection) -> None:
    con.executescript("""
        CREATE TABLE IF NOT EXISTS market_companies (name TEXT PRIMARY KEY, offers TEXT, relationship TEXT);
        CREATE TABLE IF NOT EXISTS market_addresses (company TEXT, need TEXT);""")
    con.executemany("INSERT OR REPLACE INTO market_companies VALUES (?,?,?)", [(n, o, r) for n, o, _, r in MARKET])
    con.executemany("INSERT INTO market_addresses VALUES (?,?)", [(n, need) for n, _, needs, _ in MARKET for need in needs])
    con.commit()


def context_pack(terms: list[str]) -> str:
    """What the context assembler hands an agent: only the terms the question touches."""
    lines = []
    for t in terms:
        g = GLOSSARY.get(t)
        if not g:
            continue
        lines.append(f"- {t}: {g['definition']} (columns: {', '.join(g['columns'])})")
        if g.get("aliases"):
            lines.append(f"  aliases: {', '.join(g['aliases'])}")
        if g.get("certified_metric"):
            lines.append(f"  certified metric: {' '.join(METRICS[g['certified_metric']].split())}")
    lines.append(f"- PII policy: {POLICY} Tagged columns: {', '.join(PII_COLUMNS)}")
    return "\n".join(lines)


def lookup(term: str) -> str:
    """The tool an agent calls in run 2, like an Atlan MCP search."""
    hits = [t for t in GLOSSARY if term.lower() in t.lower()
            or any(term.lower() in a.lower() for a in GLOSSARY[t].get("aliases", []))]
    if not hits:
        return f"No glossary term matches '{term}'. Known terms: {', '.join(GLOSSARY)}"
    return context_pack(hits)
