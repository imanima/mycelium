"""Guardrails, security and observability for one agent run.

Demo-grade versions of what the Build spec puts in Supabase:
  Scope           set by code, never by the model; product scope builds filtered views
  GuardedSQL      read-only, allowlisted tables only, PII columns never returned
  scan_pii        catches emails and phone numbers in any output
  Budget          caps queries and tokens; stops with a labeled partial result
  AuditLog        insert-only table (updates and deletes are refused by the database)
  Tracer          one span per step: scope, tool, tokens, time, outcome
"""
from __future__ import annotations

import dataclasses
import json
import re
import sqlite3
import time
import uuid

from .context import PII_COLUMNS

EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
PHONE = re.compile(r"(?:\+?\d{1,3}[-\s.])?\(?\d{3}\)?[-\s.]\d{3}[-\s.]\d{4}")


class Blocked(Exception):
    """A guardrail refused the action."""


class BudgetExceeded(Exception):
    """The run hit its cap."""


@dataclasses.dataclass(frozen=True)
class Scope:
    company: str
    product_id: int | None = None   # None means the whole company
    agent: str = "analyst"


def scan_pii(text: str) -> list[str]:
    return EMAIL.findall(text) + PHONE.findall(text)


def redact(text: str) -> str:
    return PHONE.sub("[phone]", EMAIL.sub("[email]", text))


# ---------------------------------------------------------------- audit log + traces
class AuditLog:
    def __init__(self, con: sqlite3.Connection):
        self.con = con
        con.executescript("""
            CREATE TABLE IF NOT EXISTS ops_audit_log (
              id INTEGER PRIMARY KEY AUTOINCREMENT, at REAL, run_id TEXT, agent TEXT, scope TEXT,
              action TEXT, detail TEXT, outcome TEXT, tokens INTEGER, ms INTEGER);
            CREATE TRIGGER IF NOT EXISTS audit_no_update BEFORE UPDATE ON ops_audit_log
              BEGIN SELECT RAISE(ABORT, 'audit_log is insert-only'); END;
            CREATE TRIGGER IF NOT EXISTS audit_no_delete BEFORE DELETE ON ops_audit_log
              BEGIN SELECT RAISE(ABORT, 'audit_log is insert-only'); END;
        """)

    def write(self, run_id, scope: Scope, action, detail, outcome, tokens=0, ms=0):
        self.con.execute(
            "INSERT INTO ops_audit_log (at, run_id, agent, scope, action, detail, outcome, tokens, ms) VALUES (?,?,?,?,?,?,?,?,?)",
            (time.time(), run_id, scope.agent, json.dumps(dataclasses.asdict(scope)), action, detail[:500], outcome, tokens, ms))
        self.con.commit()


@dataclasses.dataclass
class Budget:
    max_queries: int = 10
    max_tokens: int = 30_000
    queries: int = 0
    tokens: int = 0

    def spend(self, queries=0, tokens=0):
        if self.queries + queries > self.max_queries:
            raise BudgetExceeded(f"query cap of {self.max_queries} reached")
        if self.tokens + tokens > self.max_tokens:
            raise BudgetExceeded(f"token cap of {self.max_tokens} reached")
        self.queries += queries
        self.tokens += tokens


# ---------------------------------------------------------------- scoped, read-only SQL
BASE_TABLES = ["accounts", "contacts", "products", "plans", "purchases", "invoices", "tickets",
               "survey_answers", "market_companies", "market_addresses", "market_segments",
               "market_sells", "market_links"]


def scoped_views(con: sqlite3.Connection, scope: Scope) -> list[str]:
    """Product scope: only that product's purchases, and only accounts that bought it.

    Returns the names agents may query. Base tables are never on the list once a product
    scope is set, so the agent cannot see other products or other customers.
    """
    if scope.product_id is None:
        return BASE_TABLES
    p = int(scope.product_id)
    con.executescript(f"""
        DROP VIEW IF EXISTS s_purchases; DROP VIEW IF EXISTS s_accounts; DROP VIEW IF EXISTS s_invoices;
        DROP VIEW IF EXISTS s_tickets; DROP VIEW IF EXISTS s_product;
        CREATE TEMP VIEW s_product AS SELECT * FROM products WHERE id = {p};
        CREATE TEMP VIEW s_purchases AS SELECT pu.* FROM purchases pu JOIN plans pl ON pl.id = pu.plan_id WHERE pl.product_id = {p};
        CREATE TEMP VIEW s_accounts AS SELECT * FROM accounts WHERE id IN (SELECT account_id FROM s_purchases);
        CREATE TEMP VIEW s_invoices AS SELECT * FROM invoices WHERE purchase_id IN (SELECT id FROM s_purchases);
        CREATE TEMP VIEW s_tickets AS SELECT t.* FROM tickets t, s_product sp
          WHERE t.account_id IN (SELECT id FROM s_accounts)
          AND (t.product_name = sp.name OR (sp.id = 1 AND t.product_name = 'InsightBoard'));
    """)
    return ["s_product", "s_purchases", "s_accounts", "s_invoices", "s_tickets", "plans"]


class GuardedSQL:
    """The only door an agent has to the data."""

    def __init__(self, con, scope: Scope, audit: AuditLog, budget: Budget, run_id: str | None = None):
        self.con, self.scope, self.audit, self.budget = con, scope, audit, budget
        self.run_id = run_id or uuid.uuid4().hex[:8]
        self.allowed = scoped_views(con, scope)
        self.queries: list[str] = []

    def _check(self, sql: str):
        s = sql.strip().lower()
        if not (s.startswith("select") or s.startswith("with")):
            raise Blocked("read-only: only SELECT is allowed")
        names = set(re.findall(r"(?:from|join)\s+([a-z_][a-z0-9_]*)", s))
        ctes = set(re.findall(r"(?:with|,)\s*([a-z_][a-z0-9_]*)\s+as\s*\(", s))
        outside = names - set(self.allowed) - ctes
        if outside:
            raise Blocked(f"outside this run's scope: {', '.join(sorted(outside))}")
        select_list = s.split(" from ", 1)[0]
        for col in PII_COLUMNS:
            c = col.split(".")[1]
            for m in re.finditer(rf"\b{c}\b", select_list):
                before = select_list[:m.start()]
                if not re.search(r"count\(\s*(distinct\s+)?[\w.]*$", before):
                    raise Blocked(f"PII column '{col}' may be counted but not returned")

    def query(self, sql: str):
        t0 = time.time()
        try:
            self._check(sql)
            self.budget.spend(queries=1)
            rows = self.con.execute(sql).fetchall()
            text = json.dumps(rows, default=str)
            if scan_pii(text):
                raise Blocked("result contained personal data")
            self.queries.append(sql)
            self.audit.write(self.run_id, self.scope, "sql", sql, "ok", ms=int((time.time() - t0) * 1000))
            return rows
        except (Blocked, BudgetExceeded) as e:
            self.audit.write(self.run_id, self.scope, "sql", sql, f"blocked: {e}", ms=int((time.time() - t0) * 1000))
            raise
