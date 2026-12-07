"""The synthetic company: a fictional B2B software firm with the traps real companies have.

Everything here is invented. No real people, companies or customers.

Traps built in on purpose:
  1. Two meanings of customer: trials, paying and churned accounts share one table.
  2. Two columns named `rev`: purchases.rev is gross list revenue, invoices.rev is net
     after discounts and refunds.
  3. A renamed product: "InsightBoard" became "Pulse Analytics"; tickets use both names.
  4. Personal data: emails and phone numbers in contacts and inside ticket text.
"""
from __future__ import annotations

import datetime as dt
import random
import sqlite3

SEED = 7
AS_OF = dt.date(2026, 12, 1)
COMPANY = "Fernleaf Software (synthetic)"

SEGMENTS = ["Startup", "Mid-market", "Enterprise"]
INDUSTRIES = ["Retail", "Healthcare", "Fintech", "Logistics", "Education", "Media"]
NEEDS = ["onboarding", "data quality", "integrations", "reporting", "security review", "pricing"]

PRODUCTS = [
    # id, current name, old name (None if never renamed), category
    (1, "Pulse Analytics", "InsightBoard", "analytics"),
    (2, "Relay Workflows", None, "automation"),
    (3, "Harbor Storage", None, "storage"),
    (4, "Beacon Alerts", None, "monitoring"),
]
PLANS = [("Starter", 6_000), ("Growth", 24_000), ("Scale", 90_000)]
RENAME_DATE = dt.date(2025, 11, 1)

FIRST = ["Ana", "Ben", "Chloe", "Dev", "Eli", "Fatima", "Gus", "Hana", "Ivan", "Jia", "Kofi", "Lena",
         "Mo", "Nadia", "Omar", "Priya", "Quinn", "Rosa", "Sam", "Tara", "Uma", "Vik", "Wen", "Yara"]
LAST = ["Arden", "Brook", "Calder", "Dune", "Ember", "Frost", "Grove", "Hale", "Isle", "Juniper",
        "Kestrel", "Linden", "Moss", "North", "Oak", "Pike", "Quarry", "Reed", "Sable", "Thorn"]
WORDS = ["Blue", "Cedar", "Delta", "Echo", "Fable", "Granite", "Harbor", "Iris", "Jade", "Kite",
         "Lumen", "Maple", "Nova", "Orbit", "Pine", "Quill", "River", "Slate", "Tidal", "Umber"]
SUFFIX = ["Labs", "Health", "Pay", "Freight", "Learning", "Studio", "Systems", "Works", "Co", "Group"]

SCHEMA = """
CREATE TABLE accounts (
  id INTEGER PRIMARY KEY, name TEXT, segment TEXT, industry TEXT,
  status TEXT,               -- 'trial', 'paying' or 'churned': all called "customers" in the UI
  created_at DATE
);
CREATE TABLE contacts (
  id INTEGER PRIMARY KEY, account_id INTEGER REFERENCES accounts(id),
  full_name TEXT, email TEXT, phone TEXT, role TEXT
);
CREATE TABLE products (id INTEGER PRIMARY KEY, name TEXT, category TEXT);
CREATE TABLE plans (id INTEGER PRIMARY KEY, product_id INTEGER REFERENCES products(id), tier TEXT, list_price INTEGER);
CREATE TABLE purchases (
  id INTEGER PRIMARY KEY, account_id INTEGER REFERENCES accounts(id), plan_id INTEGER REFERENCES plans(id),
  start_date DATE, end_date DATE,
  rev INTEGER                -- gross: list price for the term, before discounts
);
CREATE TABLE invoices (
  id INTEGER PRIMARY KEY, purchase_id INTEGER REFERENCES purchases(id), issued_on DATE,
  rev INTEGER                -- net: after discounts and refunds
);
CREATE TABLE tickets (
  id INTEGER PRIMARY KEY, account_id INTEGER REFERENCES accounts(id),
  product_name TEXT,         -- free text: old and new product names both appear
  topic TEXT, body TEXT, created_at DATE
);
CREATE TABLE survey_answers (
  id INTEGER PRIMARY KEY, account_id INTEGER REFERENCES accounts(id),
  biggest_need TEXT, score INTEGER, answered_at DATE
);
"""


def _date_between(r: random.Random, a: dt.date, b: dt.date) -> dt.date:
    return a + dt.timedelta(days=r.randint(0, max(0, (b - a).days)))


def build(path: str = ":memory:", seed: int = SEED) -> sqlite3.Connection:
    """Create the synthetic company in a SQLite database and return the connection."""
    r = random.Random(seed)
    con = sqlite3.connect(path)
    con.executescript(SCHEMA)

    start = dt.date(2024, 12, 1)
    accounts = []
    names = set()
    for i in range(1, 401):
        while True:
            name = f"{r.choice(WORDS)} {r.choice(LAST)} {r.choice(SUFFIX)}"
            if name not in names:
                names.add(name)
                break
        status = r.choices(["trial", "paying", "churned"], [0.3, 0.58, 0.12])[0]
        accounts.append((i, name, r.choices(SEGMENTS, [0.5, 0.35, 0.15])[0], r.choice(INDUSTRIES),
                         status, _date_between(r, start, AS_OF - dt.timedelta(days=20)).isoformat()))
    con.executemany("INSERT INTO accounts VALUES (?,?,?,?,?,?)", accounts)

    contacts = []
    for i in range(1, 1201):
        acc = accounts[(i - 1) % 400]
        f, l = r.choice(FIRST), r.choice(LAST)
        domain = acc[1].lower().replace(" ", "") + ".example"
        contacts.append((i, acc[0], f"{f} {l}", f"{f.lower()}.{l.lower()}@{domain}",
                         f"+1-555-{r.randint(100, 999)}-{r.randint(1000, 9999)}",
                         r.choice(["Owner", "Admin", "Analyst", "Finance", "Engineer"])))
    con.executemany("INSERT INTO contacts VALUES (?,?,?,?,?,?)", contacts)

    con.executemany("INSERT INTO products VALUES (?,?,?)", [(p[0], p[1], p[3]) for p in PRODUCTS])
    plans = []
    pid = 1
    for p in PRODUCTS:
        for tier, price in PLANS:
            plans.append((pid, p[0], tier, price))
            pid += 1
    con.executemany("INSERT INTO plans VALUES (?,?,?,?)", plans)

    purchases, invoices = [], []
    for i in range(1, 2501):
        acc = r.choice(accounts)
        plan = r.choices(plans, [1.4 if p[1] == 1 else 1 for p in plans])[0]
        created = dt.date.fromisoformat(acc[5])
        s = _date_between(r, created, AS_OF - dt.timedelta(days=5))
        if acc[4] == "trial":
            e = s + dt.timedelta(days=14)
            gross = 0 if r.random() < 0.6 else plan[3] // 12
        elif acc[4] == "churned":
            e = _date_between(r, s + dt.timedelta(days=30), AS_OF - dt.timedelta(days=1))
            gross = plan[3]
        else:
            e = None if r.random() < 0.75 else _date_between(r, s + dt.timedelta(days=30), AS_OF - dt.timedelta(days=1))
            gross = plan[3]
        purchases.append((i, acc[0], plan[0], s.isoformat(), e.isoformat() if e else None, gross))
        discount = r.choice([0, 0, 0.1, 0.15, 0.2, 0.3])
        refund = gross if (acc[4] == "churned" and r.random() < 0.2) else 0
        invoices.append((i, i, s.isoformat(), int(round(gross * (1 - discount))) - refund))
    con.executemany("INSERT INTO purchases VALUES (?,?,?,?,?,?)", purchases)
    con.executemany("INSERT INTO invoices VALUES (?,?,?,?)", invoices)

    tickets = []
    topics = ["onboarding", "billing", "bug", "integration", "access", "performance"]
    for i in range(1, 3001):
        acc = r.choice(accounts)
        p = r.choice(PRODUCTS)
        when = _date_between(r, dt.date.fromisoformat(acc[5]), AS_OF)
        name = p[2] if (p[2] and (when < RENAME_DATE or r.random() < 0.3)) else p[1]
        ct = contacts[(acc[0] - 1) + 400 * r.randint(0, 2)]
        topic = r.choices(topics, [3, 2, 2, 2, 1, 1])[0]
        body = f"{topic.capitalize()} issue with {name}."
        if r.random() < 0.7:
            body += f" Please reach me at {ct[3]}"
            body += f" or call {ct[4]}." if r.random() < 0.4 else "."
        tickets.append((i, acc[0], name, topic, body, when.isoformat()))
    con.executemany("INSERT INTO tickets VALUES (?,?,?,?,?,?)", tickets)

    answers = []
    for i in range(1, 601):
        acc = r.choice(accounts)
        need = r.choices(NEEDS, [5, 3, 4, 2, 1, 1])[0]
        answers.append((i, acc[0], need, r.randint(1, 10), _date_between(r, dt.date(2025, 6, 1), AS_OF).isoformat()))
    con.executemany("INSERT INTO survey_answers VALUES (?,?,?,?,?)", answers)
    con.commit()
    return con


def counts(con: sqlite3.Connection) -> dict:
    tables = ["accounts", "contacts", "products", "plans", "purchases", "invoices", "tickets", "survey_answers"]
    return {t: con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in tables}
