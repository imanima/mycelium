# mycelium

A knowledge graph of the market for **context engineering for AI agents**. Agents read each company's public
website and propose facts. Code rejects any fact whose quote is not on the page. A person approves what goes in.

It is for a company looking at this market that wants to know who the players are, what each one sells,
how they overlap, and who it could partner with.

## What exists today

Five companies: Atlan, Neo4j, Glean, Zep and Collibra. 57 of their pages are saved, and 224 facts about
them have passed the quote check. This is what those facts say the five have in common:

![What the five companies share](docs/shared-links.png)

Every line is one checked fact: a partner or an integration that a company names on its own site.
Databricks is named by all five. Two of the five already connect to each other: Glean integrates with
Atlan, and Zep with Neo4j.

**What this is not yet.** These facts were collected by hand, then checked by code. The first agent, which
is meant to collect them instead, is built and tested but has never been run against a live model. Nothing
here was produced by an agent.

## How it is meant to work

```mermaid
flowchart LR
    web([Company websites]) --> scout[Scout<br/>picks pages] --> fetch[Fetcher<br/>saves them] --> extract[Extractor<br/>facts with quotes]
    extract --> validate{Validator<br/>quote on the page?}
    validate -- no, with the reason --> extract
    validate -- yes --> later[Mapper, Profiler, Skeptic]
    later --> person{Person<br/>approves}
    person --> kg[(Market graph)]
```

| Step | What it does | Built |
|---|---|---|
| Fetcher | Saves a dated copy of a page. Stays on the company's own site and obeys robots.txt. | Yes |
| Validator | Accepts a fact only if its exact quote is on the saved page. | Yes |
| Extractor | An agent that reads one page and proposes facts with quotes. Scored against hand-checked facts. | Yes, never run live |
| Scout | An agent that picks which pages to read. | No |
| Mapper, Profiler, Skeptic | Put different companies' wording on shared terms, assemble a profile, flag weak spots. | No |
| Improver | Proposes a change to an agent's prompt; it ships only if scores hold and a person approves. | No |

The design, with every agent, the storage and the tests, is in [docs/architecture.md](docs/architecture.md).
Where it goes after these five companies is in [docs/plan.md](docs/plan.md).

## Run it

Needs Python 3.9 or later.

```bash
pip install -r requirements.txt
python -m pytest -q
```

Runs the checks offline. No key and no network needed.

```bash
python -m mycelium.marketmap.run key
```

Saves the companies' pages and loads the hand-collected facts into a local database, `marketmap.db`. Needs network access.

```bash
python -m mycelium.marketmap.run graph
```

Redraws the picture above from the database.

```bash
python -m mycelium.marketmap.run extract Zep
```

Runs the Extractor on Zep's pages and prints its scores. Needs an Anthropic API key in a file named `.env`
at the repo root, one line: `ANTHROPIC_API_KEY=` followed by your key. Costs a few cents.

## What is in the repo

```
README.md             this page
docs/architecture.md  the design, and what is built
docs/plan.md          later stages, not built
docs/shared-links.png the picture above
data/                 the hand-collected facts for the five companies, each with its source page and quote
mycelium/marketmap/   the code: store, fetch, validate, key, model, extract, evals, graph, run
tests/                offline checks
AGENTS.md             rules for coding agents working in this repo
```

Earlier experiments (a synthetic company, four notebooks) are no longer on `main`. They are kept under the
git tag `earlier-work`.

No private or personal data is used anywhere in this repo.
