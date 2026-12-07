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

## Current focus: the market map

The active work is a market map of context engineering for AI agents, built by agents and checked by code.
Five companies first (Atlan, Neo4j, Glean, Zep, Collibra), public pages only, stored in one local SQLite file.

**Read [docs/market-map-architecture.md](docs/market-map-architecture.md) first.** It defines the agents, the
process, the storage, the evals and the improvement loop, with diagrams, and says what is built so far.

```bash
pip install -r requirements.txt
python -m pytest -q                                # 15 checks, no key or network needed
python -m mycelium.marketmap.run key               # saves the source pages, loads the draft answer key
echo "ANTHROPIC_API_KEY=sk-ant-..." > .env         # your own key; .env is gitignored
python -m mycelium.marketmap.run extract Zep       # runs the Extractor on Zep and prints its scores
```

Everything below this section is the earlier work the market map grew out of.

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
python -m pytest -q          # 15 checks; see tests/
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
  marketmap/    the market map (see docs/market-map-architecture.md)
    store.py      the SQLite tables, the run states, the insert-only audit log
    fetch.py      Fetcher: saves a dated copy of a page; stays on the company's domain, obeys robots.txt
    validate.py   Validator: a fact is valid only if its quote is on the saved page
    key.py        loads the draft answer key from data/ through the same Validator
    model.py      the one place that calls Claude
    extract.py    Extractor: one page in, quoted facts out, one retry on rejects
    evals.py      grounding, recall and precision for the Extractor
    run.py        command line for the steps above
data/           eleven company models (public, sourced) and Atlan's hand-scored market candidates
scripts/        verify_quotes.py: checks every quote against its live source page
notebooks/      the four demo notebooks, with outputs; build_04.py writes notebook 04
sql/            Supabase schemas, ops tables and the demo schema
docs/           market-map-architecture.md; diagrams/ holds the three older diagrams (edit build.py to redraw)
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
