"""One way for every notebook to get data: Supabase when connected, a local copy when not.

Set DATABASE_URL in .env to read the demo schema on the Supabase branch. Without it, the
same synthetic company is built in memory, so a demo still runs with no network.
"""
from __future__ import annotations

import os
import pathlib

import pandas as pd

from . import synth

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _database_url() -> str | None:
    if os.environ.get("DATABASE_URL"):
        return os.environ["DATABASE_URL"]
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text().splitlines():
            if line.startswith("DATABASE_URL="):
                return line.split("=", 1)[1].strip() or None
    return None


class DB:
    def __init__(self):
        url = _database_url()
        if url:
            import psycopg
            self.con = psycopg.connect(url, autocommit=True, options="-c search_path=demo")
            self.source = "Supabase (demo schema)"
        else:
            self.con = synth.build()
            self.source = "local copy (no DATABASE_URL)"

    def q(self, sql: str) -> pd.DataFrame:
        """Run a read query and return a table. Write SQL both databases understand."""
        cur = self.con.execute(sql)
        return pd.DataFrame(cur.fetchall(), columns=[d[0] for d in cur.description])


def connect() -> DB:
    db = DB()
    print("Data source:", db.source)
    return db
