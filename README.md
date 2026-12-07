# mycelium

**Which partner should we work with?**

Every growing company asks this, and today the answer is gut feel and spreadsheets. Mycelium answers it
from two kinds of context, joined by a context layer, and shows its reasons and its doubts. A person
decides.

Mycelium is the underground network that lets trees share with each other. This project does the same for
companies.

---

## 1. The question

Internal context is what the company knows about its own customers. External context is a map of the
market. Between them sits the context layer, the role Atlan plays: what the words mean, which numbers are
certified, what is personal.

![Two kinds of context answer one question](docs/story/01-question.png)

## 2. The method

![Our method: four steps, one decision by a person](docs/story/02-method.png)

## 3. Companies as ontologies

Two companies rarely use the same words for the same thing. So every company is described in the same
eight parts, with 18 kinds of fact.

![Every company is described the same way](docs/story/03-ontology.png)

One real company in that shape: Atlan, built only from its public pages.

![One company, read as an ontology](docs/story/04-company.png)

Five real companies in the context market, joined by what two or more of them name.

![Five companies, one graph](docs/story/05-market-graph.png)

## 4. Matching the overlap

Overlap is not one thing. Shared customers and needs are a reason to partner. Shared products are a
warning.

![How we read overlap](docs/story/06-overlap-logic.png)

The overlap itself, company by company.

![Where the five overlap](docs/story/07-overlap-table.png)

The match for Atlan. Code scores each candidate on reach, complement and existing link, minus overlap.
The weights are visible, so a person can argue with them. Every row carries the doubt to check first.

![The match: who should Atlan work with?](docs/story/08-match.png)

## 5. The inside half

The match above uses only public pages. The other half is the company's own data, read through the
context layer. It runs today on Fernleaf, a company we invented, so no real customer data is used. The
same agent answers the same five questions twice: once with tables only, once with context.

![Same agent, same questions](docs/story/09-scorecard.png)

Run it yourself:

```bash
pip install -r requirements.txt
python -m mycelium.partner
```

## 6. The agent architecture

Each agent does one small job. Code runs the order. A person approves at three points. The Matcher is
code, not a model, because scoring has to be repeatable and arguable.

![The agents: three stages, three approvals](docs/diagrams/4-agent-team.png)

**The system, layer by layer.** Solid means built, gold means a stand-in or invented data, dashed means
designed and not built yet.

![The system, layer by layer](docs/story/11-system.png)

**Every agent is one typed step.** Code prepares a fixed input, the agent fills one form, and code checks
the result. No agent has tools.

![Every agent is one typed step](docs/story/12-agent-contracts.png)

**How a fact gets into the market map.** The same agents, in the order code runs them.

![How a fact gets into the market map](docs/story/10-fact-pipeline.png)

**Inside one run on a company's own data.** Six checkpoints, in the same order every time.

![Inside one agent run](docs/diagrams/5-agent-run.png)

**The guardrails.** An agent reaches data through one door, and every query passes five checks.

![The only door an agent has to the data](docs/story/13-guardrails.png)

**The store.** Where facts live, and the five questions other agents may ask of it.

![Where facts live, and how agents read them](docs/story/14-store.png)

The full design is in [docs/architecture.md](docs/architecture.md).

## 7. Evals

Nothing here is trusted because a model said so. Code grades every agent, and the scores decide whether
a change is accepted.

![How we know it works: 12 evals, graded by code](docs/story/15-evals.png)

**The context eval.** Five questions, each with a trap in the data. The same agent answers with tables
only, then with the context layer.

![Five questions, five traps](docs/story/16-traps.png)

**The Extractor's first measured run.** The numbers are in `data/results/`, and the write-up is in
[docs/results.md](docs/results.md).

![The Extractor's first run](docs/story/17-extractor-run.png)

**How the agents improve.** One change at a time, scored before and after, approved by a person.

![How the agents improve](docs/story/18-improve.png)

---

## What is real, and what is next

| Works today | Not real yet | Next |
|---|---|---|
| The whole tool, end to end, on an invented company | Atlan is a stand-in file (`mycelium/context.py`), not a live workspace | Connect a real Atlan workspace through MCP |
| Five real companies: 57 pages saved, 224 facts quote-checked | Queries are scripted; no model writes them yet | A real company's first shortlist |
| Matcher and Skeptic in code; 20 checks passing | The match for Atlan is proposed, not reviewed by Atlan | One introduction and one pilot |
| The Extractor's first run: it found 27 of 33 hand-collected facts on one company ([results](docs/results.md)) | That run's cost is not measured, and its other facts are not reviewed | A measured run on all five companies |
| A clickable demo page and five notebooks | Nothing is in Supabase; there is no review screen | The review screen |

The build order, with what "done" means for each step, is in [docs/plan.md](docs/plan.md).

## Run it

Needs Python 3.9 or later.

| Command | What it does | Needs |
|---|---|---|
| `python -m mycelium.partner` | The whole tool on the invented company | Nothing |
| `python -m pytest -q` | Runs the 20 checks | Nothing |
| `python demo/build.py` | Rebuilds the clickable demo page, `demo/mycelium-demo.html` | Nothing |
| `jupyter lab notebooks/` | Five notebooks; 05 shows the whole run step by step | Nothing |
| `python docs/story/build.py` | Redraws the pictures above from the data and the code | Google Chrome; some pictures run the tool |
| `python -m mycelium.marketmap.run key` | Saves the five companies' pages and loads their facts into `marketmap.db` | Network |
| `python -m mycelium.marketmap.run extract Zep` | Runs the Extractor on one company and prints its scores | `ANTHROPIC_API_KEY` in `.env`; a few cents |

## What is in the repo

```
mycelium/
  partner.py     the tool end to end: internal context, external context, match, scorecard
  company.py     a company as an ontology; the Matcher and the Skeptic
  context.py     stand-in for Atlan: glossary, certified metrics, personal-data tags
  guard.py       scope, guarded SQL, personal-data scan, budgets, insert-only audit log
  agents.py      the five graded questions and their grading
  synth.py       the invented company, fixed seed
  marketmap/     the market side on real companies: Fetcher, Validator, Extractor, evals
data/            public facts for five real companies, the invented market, the match candidates, results/
docs/            story/ (the pictures above), architecture.md, plan.md, results.md
demo/            the clickable demo page
notebooks/       five notebooks, with outputs
sql/             Supabase schemas, not yet applied
tests/           the checks
AGENTS.md        rules for coding agents working in this repo
```

Only invented or public data is in this repo.
