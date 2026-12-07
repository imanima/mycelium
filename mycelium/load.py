"""Write the synthetic company as SQL for the demo schema.

    python -m mycelium.load | psql "$DATABASE_URL"

Output only: it never connects to a database itself. Run 001 and 002 first.
Reloading replaces every demo row, so the data always matches the fixed seed.
"""
from __future__ import annotations

import sys

from . import synth

TABLES = ["accounts", "contacts", "products", "plans", "purchases", "invoices", "tickets", "survey_answers"]


def _cell(v) -> str:
    if v is None:
        return r"\N"
    return str(v).replace("\\", "\\\\").replace("\t", "\\t").replace("\n", "\\n")


def dump(out=sys.stdout, seed: int = synth.SEED) -> None:
    con = synth.build(seed=seed)
    out.write("begin;\n")
    out.write("truncate " + ", ".join(f"demo.{t}" for t in TABLES) + ";\n")
    for t in TABLES:
        cur = con.execute(f"SELECT * FROM {t} ORDER BY id")
        cols = ", ".join(d[0] for d in cur.description)
        out.write(f"copy demo.{t} ({cols}) from stdin;\n")
        for row in cur:
            out.write("\t".join(_cell(v) for v in row) + "\n")
        out.write("\\.\n")
    out.write("commit;\n")


if __name__ == "__main__":
    dump()
