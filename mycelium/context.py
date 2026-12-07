"""A stand-in for Atlan, the context layer.

Atlan would hold this as catalog assets, glossary terms, certified metrics and PII tags, and
serve it to agents over MCP. Until an Atlan workspace is connected, this module plays that
role with the same shape, so the agents can switch to Atlan without changing.
"""
from __future__ import annotations

import json
import pathlib
import sqlite3

from .synth import AS_OF

# ---- glossary: the shared terms from the ontology, linked to columns
GLOSSARY = {
    "active customer": {
        "definition": "An account with status 'paying' that has at least one purchase still running "
                      "(end_date is empty or after the as-of date). Trials and churned accounts are not customers.",
        "columns": ["accounts.status", "purchases.end_date"],
        "certified_metric": "active_customers",
        # the rule itself, so an agent applies it instead of re-deriving it (a = accounts, p = purchases)
        "filter": f"a.status = 'paying' AND (p.end_date IS NULL OR p.end_date >= '{AS_OF.isoformat()}')",
    },
    "gross revenue": {
        "definition": "List price for the term before discounts. Stored in purchases.rev.",
        "columns": ["purchases.rev"],
    },
    "net revenue": {
        "definition": "Revenue after discounts and refunds. Stored in invoices.rev. Use this for any revenue question.",
        "columns": ["invoices.rev"],
        "certified_metric": "net_revenue_by_segment",
        "column": "invoices.rev",
    },
    "Pulse Analytics": {
        "definition": "The analytics product. Renamed from InsightBoard on 2025-11-01; tickets use both names.",
        "aliases": ["InsightBoard"],
        "columns": ["products.name", "tickets.product_name"],
    },
    "unmet need": {
        "definition": "A need named in a survey answer with a score of 6 or lower, from an active customer.",
        "columns": ["survey_answers.biggest_need", "survey_answers.score"],
        "filter": "s.score <= 6",          # s = survey_answers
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

# ---- external context: the market map. One file, every fact with a source.
MARKET_FILE = pathlib.Path(__file__).resolve().parents[1] / "data" / "fernleaf_market.json"


def market_facts() -> list[dict]:
    return json.loads(MARKET_FILE.read_text())["companies"]


# name, what they offer, needs addressed, relationship to us
MARKET = [(c["name"], c["offers"], c["addresses"], c["relationship"]) for c in market_facts()]


def load_market(con: sqlite3.Connection) -> None:
    """Load the market map into tables the agent can read, described with the same need terms."""
    con.executescript("""
        DROP TABLE IF EXISTS market_companies; DROP TABLE IF EXISTS market_addresses;
        DROP TABLE IF EXISTS market_segments; DROP TABLE IF EXISTS market_sells; DROP TABLE IF EXISTS market_links;
        CREATE TABLE market_companies (name TEXT PRIMARY KEY, offers TEXT, relationship TEXT, source TEXT, quote TEXT);
        CREATE TABLE market_addresses (company TEXT, need TEXT);
        CREATE TABLE market_segments (company TEXT, segment TEXT);
        CREATE TABLE market_sells (company TEXT, category TEXT);
        CREATE TABLE market_links (company TEXT, product TEXT);""")
    for c in market_facts():
        con.execute("INSERT INTO market_companies VALUES (?,?,?,?,?)",
                    (c["name"], c["offers"], c["relationship"], c["source"], c["quote"]))
        con.executemany("INSERT INTO market_addresses VALUES (?,?)", [(c["name"], n) for n in c["addresses"]])
        con.executemany("INSERT INTO market_segments VALUES (?,?)", [(c["name"], x) for x in c["segments"]])
        con.executemany("INSERT INTO market_sells VALUES (?,?)", [(c["name"], x) for x in c["sells"]])
        con.executemany("INSERT INTO market_links VALUES (?,?)", [(c["name"], x) for x in c["integrates_with"]])
    con.commit()


def define(term: str) -> dict:
    """One glossary entry. With Atlan connected this is a glossary lookup over MCP."""
    if term not in GLOSSARY:
        raise KeyError(f"'{term}' is not in the glossary. Known terms: {', '.join(GLOSSARY)}")
    return GLOSSARY[term]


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
