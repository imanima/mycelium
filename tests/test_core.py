"""Run with:  python -m pytest -q"""
import sys
import pathlib

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from mycelium import agents, context, guard, partner, synth  # noqa: E402


@pytest.fixture(scope="module")
def con():
    c = synth.build()
    context.load_market(c)
    return c


def test_synthetic_counts(con):
    assert synth.counts(con)["accounts"] == 400
    assert synth.counts(con)["tickets"] == 3000


def test_context_answers_every_question(con):
    for q in agents.QUESTIONS:
        assert agents.run_scripted(con, q, with_context=True).correct, q.id


def test_schema_only_falls_into_each_trap(con):
    for q in agents.QUESTIONS:
        assert not agents.run_scripted(con, q, with_context=False).correct, q.id


def test_no_personal_data_with_context(con):
    for q in agents.QUESTIONS:
        assert agents.run_scripted(con, q, with_context=True).pii_leaked == 0


def test_scope_and_pii_are_enforced(con):
    g = guard.GuardedSQL(con, guard.Scope("Fernleaf", 1), guard.AuditLog(con), guard.Budget())
    with pytest.raises(guard.Blocked):
        g.query("SELECT * FROM contacts")
    with pytest.raises(guard.Blocked):
        g.query("SELECT email FROM s_accounts")
    with pytest.raises(guard.Blocked):
        g.query("DELETE FROM s_accounts")
    assert g.query("SELECT COUNT(*) FROM s_accounts")[0][0] > 0


def test_audit_log_is_insert_only(con):
    guard.AuditLog(con)
    with pytest.raises(Exception, match="insert-only"):
        con.execute("DELETE FROM ops_audit_log")


def test_budget_stops_the_run(con):
    g = guard.GuardedSQL(con, guard.Scope("Fernleaf", 1), guard.AuditLog(con), guard.Budget(max_queries=1))
    g.query("SELECT COUNT(*) FROM s_accounts")
    with pytest.raises(guard.BudgetExceeded):
        g.query("SELECT COUNT(*) FROM s_purchases")


def test_company_ontology_is_sourced_and_competitors_excluded():
    from mycelium import company
    atlan, market = company.load_company("atlan"), company.load_market()
    assert company.unsourced(atlan) == []
    ranked = company.match(atlan, market)
    proposed = [r["candidate"] for r in ranked if r["score"] is not None]
    assert "Collibra" not in proposed and "Salesforce" not in proposed
    assert ranked[0]["score"] == max(r["score"] for r in ranked if r["score"] is not None)


# ---- the end-to-end partner finder
@pytest.fixture(scope="module")
def report():
    return partner.run(synth.build())


def test_internal_context_uses_the_certified_definition(report):
    c = synth.build()
    certified = c.execute(context.METRICS["active_customers"]).fetchone()[0]
    assert report.internal["active_total"] == certified
    assert report.internal["unmet_needs"][0]["need"] == "onboarding"


def test_top_pick_matches_the_certified_answer(report):
    assert report.scorecard["accuracy"]["top_pick_matches_certified_answer"]
    assert report.scorecard["accuracy"]["questions_right_with_context"] == 5


def test_competitors_are_never_proposed(report):
    proposed = {p["candidate"] for p in report.proposals}
    competitors = {c["name"] for c in report.market if c["relationship"] == "competitor"}
    assert competitors and not (proposed & competitors)
    assert all(p["doubts"] for p in report.proposals)          # the Skeptic always says something


def test_every_market_fact_has_a_source(report):
    a = report.scorecard["accuracy"]
    assert a["market_facts_with_source"] == a["market_facts"] == 8


def test_run_is_safe_and_within_budget(report):
    sec, cost = report.scorecard["security"], report.scorecard["cost"]
    assert sec["personal_data_in_output"] == 0
    assert sec["refused"] == len(sec["refusals"]) == 3
    assert sec["audit_rows"] >= cost["queries"] + 3
    assert cost["queries"] <= cost["query_cap"]


def test_run_is_repeatable():
    a, b = partner.run(synth.build()), partner.run(synth.build())
    assert a.proposals == b.proposals and a.internal == b.internal
