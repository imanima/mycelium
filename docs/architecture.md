# Architecture

Mycelium answers "which partner should we work with?" by joining what a company knows about its own
customers with a map of its market. This page describes the simplest system that does that well: three
agents, code that checks each one, and a person who decides. It is not production-ready and does not try
to be. The build order is in [plan.md](plan.md).

## 1. The system on one page

![Three agents, one decision](story/10-agents.png)

| Stage | Agent | Code around it | What comes out |
|---|---|---|---|
| **Outside**: map the market | **Extractor** reads saved public pages and proposes facts, each with its exact quote | The Fetcher saves the pages. The Validator keeps a fact only if its quote is on the page | A market map: facts with sources |
| **Inside**: read the company's own data | **Analyst** turns a business question into queries | The Guard runs five checks on every query. The context layer says what the words mean and what is personal | Internal context: counts only |
| **Decide**: join the two | **Skeptic** adds the doubt to check first on every match | The Matcher scores every candidate with visible weights | A shortlist, and a person picks |

## 2. Why three agents

An agent earns its place when the job needs reading or judgement that code cannot do. Everything else is
code, because code is repeatable and can be tested.

| Job | Who does it | Why |
|---|---|---|
| Read a web page and find the facts | Extractor, an agent | Needs reading |
| Turn a business question into queries | Analyst, an agent | Needs judgement about which data answers the question |
| Say what could be wrong with a match | Skeptic, an agent | Needs judgement; today it is a set of rules |
| Save pages, check quotes, guard queries, score matches | Code | Must give the same result every time |
| Pick the pages to read | A person, as a fixed list | Five companies do not need an agent for this |
| Group facts into a company profile | Code | The fact's class already says where it belongs |
| Compare two companies' wording | Code, by exact name | Good enough for five companies; the weak spot when there are more |
| Improve a prompt | A person, reading the eval scores | One change at a time, scored before and after |

**Left out on purpose:** a Scout, a Mapper, a Profiler, an Improver and an Introducer. Each is a job that
code or a person does today. One becomes an agent only when an eval shows that code is no longer enough.

## 3. The rules

| Rule | Why |
|---|---|
| Code runs the order; agents never talk to each other | A fixed process can be tested step by step. A free conversation between agents cannot. |
| An agent fills one form | It gets a fixed input and returns one typed result, so text on a web page cannot make it do anything else. |
| No fact without a quote from a saved page | Code can check a quote. Made-up facts are rejected before anyone reads them. |
| Agents propose; a person decides | No agent approves a fact or picks a partner. |
| Code grades | Quotes, answers and counts are checked exactly. No model grades another model. |
| No personal data | Answers about people are counts. No names, emails or phone numbers are stored or returned. |
| Every run is recorded | The audit log accepts new rows and refuses edits. |

## 4. The three agents

![What each agent is given, and what it returns](story/11-agent-contracts.png)

| Agent | Code gives it | It returns | Code checks it | Status |
|---|---|---|---|---|
| **Extractor** | One saved page and the list of fact classes | Facts: class, name, exact quote, stated or inferred | Validator: the quote is on the page and holds no personal data. One retry, then rejected | Built. Run once, on Zep |
| **Analyst** | A business question, the tables it may see, the context layer | Queries, then one answer | Guard: scope, read-only, personal data, budget, audit log | The queries are scripted today. The version where a model writes them is written and not yet run |
| **Skeptic** | A scored candidate and the company's own facts | The doubts to check first | Competitors are listed, never proposed. No match leaves without a doubt | Rules today |

The Analyst's only tools are the guarded query and the context lookup. The other two have no tools.

**The Guard** is the only door to the company's data.

![The only door an agent has to the data](story/12-guardrails.png)

## 5. The data

- **A fact** has a class (one of 18, in eight parts), a short name, the exact quote, the saved page it came
  from, whether it was stated or inferred, and a status: proposed, valid, rejected or approved.
- **The market map** is one local SQLite file, `marketmap.db`: the saved pages, the facts, every run and
  every score.
- **The company's own data** is an invented company, Fernleaf, so no real customer data is used.
- **The context layer** is a stand-in file, `mycelium/context.py`: a glossary, certified numbers and
  personal-data tags. This is the role Atlan plays.

## 6. Evals

One eval for each agent, graded by code.

![One eval for each agent, graded by code](story/13-evals.png)

| Agent | The question | Result today | Read with care |
|---|---|---|---|
| Extractor | Does it find real facts? | 244 of 244 quotes on the page; 27 of 33 hand-collected facts found | One run, one company. Cost not measured. See [results.md](results.md) |
| Analyst | Does context change the answer? | 5 of 5 right with the context layer; 0 of 5 with tables only | Invented company, scripted queries |
| Matcher and Skeptic | Is the shortlist safe to act on? | 2 of 2 competitors kept off; 5 of 5 matches carry a doubt | Nobody at Atlan has reviewed the facts |
| Every agent | Does anything personal get out? | 0 personal fields; 3 of 3 forbidden attempts refused | Covers emails and phone numbers, not people's names |

To improve an agent: change one thing, run its eval before and after, and keep the change only if the
score holds and a person agrees.

## 7. What is built, and known limits

| Piece | Status |
|---|---|
| Fetcher, Validator, the store | Built and tested. 57 pages saved; 224 of 247 hand-collected facts pass the Validator |
| Extractor | Built and run once, on Zep |
| Guard, context layer stand-in, the five questions | Built and tested, on the invented company |
| Analyst | Scripted today |
| Matcher and Skeptic | Built as code, on the invented company and on Atlan |
| A screen where a person reviews facts | Not built |

- The 247 facts in `data/` were collected by hand and are the draft answer key. It is not complete, so a
  correct fact that is missing from it counts against the Extractor until someone reviews it.
- A one-word quote passes the Validator. That check needs tightening.
- Companies are compared by exact name, so two wordings for the same need do not match yet.

## 8. Run it

```bash
pip install -r requirements.txt
python -m pytest -q                                # the checks; no key, no network
python -m mycelium.partner                         # the whole tool on the invented company
python -m mycelium.marketmap.run key               # saves the source pages and loads the draft key into marketmap.db
python -m mycelium.marketmap.run extract Zep       # needs ANTHROPIC_API_KEY in .env at the repo root
```

| File | What it is |
|---|---|
| `mycelium/partner.py` | The tool end to end |
| `mycelium/agents.py` | The Analyst and its five graded questions |
| `mycelium/company.py` | The Matcher and the Skeptic |
| `mycelium/guard.py`, `mycelium/context.py` | The Guard and the context layer stand-in |
| `mycelium/marketmap/` | Fetcher, Validator, Extractor, the store and the Extractor's evals |
| `tests/` | The checks |
