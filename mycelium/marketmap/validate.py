"""The Validator: code, no model. A proposed fact becomes valid only if every check passes.

  class       it is one of the ontology's classes
  quote       it has a quote of at most 25 words, and the quote is on the saved page, word for word.
              A name from a list (a customer, partner, integration, segment or buyer) may stand as its
              own quote: the name itself must be on the page.
  source      the page belongs to the company the fact is about
  personal    no email address or phone number anywhere in the fact
"""
from __future__ import annotations

import re

from . import store
from .fetch import norm

MAX_QUOTE_WORDS = 25
LISTED = {"Customer", "Partner", "Integration", "Segment", "Buyer"}
FIELDS = ("class", "name", "detail", "quote")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
PHONE = re.compile(r"(?:\+?\d{1,3}[-\s.])?\(?\d{3}\)?[-\s.]\d{3}[-\s.]\d{4}")


def check(fact: dict, snapshot_body: str | None) -> str:
    """Return '' if the fact is valid, or the reason it is not."""
    if fact.get("class") not in store.CLASSES:
        return f"unknown class {fact.get('class')!r}"
    if not (fact.get("name") or "").strip():
        return "no name"
    quote = norm(fact.get("quote") or "")
    if not quote and fact["class"] in LISTED:
        quote = norm(fact["name"])
    if not quote:
        return "no quote"
    if len(quote.split()) > MAX_QUOTE_WORDS:
        return f"quote longer than {MAX_QUOTE_WORDS} words"
    if snapshot_body is None:
        return "no saved page for this fact"
    if quote.rstrip(".,;:!") not in snapshot_body:
        return "quote is not on the saved page"
    text = " ".join(str(fact.get(k) or "") for k in FIELDS)
    if EMAIL.search(text) or PHONE.search(text):
        return "contains an email address or phone number"
    return ""


def validate_company(con, company: str) -> dict:
    """Check every proposed fact for a company; mark each valid or rejected with its reason."""
    rows = con.execute("""SELECT o.*, s.body, s.company AS page_company FROM observations o
                          LEFT JOIN snapshots s ON s.id = o.snapshot_id
                          WHERE o.company = ? AND o.status = 'proposed'""", (company,)).fetchall()
    counts = {"valid": 0, "rejected": 0}
    for r in rows:
        reason = check(dict(r), r["body"])
        if not reason and r["page_company"] != company:
            reason = "the page belongs to another company"
        status = "rejected" if reason else "valid"
        counts[status] += 1
        con.execute("UPDATE observations SET status = ?, reason = ? WHERE id = ?", (status, reason, r["id"]))
    con.commit()
    store.audit(con, "validator", company, "validate", counts, "ok")
    return counts
