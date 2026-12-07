"""A company as an ontology, and the partner match on top of it.

Atlan is the example company. Every fact comes from its public pages, with the URL and a
short quote, and stays marked "proposed" until someone reviews it. The market candidates
come from the Context Layer Market Map sheet. Scoring is code with visible weights, so the
ranking can be repeated, questioned and changed; the Skeptic adds flags instead of hiding them.
"""
from __future__ import annotations

import collections
import json
import pathlib

DATA = pathlib.Path(__file__).resolve().parents[1] / "data"
WEIGHTS = {"reach": 1.0, "complement": 1.0, "link": 1.0, "overlap": -1.0}


def load_company(name: str = "atlan") -> dict:
    return json.loads((DATA / f"{name}_company.json").read_text())


def load_market() -> dict:
    return json.loads((DATA / "market_candidates.json").read_text())


def by_class(company: dict) -> dict[str, list[dict]]:
    out = collections.defaultdict(list)
    for f in company["facts"]:
        out[f["class"]].append(f)
    return dict(out)


def unsourced(company: dict) -> list[dict]:
    """Every fact must carry a source; this returns the ones that don't."""
    return [f for f in company["facts"] if not f.get("source")]


def shared_needs(company: dict, candidate: dict) -> list[str]:
    """The shared spine: needs the home company names that the candidate also addresses."""
    needs = {f["name"] for f in company["facts"] if f["class"] == "Need"}
    return sorted(needs & set(candidate["addresses"]))


def score(candidate: dict, weights: dict = WEIGHTS) -> float:
    return sum(weights[k] * candidate[k] for k in weights)


def skeptic(candidate: dict, company: dict) -> list[str]:
    flags = []
    if candidate["relationship"] == "Partner and competitor":
        flags.append(f"also a competitor: {candidate['overlap_why']}")
    if candidate.get("vendor_claims"):
        flags.append("its accuracy figures are vendor claims")
    if candidate["link"] == 0:
        flags.append("no partnership on record yet")
    if not shared_needs(company, candidate):
        flags.append("no shared need terms with Atlan")
    flags.append("still proposed: nobody at Atlan has reviewed these facts")
    return flags


def match(company: dict, market: dict, weights: dict = WEIGHTS) -> list[dict]:
    """Rank candidates. Competitors are listed with a reason, never proposed."""
    rows = []
    for c in market["candidates"]:
        excluded = c["match_type"] == "competitor"
        rows.append({
            "candidate": c["name"],
            "relationship": c["relationship"],
            "match type": c["match_type"],
            "score": None if excluded else score(c, weights),
            "reach": c["reach"], "complement": c["complement"], "link": c["link"], "overlap": c["overlap"],
            "shared needs": ", ".join(shared_needs(company, c)),
            "why": f"{c['reach_why']}. {c['complement_why']}. {c['link_why']}.",
            "checks": "competitor: not proposed" if excluded else "; ".join(skeptic(c, company)),
            "source": c["source"],
        })
    ranked = sorted([r for r in rows if r["score"] is not None], key=lambda r: -r["score"])
    return ranked + [r for r in rows if r["score"] is None]
