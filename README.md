# mycelium

A market map of **context engineering for AI agents**, built by agents and checked by code.

The question it answers: who are the companies in this market, what does each one sell, to whom, and how
do they relate to each other? Agents read each company's public website and propose facts. Code rejects
any fact whose quote is not on the page. A person approves what goes into the map.

Mycelium is the underground network that lets trees share with each other. The name fits the goal: a
shared map that helps a company find the partners worth working with.

**Status: early.** Two of six build steps are done. The first agent is built and tested, but has not yet
been run against a live model, so there are no scores to report yet. See [where it stands](#where-it-stands).

## How it works

```mermaid
flowchart LR
    seed[Company name<br/>and domain] --> scout[Scout<br/>picks pages]
    scout --> fetch[Fetcher<br/>saves each page]
    fetch --> extract[Extractor<br/>facts with quotes]
    extract --> validate{Validator<br/>quote on the page?}
    validate -- rejected, with reason --> extract
    validate -- valid --> map[Mapper<br/>shared terms]
    map --> profile[Profiler<br/>company profile]
    profile --> skeptic[Skeptic<br/>flags problems]
    skeptic --> review{Person<br/>approves}
    review --> store[(Market map)]
```

Boxes with an agent name use a model. The Fetcher and Validator are plain code. Five rules hold everywhere:

1. **Code runs the process.** A model fills one typed step at a time. Agents do not talk to each other.
2. **No fact without a quote.** Every fact carries an exact quote from a saved copy of the company's own page, and code checks it.
3. **Web pages are data, never instructions.** The agent that reads pages has no tools.
4. **Agents propose, people approve.** Nothing an agent writes is marked approved.
5. **Every run is recorded and scored.** A prompt changes only by adding a new version that scores better on the evals.

The full design, with the storage model, the eleven evals and how the agents improve, is in
**[docs/market-map-architecture.md](docs/market-map-architecture.md)**.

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

| # | Step | Status |
|---|---|---|
| 1 | Store, Fetcher, Validator | **Done.** 57 pages saved. 224 of 247 draft answer-key facts pass the Validator; 23 are rejected with a reason. |
| 2 | Extractor, scored on grounding, recall and precision | **Built and tested offline.** Not yet run against a live model. |
| 3 | Scout, then all five companies end to end | Not started |
| 4 | Mapper and Profiler, with their evals | Not started |
| 5 | Skeptic, the review step, links between companies | Not started |
| 6 | Improver: agents propose changes to their own prompts, evals decide | Not started |

Known limits:

- The answer key is a draft, and it is incomplete. A correct fact that is missing from the key counts
  against the Extractor until a person reviews it.
- The questions other agents will ask the map (`profile`, `who_serves`, `relationship`, `compare`,
  `changes`) are designed but not built.
- Later: the private side, where a company adds its own customer data to the public map.

## What is in the repo

```
docs/market-map-architecture.md   the design: agents, process, storage, evals, improvement loop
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
data/                             eleven company profiles built from public pages; five are the draft answer key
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
