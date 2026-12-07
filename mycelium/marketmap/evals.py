"""Evals for the Extractor, graded by code against the answer key.

  grounding   share of the facts it proposed whose quote was on the page first time (before any retry)
  recall      share of answer-key facts it found, counting only key facts from pages it was given
  precision   share of its valid facts that are in the answer key. The key is not complete, so this is a
              floor: the unmatched facts are listed for the reviewer, who decides which are right.

Two facts match when they have the same class and either share a quote or share most of the words in
their names. That is a rough matcher. The Mapper replaces the name half of it with shared terms.
"""
from __future__ import annotations

import re
import time

from .fetch import norm

KEY = "answer-key-draft"
SMALL_WORDS = {"a", "an", "and", "the", "of", "for", "to", "in", "with", "on", "by", "your", "its"}


def _words(text: str) -> set:
    return set(re.findall(r"[a-z0-9]+", text.lower())) - SMALL_WORDS


def same(a, b) -> bool:
    if a["class"] != b["class"]:
        return False
    qa, qb = norm(a["quote"] or "").lower(), norm(b["quote"] or "").lower()
    if qa and qb and (qa in qb or qb in qa):
        return True
    wa, wb = _words(a["name"]), _words(b["name"])
    return bool(wa and wb) and len(wa & wb) / min(len(wa), len(wb)) >= 0.6


def score_extractor(con, company: str, label: str) -> dict:
    """Score one batch of Extractor runs, save the three numbers, and return them with the misses."""
    mine = con.execute("SELECT * FROM observations WHERE company = ? AND run_id LIKE ?", (company, label + "/%")).fetchall()
    first = [o for o in mine if not o["run_id"].endswith("/retry")]
    valid = [o for o in mine if o["status"] == "valid"]
    pages = {o["snapshot_id"] for o in mine} | {int(r["id"].rsplit("/", 1)[1]) for r in con.execute(
        "SELECT id FROM runs WHERE id LIKE ?", (label + "/%",))}
    key = [k for k in con.execute("SELECT * FROM observations WHERE company = ? AND run_id = ? AND status = 'valid'",
                                  (company, KEY)) if k["snapshot_id"] in pages]
    found = [k for k in key if any(same(k, o) for o in valid)]
    in_key = [o for o in valid if any(same(k, o) for k in key)]
    cost = con.execute("SELECT COALESCE(SUM(cost_usd),0) c, COALESCE(SUM(tokens),0) t FROM runs WHERE id LIKE ?", (label + "/%",)).fetchone()
    share = lambda part, whole: round(len(part) / len(whole), 3) if whole else None
    result = {"grounding": share([o for o in first if o["status"] == "valid"], first),
              "recall": share(found, key), "precision": share(in_key, valid),
              "proposed": len(first), "valid": len(valid), "key facts": len(key),
              "tokens": cost["t"], "cost_usd": round(cost["c"], 4),
              "missed": [(k["class"], k["name"]) for k in key if k not in found],
              "not in key": [(o["class"], o["name"]) for o in valid if o not in in_key]}
    for metric in ("grounding", "recall", "precision", "cost_usd"):
        if result[metric] is not None:
            con.execute("INSERT INTO eval_results VALUES (?,?,?,?,?,?)", (label, "extractor", company, metric, result[metric], time.time()))
    con.commit()
    return result
