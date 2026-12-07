"""The answer key: hand-reviewed profiles that every agent is scored against.

The profiles in data/*_company.json are the draft key. Loading one saves each source page and puts its
facts through the same Validator the agents face, so the key itself is held to the rule it enforces.
"""
from __future__ import annotations

import json
import pathlib

from . import fetch, store, validate

DATA = pathlib.Path(__file__).resolve().parents[2] / "data"
FIRST_FIVE = {"Atlan": "atlan.com", "Neo4j": "neo4j.com", "Glean": "glean.com", "Zep": "getzep.com", "Collibra": "collibra.com"}


def load_draft(con, company: str, domain: str) -> dict:
    """Save the draft key's source pages, store its facts as proposed, validate them. Returns the counts."""
    model = json.loads((DATA / f"{company.lower()}_company.json").read_text())
    store.add_company(con, company, domain)
    pages: dict[str, int | None] = {}
    for f in model["facts"]:
        src = f["source"]
        if src not in pages:
            try:
                pages[src] = fetch.fetch(con, company, src)
            except Exception:
                pages[src] = None
        con.execute("""INSERT INTO observations (company, snapshot_id, run_id, class, name, detail, quote)
                       VALUES (?,?,?,?,?,?,?)""",
                    (company, pages[src], "answer-key-draft", f["class"], f["name"],
                     f.get("says") or f.get("of") or f.get("kind") or f.get("segment") or "", f.get("quote", "")))
    con.commit()
    counts = validate.validate_company(con, company)
    counts["pages saved"] = sum(1 for v in pages.values() if v)
    counts["pages refused"] = sum(1 for v in pages.values() if not v)
    return counts
