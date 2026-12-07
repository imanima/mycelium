"""Run with:  python -m pytest -q"""
import sys
import pathlib

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from mycelium import agents, context, guard, load, synth  # noqa: E402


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


def test_load_writes_every_row_once():
    import io
    buf = io.StringIO()
    load.dump(buf)
    blocks = buf.getvalue().split("copy demo.")[1:]
    rows = {b.split(" ", 1)[0]: b.split("\n\\.\n")[0].count("\n") for b in blocks}
    assert rows == synth.counts(synth.build())


def test_company_ontology_is_sourced_and_competitors_excluded():
    from mycelium import company
    atlan, market = company.load_company("atlan"), company.load_market()
    assert company.unsourced(atlan) == []
    ranked = company.match(atlan, market)
    proposed = [r["candidate"] for r in ranked if r["score"] is not None]
    assert "Collibra" not in proposed and "Salesforce" not in proposed
    assert ranked[0]["score"] == max(r["score"] for r in ranked if r["score"] is not None)
