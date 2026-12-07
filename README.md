# mycelium

A knowledge layer for agents, and partner matching built on top of it.

Mycelium is the underground network that lets trees share with each other. This project builds the
same thing for companies: one ontology of companies, products, customers and needs, served to agents
with the right context and the right guardrails, so they can find the partners that bring each other customers.

**Status:** early. Three rings of context around one company: **the company** (what it sells, to whom,
which needs it meets, who it works with), **its data** (what its tables mean) and **its market** (who else
serves the same customers). Notebooks 01–03 test the data ring on a synthetic company: the same agent answers
correctly and safely only with context. Notebook 04 builds the company ring for ten real context-layer companies from their public
pages only, and joins them through shared need terms to find partners. No private or personal data is used anywhere.

## The architecture

### 1. Data
Every source gets a tier when it enters. Agents reach data only through ask functions, and get meaning from Atlan.

![Data architecture](docs/diagrams/1-data.png)

### 2. Agents
Code runs the workflow. Models fill one typed step at a time. People approve at three gates.

![Agent architecture](docs/diagrams/2-agents.png)

### 3. Security, accuracy and observability
Every agent run passes the same six checkpoints.

![Security, accuracy and observability](docs/diagrams/3-trust.png)

## Try it

```bash
pip install -r requirements.txt
python -m pytest -q          # 11 checks: traps, guardrails, audit log, budgets, loader, company models, matching
jupyter lab notebooks/
```

| Notebook | What it shows |
|---|---|
| [01 · The synthetic company](notebooks/01_synthetic_company.ipynb) | Fernleaf Software and its four traps: two meanings of customer, two `rev` columns, a renamed product, personal data in free text |
| [02 · With and without context](notebooks/02_with_and_without_context.ipynb) | Five questions, run with the schema only and with the context layer: 0 of 5 correct vs 5 of 5, and 20 emails leaked vs none. An optional live run lets Claude write its own SQL (`ANTHROPIC_API_KEY`) |
| [03 · Guardrails and observability](notebooks/03_guardrails_and_observability.ipynb) | Product scope, the PII policy, read-only access, budgets, the insert-only audit log, and a three-runs-in-a-row eval |
| [04 · Ten context-layer companies, one ontology](notebooks/04_company_as_ontology.ipynb) | Atlan, Collibra, Alation, Neo4j, Graphwise, Stardog, TigerGraph, Glean, Zep and Cognee, each modeled from its own public pages (304 quotes, each checked against the live page). Shared needs, weighted by rarity, find partners across kinds and flag competitors within one; answers for Neo4j and Atlan with evidence in both companies' words |

## What is in the repo

```
mycelium/
  synth.py      the synthetic company, fixed seed
  context.py    stand-in for Atlan: glossary, certified metrics, PII tags, a small market map
  guard.py      scope, guarded SQL, PII scan, budgets, insert-only audit log
  agents.py     the five showcase questions; scripted and live Analyst; code grading
  load.py       writes the synthetic company as SQL for the demo schema
  db.py         Supabase when DATABASE_URL is set, a local copy otherwise
  company.py    a company as an ontology; rarity-weighted Matcher and Skeptic
  style.py      one chart style for every notebook, colorblind-safe palette
data/           eleven company models (public, sourced) and Atlan's hand-scored market candidates
scripts/        verify_quotes.py: checks every quote against its live source page
notebooks/      the four demo notebooks, with outputs; build_04.py writes notebook 04
sql/            Supabase schemas, ops tables and the demo schema
docs/diagrams/  the three diagrams; edit build.py and run it to redraw them
tests/          pytest checks
```

## Roadmap

1. Load the synthetic company into a `demo` schema on a Supabase branch:
   ```bash
   psql "$DATABASE_URL" -f sql/001_schemas.sql -f sql/002_demo.sql
   python -m mycelium.load | psql "$DATABASE_URL"
   ```
2. Move the guardrails into Supabase: ask functions, row-level security, `ops.audit_log`.
3. Catalog the `demo` schema in Atlan and swap `context.lookup()` for Atlan's MCP server.
4. Run the 20-question eval with and without Atlan and publish the scorecard.
5. Company ontology, reviewed by its owner; add the private ring; rerun the partner match.
