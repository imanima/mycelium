"""A company as an ontology, and the partner match on top of it.

Atlan is the example company. Every fact comes from its public pages, with the URL and a
short quote, and stays marked "proposed" until someone reviews it. The market candidates
come from the Context Layer Market Map sheet. Scoring is code with visible weights, so the
ranking can be repeated, questioned and changed; the Skeptic adds flags instead of hiding them.
"""
from __future__ import annotations

import collections
import json
import math
import pathlib

DATA = pathlib.Path(__file__).resolve().parents[1] / "data"
WEIGHTS = {"reach": 1.0, "complement": 1.0, "link": 1.0, "overlap": -1.0}


def load_company(name: str = "atlan") -> dict:
    return json.loads((DATA / f"{name}_company.json").read_text())


def load_market() -> dict:
    return json.loads((DATA / "market_candidates.json").read_text())


def load_all() -> dict[str, dict]:
    """Every company model in data/, keyed by company name."""
    out = {}
    for path in sorted(DATA.glob("*_company.json")):
        c = json.loads(path.read_text())
        out[c["company"]] = c
    return out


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
        flags.append(f"no shared need terms with {company['company']}")
    flags.append("market map row still Proposed, not approved")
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


# ---- Matching across company models, from the ontology alone -------------------------------

def needs(company: dict) -> set[str]:
    return {f["name"] for f in company["facts"] if f["class"] == "Need"}


def linked(a: dict, b: dict) -> bool:
    """True if either company names the other as a partner or an integration on its own pages."""
    def names(c):
        return {f["name"].lower() for f in c["facts"] if f["class"] in ("Partner", "Integration")}
    return b["company"].lower() in names(a) or a["company"].lower() in names(b)


def rarity(companies: dict[str, dict]) -> dict[str, float]:
    """How much a shared need says about a pair: log(N / companies naming it).

    A need every company names scores 0; a need only two companies name scores high.
    """
    counts = collections.Counter(n for c in companies.values() for n in needs(c))
    total = len(companies)
    return {n: round(math.log(total / k), 2) for n, k in counts.items()}


def pair(a: dict, b: dict, weight: dict[str, float]) -> dict:
    """One candidate pair. Same kind + shared needs = competitor; different kind + shared needs = partner.

    score = the rarity of each shared need, summed, plus 1 if either names the other on its own pages.
    """
    shared = sorted(needs(a) & needs(b), key=lambda n: -weight[n])
    is_linked = linked(a, b)
    if a.get("kind") == b.get("kind") and shared:
        verdict = "competitor"
    elif shared:
        verdict = "partner"
    else:
        verdict = "no overlap"
    score = round(sum(weight[n] for n in shared) + (1 if is_linked else 0), 2)
    return {"a": a["company"], "b": b["company"], "kinds": f"{a.get('kind')} + {b.get('kind')}",
            "shared needs": shared, "shared count": len(shared), "linked": is_linked, "verdict": verdict,
            "score": score if verdict == "partner" else None}


def pairs_for(home: str, companies: dict[str, dict]) -> list[dict]:
    """Every other company, scored for `home`. Partners first by score, then competitors."""
    weight = rarity(companies)
    rows = [pair(companies[home], c, weight) for n, c in companies.items() if n != home]
    order = {"partner": 0, "competitor": 1, "no overlap": 2}
    return sorted(rows, key=lambda r: (order[r["verdict"]], -(r["score"] or 0), r["b"]))


def evidence(company: dict, need: str) -> dict:
    """The fact behind one need: what the company says, where, in its own words."""
    return next(f for f in company["facts"] if f["class"] == "Need" and f["name"] == need)


def pair_checks(row: dict, weight: dict[str, float]) -> list[str]:
    """The Skeptic for a pair: what to check before anyone proposes it."""
    flags = []
    if row["verdict"] == "competitor":
        flags.append("same kind of product: a competitor, not proposed")
    rare = [n for n in row["shared needs"] if weight[n] >= 0.5]
    if row["verdict"] == "partner" and not rare:
        flags.append("shares only needs most of the market names")
    if not row["linked"]:
        flags.append("no link on either company's pages yet")
    flags.append("both models still proposed, not reviewed by the companies")
    return flags
