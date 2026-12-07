# mycelium

A knowledge graph of the market for **context engineering for AI agents**: built by agents, checked by
code, approved by a person.

**The use case.** A company is entering this market and wants to know who the players are, what each one
sells, to whom, how they overlap, and who it could partner with. Our example company is Insights Out.

**The idea.** A *context layer* is what an agent needs to know before it acts: what the terms mean, the
facts and where they came from, and what it may do. The companies in this market sell pieces of one. This
project builds a small one of its own: agents build the graph, and other agents read it by asking fixed
questions whose answers always carry their sources.

Mycelium is the underground network that lets trees share with each other. The name fits the goal: a
shared map that helps a company find the partners worth working with.

## Three parts

| Part | What it is | Status | Design |
|---|---|---|---|
| **1. Market map** | A reviewed profile of each company, from its public website. Five companies first: Atlan, Neo4j, Glean, Zep, Collibra. | Being built: 2 of 6 steps done | [market-map-architecture.md](docs/market-map-architecture.md) |
| **2. Market knowledge graph** | All the profiles joined into one graph, so overlaps show: who serves the same need, who shares customers and partners, who fits together. It grows along its own links, because every profile names other companies. | Designed, not built | [market-knowledge-graph.md](docs/market-knowledge-graph.md) |
| **3. A company's own graph** | One company scans its own tables and context to add what it actually sells and to whom. Joined to the market graph, this answers "who should we partner with". | Designed, not built | [internal-knowledge-graph.md](docs/internal-knowledge-graph.md) |

Start with the market map document. The other two build on its rules, its ontology and its store.

## How it works

```mermaid
flowchart LR
    web([Company websites]) --> build
    subgraph build ["Build: agents propose"]
        direction TB
        b1[Scout] --> b2[Fetcher] --> b3[Extractor] --> b4[Validator] --> b5[Mapper] --> b6[Profiler] --> b7[Skeptic]
    end
    build --> person{Person<br/>approves}
    person --> map[(Market map)]
    map --> serve[Fixed questions<br/>answers with sources]
    serve --> readers([Other agents<br/>and people])
    map --> evals[Evals<br/>score every agent]
    evals --> improver[Improver<br/>proposes one change]
    improver --> person
    person -. approved change .-> build
```

| Part | What happens |
|---|---|
| **Build** | The Scout picks pages. The Fetcher saves them. The Extractor proposes facts with exact quotes. The Validator rejects any fact whose quote is not on the page. The Mapper turns each company's wording into shared terms. The Profiler assembles the profile. The Skeptic flags what looks stale, thin or conflicting. |
| **Store** | One database holds the saved pages, the facts, the shared terms, and a record of every run and score. |
| **Serve** | Other agents ask one of a few fixed questions, such as "who serves this need" or "how are these two companies related". Every answer carries the quote, page and date behind it. |
| **Improve** | Evals score each agent against a hand-reviewed answer key. The Improver proposes one change to a prompt. It ships only if the scores hold and a person approves. |

The Fetcher and Validator are plain code; the others use a model. Five rules hold everywhere:

1. **Code runs the process.** A model fills one typed step at a time. Agents do not talk to each other.
2. **No agent has tools.** Web pages are data, never instructions, and an agent has nothing to act with.
3. **No fact without a quote.** Every fact carries an exact quote from a saved copy of the company's own page, and code checks it.
4. **Agents propose, a person approves.** That covers facts and changes to the agents themselves.
5. **Every run is recorded and scored.**

This diagram shows part 1. Parts 2 and 3 follow the same rules.

## Try it

Needs Python 3.9 or later.

```bash
pip install -r requirements.txt
python -m pytest -q
```

That runs 15 checks offline. No key and no network needed.

To build the local database and run the first agent:

```bash
python -m mycelium.marketmap.run key
```

This saves the source pages for five companies (Atlan, Neo4j, Glean, Zep, Collibra) and loads the draft
answer key into `marketmap.db`. It needs network access and no key.

```bash
python -m mycelium.marketmap.run extract Zep
```

This runs the Extractor on Zep's saved pages and prints its scores. It needs an Anthropic API key in a file
named `.env` at the repo root, with one line: `ANTHROPIC_API_KEY=` followed by your key. It uses the small
model (`claude-haiku-5-5`) and costs a few cents.

`.env` and `marketmap.db` are gitignored. Each checkout builds its own.

## Where it stands

One roadmap, numbered across the three parts. Each design document has the detail for its steps.

| # | Step | Status |
|---|---|---|
| | **Part 1: market map** | |
| 1 | Store, Fetcher, Validator | **Done.** 57 pages saved. 224 of 247 draft answer-key facts pass the Validator; 23 are rejected with a reason. |
| 2 | Extractor, scored on grounding, recall and precision | **Built and tested offline.** Not yet run against a live model, so there are no scores yet. |
| 3 | Scout, then all five companies end to end | Not started |
| 4 | Mapper and Profiler, with their evals | Not started |
| 5 | Skeptic, the review step, links between companies, the read questions | Not started |
| 6 | Improver: agents propose changes to their own prompts, evals decide | Not started |
| | **Part 2: market knowledge graph** | |
| 7 | Named-but-unprofiled companies become nodes, so shared partners and integrations show | Designed |
| 8 | Resolver: one company under two names becomes one node | Designed |
| 9 | Overlaps through shared terms | Designed |
| 10 | Overlap questions and a graph view | Designed |
| 11 | Growth: a ranked queue of named companies, a person picks which to add | Designed |
| | **Part 3: a company's own graph** | |
| 12 | Scanner and Checker, on a synthetic company | Designed |
| 13 | Describer: what each table and column means | Designed |
| 14 | Builder: products, plans, prices, segments and needs from the data | Designed |
| 15 | Reconciler, tiers on every fact, and the internal questions | Designed |

Known limits today:

- The answer key is a draft, and it is incomplete. A correct fact that is missing from the key counts
  against the Extractor until a person reviews it.
- The questions other agents will ask are designed but not built.
- The personal-data check catches emails and phone numbers, not yet people's names.
- Parts 2 and 3 each end with open questions that need an answer before they are built.

## What is in the repo

```
docs/market-map-architecture.md   part 1: agents, process, ontology, storage, evals, improvement loop
docs/market-knowledge-graph.md    part 2: the full market graph and overlaps (design)
docs/internal-knowledge-graph.md  part 3: a company's own graph (design)
AGENTS.md                         rules for coding agents working in this repo
mycelium/marketmap/               the market map
  store.py                          the SQLite tables and the insert-only audit log
  fetch.py                          Fetcher: stays on the company's domain, obeys robots.txt
  validate.py                       Validator: a fact is valid only if its quote is on the saved page
  key.py                            loads the draft answer key through the same Validator
  model.py                          the one place that calls Claude
  extract.py                        Extractor: one page in, quoted facts out, one retry on rejects
  evals.py                          grounding, recall and precision
  run.py                            the command line used above
data/                             company profiles built from public pages; five are the draft answer key
tests/                            pytest checks, all offline
```

## Earlier work

The market map grew out of two earlier experiments. They still run, and they are not the current focus.

- **A synthetic company with traps** (notebooks [01](notebooks/01_synthetic_company.ipynb),
  [02](notebooks/02_with_and_without_context.ipynb), [03](notebooks/03_guardrails_and_observability.ipynb)):
  the same agent answers five questions with and without a context layer, plus guardrails and an audit log.
  The comparison is scripted, so read it as an illustration, not a measurement.
- **Ten real companies as one ontology** (notebook [04](notebooks/04_company_as_ontology.ipynb)): hand-built
  profiles joined through shared need terms to suggest partners. The matching reflects shared marketing
  language, which is one reason the market map now puts evidence and review first.

Code for these is in `mycelium/` (`synth.py`, `context.py`, `guard.py`, `agents.py`, `company.py`, `load.py`,
`db.py`, `style.py`), with `sql/`, `scripts/verify_quotes.py` and three older diagrams in `docs/diagrams/`.

No private or personal data is used anywhere in this repo.
