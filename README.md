# mycelium

**Which partner should we work with?** Mycelium answers that question for a company by joining two kinds
of context, and shows its reasons and its doubts.

| | Where it comes from | What it tells the agent |
|---|---|---|
| **Internal context** | The company's own data: CRM, billing, support, surveys | Who the customers are, what they pay for, what they still need |
| **External context** | The market: other companies' public pages | Who else serves those customers, and with what |
| **The context layer** | Atlan's role (a stand-in file today) | What the words mean, which numbers are certified, what is personal |

Mycelium is the underground network that lets trees share with each other. This project does the same for
companies.

## What works today

**1. The whole tool, on an invented company.** One command runs every step on Fernleaf, a made-up software
firm with a made-up market: it reads the context rules, builds the internal picture as counts only, reads
the market map, proposes partners with reasons and doubts, and prints a scorecard.

```bash
pip install -r requirements.txt
python -m mycelium.partner
```

The result: with context, 5 of 5 graded questions are right; with tables only, 0 of 5. No personal data
reaches the output. Competitors are listed, never proposed.

**2. The market side, on five real companies.** Atlan, Neo4j, Glean, Zep and Collibra: 57 of their public
pages are saved, and 224 facts have passed a check that the exact quote is on the page. This is what those
facts say the five have in common:

![What the five companies share](docs/shared-links.png)

**3. A clickable demo page**, `demo/mycelium-demo.html`, with five steps. `python demo/build.py` rebuilds it
from the code.

## What is not real yet

- **Fernleaf and its market are invented.** No real company's internal data has been used.
- **The queries are scripted.** No model writes them yet, so the result is the same every time.
- **No agent has produced a fact.** The 224 facts were collected by hand, then checked by code. The first
  agent, the Extractor, is built and tested but has never been run against a live model.
- **Atlan is a stand-in file**, `mycelium/context.py`, not a connected workspace.
- **Nothing is in Supabase.** `sql/001_schemas.sql` has not been applied.
- **There is no review screen, no introduction and no pilot tracking.**

## How it is meant to work

![The agents: three stages, three approvals](docs/diagrams/4-agent-team.png)

Each agent does one small job, code runs the order, and a person approves at three points. Of these, the
Matcher and the Skeptic exist as code, and the Extractor exists but has not run live.

Five rules hold everywhere:

1. Agents propose; a person approves.
2. No fact without a source: a quote from a saved page, or a query that code can re-run.
3. Code scores the matches, so results can be repeated and questioned. Models extract, map and write.
4. Agents never see names, emails or phone numbers. Answers about people are counts only.
5. Every run is logged, and the log cannot be edited.

## Run it

Needs Python 3.9 or later.

| Command | What it does | Needs |
|---|---|---|
| `python -m pytest -q` | Runs the 20 checks | Nothing |
| `python -m mycelium.partner` | The whole tool on the invented company | Nothing |
| `python demo/build.py` | Rebuilds the demo page | Nothing |
| `jupyter lab notebooks/` | Five notebooks; 05 shows the whole run step by step | Nothing |
| `python -m mycelium.marketmap.run key` | Saves the five companies' pages and loads their facts into `marketmap.db` | Network |
| `python -m mycelium.marketmap.run graph` | Redraws the picture above | The step before |
| `python -m mycelium.marketmap.run extract Zep` | Runs the Extractor on Zep's pages and prints its scores | `ANTHROPIC_API_KEY` in `.env`; a few cents |

## What is in the repo

```
mycelium/
  partner.py     the tool end to end: internal context, external context, match, scorecard
  context.py     stand-in for Atlan: glossary, certified metrics, personal-data tags, market map loader
  guard.py       scope, guarded SQL, personal-data scan, budgets, insert-only audit log
  agents.py      the five graded questions and their grading
  synth.py       the invented company, fixed seed
  company.py     a real company as an ontology (Atlan, public facts); Matcher and Skeptic
  marketmap/     the market side on real companies: Fetcher, Validator, Extractor, evals, graph
demo/            the clickable demo page
data/            public facts for five real companies, the invented market, the market candidates
notebooks/       five notebooks, with outputs
sql/             Supabase schemas, not yet applied
docs/            architecture.md, plan.md, diagrams
tests/           the checks
AGENTS.md        rules for coding agents working in this repo
```

## Next

The build order, with what "done" means for each step, is in [docs/plan.md](docs/plan.md). The design of
the market-side agents is in [docs/architecture.md](docs/architecture.md).

Only invented or public data is in this repo.
