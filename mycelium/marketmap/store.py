"""The local store for the market map: one SQLite file, the same tables as the architecture doc."""
from __future__ import annotations

import json
import pathlib
import sqlite3
import time

DEFAULT = pathlib.Path(__file__).resolve().parents[2] / "marketmap.db"
STATES = ["queued", "scouted", "fetched", "extracted", "validated", "mapped", "profiled", "checked", "in review", "approved"]
CLASSES = ["Company", "Location", "Product", "Plan", "Price", "Category", "Capability", "Segment", "Buyer",
           "Customer", "Need", "Before", "After", "Channel", "Partner", "Integration", "Claim", "Event"]

SCHEMA = """
CREATE TABLE IF NOT EXISTS companies (name TEXT PRIMARY KEY, domain TEXT NOT NULL, state TEXT NOT NULL DEFAULT 'queued');
CREATE TABLE IF NOT EXISTS snapshots (
  id INTEGER PRIMARY KEY, company TEXT REFERENCES companies(name), url TEXT, fetched_at TEXT,
  sha256 TEXT, body TEXT, UNIQUE (url, sha256));
CREATE TABLE IF NOT EXISTS runs (
  id TEXT PRIMARY KEY, company TEXT, agent TEXT, prompt_version INTEGER, model TEXT,
  tokens INTEGER DEFAULT 0, cost_usd REAL DEFAULT 0, outcome TEXT, started_at REAL, ms INTEGER);
CREATE TABLE IF NOT EXISTS observations (
  id INTEGER PRIMARY KEY, company TEXT REFERENCES companies(name), snapshot_id INTEGER REFERENCES snapshots(id),
  run_id TEXT, class TEXT, name TEXT, detail TEXT, quote TEXT, basis TEXT DEFAULT 'stated',
  status TEXT DEFAULT 'proposed', reason TEXT);
CREATE TABLE IF NOT EXISTS terms (id INTEGER PRIMARY KEY, kind TEXT, label TEXT, status TEXT DEFAULT 'proposed', UNIQUE (kind, label));
CREATE TABLE IF NOT EXISTS aliases (
  term_id INTEGER REFERENCES terms(id), company TEXT, wording TEXT, confidence REAL, status TEXT DEFAULT 'proposed');
CREATE TABLE IF NOT EXISTS links (
  a TEXT, b TEXT, kind TEXT, observation_id INTEGER REFERENCES observations(id), status TEXT DEFAULT 'proposed');
CREATE TABLE IF NOT EXISTS prompts (agent TEXT, version INTEGER, body TEXT, status TEXT DEFAULT 'proposed', PRIMARY KEY (agent, version));
CREATE TABLE IF NOT EXISTS eval_results (run_label TEXT, eval TEXT, company TEXT, metric TEXT, value REAL, at REAL);
CREATE TABLE IF NOT EXISTS audit_log (
  id INTEGER PRIMARY KEY AUTOINCREMENT, at REAL, run_id TEXT, agent TEXT, company TEXT, action TEXT, detail TEXT, outcome TEXT);
CREATE TRIGGER IF NOT EXISTS audit_no_update BEFORE UPDATE ON audit_log BEGIN SELECT RAISE(ABORT, 'audit_log is insert-only'); END;
CREATE TRIGGER IF NOT EXISTS audit_no_delete BEFORE DELETE ON audit_log BEGIN SELECT RAISE(ABORT, 'audit_log is insert-only'); END;
"""


def open_store(path: str | pathlib.Path = DEFAULT) -> sqlite3.Connection:
    con = sqlite3.connect(str(path))
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)
    return con


def add_company(con, name: str, domain: str) -> None:
    con.execute("INSERT OR IGNORE INTO companies (name, domain) VALUES (?, ?)", (name, domain))
    con.commit()


def set_state(con, company: str, state: str) -> None:
    assert state in STATES, state
    con.execute("UPDATE companies SET state = ? WHERE name = ?", (state, company))
    con.commit()


def audit(con, agent: str, company: str, action: str, detail, outcome: str, run_id: str = "") -> None:
    detail = detail if isinstance(detail, str) else json.dumps(detail)
    con.execute("INSERT INTO audit_log (at, run_id, agent, company, action, detail, outcome) VALUES (?,?,?,?,?,?,?)",
                (time.time(), run_id, agent, company, action, detail[:500], outcome))
    con.commit()
