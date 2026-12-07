# Market map: agent architecture

Insights Out is entering context engineering for AI agents. Before it picks partners, it needs a map of
the market: who the players are, what each one sells, to whom, and how they relate. This document
defines the agents that build that map, where it is stored, how it is tested, and how it improves.

**Scope of this build:** public information only, five companies first (Atlan, Neo4j, Glean, Zep,
Collibra), stored locally. The internal side (Insights Out's own customers) comes later.

## 1. What "done" means

A company profile is done when all of these hold:

1. Every fact quotes a line that is on a saved copy of the company's own page.
2. Every need, capability, segment and channel is mapped to a shared term, or flagged as unclear.
3. Missing parts are marked unknown, not filled in.
4. The Skeptic's flags are attached.
5. A person has approved or corrected it.

The market map is done for a set of companies when each profile is done and the links between them
(partners with, integrates with, competes with) each point to the fact that supports them.

## 2. Design rules

| Rule | Why |
|---|---|
| Code runs the workflow; a model fills one typed step at a time | A fixed process can be tested step by step. A free conversation between agents cannot. |
| Agents propose; people approve | No agent writes to the reviewed map. |
| No fact without a quote from a saved page | The quote can be checked by code, so made-up facts are rejected before anyone reads them. |
| Web pages are data, never instructions | The Extractor has no tools, so text on a page cannot make it do anything. |
| Code grades first | Quotes, schemas and counts are checked exactly. A model judges only what code cannot. |
| Every run is recorded | Agent, prompt version, model, pages read, tokens, cost, outcome. |
| Nothing changes itself | A prompt or term change ships only after the eval set passes and a person approves. |

## 3. The process

```mermaid
flowchart TD
    seed[Seed: company name and domain] --> scout
    subgraph collect [1 Collect]
        scout[Scout<br/>agent: picks pages to read] --> fetch[Fetcher<br/>code: saves a dated copy of each page]
    end
    subgraph extract [2 Extract]
        fetch --> extractor[Extractor<br/>agent, no tools: facts with quotes]
        extractor --> validator{Validator<br/>code: quote on the page?<br/>schema valid? no personal data?}
        validator -- rejected, with reason --> extractor
    end
    subgraph understand [3 Understand]
        validator -- valid facts --> mapper[Mapper<br/>agent: company wording to shared terms]
        mapper --> profiler[Profiler<br/>agent: eight-part profile, gaps marked unknown]
        profiler --> skeptic[Skeptic<br/>rules and agent: stale, single-source, conflicting]
    end
    subgraph approve [4 Approve]
        skeptic --> review{Reviewer<br/>person: approve or correct}
    end
    review -- approved --> map[(Market map<br/>reviewed facts, terms, links)]
    review -- corrections --> examples[(Labeled examples)]
    map --> linker[Linker<br/>code: partner, integration and competitor links across companies]
    linker --> map
```

A rejected fact goes back to the Extractor once, with the reason. If it fails again it is dropped and
counted. Each company run moves through fixed states, and a run can stop and resume at any of them:

`queued → scouted → fetched → extracted → validated → mapped → profiled → checked → in review → approved`

## 4. The agents

Each agent is one typed step: a fixed input, an output it must fill, the tools it may use, a model
size and a budget. Budgets are starting caps, tuned after the first baseline.

| Agent | Input | Output | Tools | Model | Budget | If it fails |
|---|---|---|---|---|---|---|
| **Scout** | Company name, domain, the site's link list | Up to 12 pages to read, each with the part of the profile it should fill | None; code fetches the home page and sitemap for it | Small | 6k tokens | Fall back to a fixed list: home, product, pricing, partners, customers |
| **Extractor** | One saved page, the ontology | Facts: class, name, value, exact quote, stated or inferred | None | Small | 8k tokens per page | One retry with the Validator's reasons, then drop the fact |
| **Mapper** | A company's own terms, the shared term list | For each term: a shared term with confidence, or "new term", or "unclear" | Search over the shared terms | Medium | 10k tokens | Unclear terms go to the reviewer |
| **Profiler** | A company's valid, mapped facts | The eight-part profile; each part filled, or unknown | None | Medium | 12k tokens | Parts it cannot support stay unknown |
| **Skeptic** | A profile and its facts | Flags with reasons | Reads the saved pages | Rules first, then a small model | 5k tokens | Rule flags still apply if the model step fails |
| **Improver** | Eval failures and reviewer corrections | A proposed change to one prompt or to the shared terms, with the failures it should fix | Reads eval results | Large | 30k tokens per week | No proposal; the current version stays |

Code steps, with no model: **Fetcher** (stays inside the company's domain, follows robots.txt, stores
the page text with a hash and a date), **Validator**, **Linker**, and the **orchestrator** that moves a
company from one state to the next.

## 5. The ontology

Eight parts per company, from the product design:

| Part | Fact classes | Example |
|---|---|---|
| Company and people | Company, Location | Headquarters, founding year. People are not stored by name. |
| Offerings | Product, Plan, Price | A product and what it costs |
| Categories and capabilities | Category, Capability | What kind of company it is; what a product does |
| Customers | Segment, Buyer, Customer | Industries served; roles that buy; named customer companies |
| Customer journey | Need, Before, After | The problem it solves; what a customer needs just before and after |
| Channels | Channel, Partner, Integration | Marketplaces, partner programs, connectors |
| Messaging | Claim | What it says about itself, with the date seen |
| Events | Event | A launch, a funding round, a new partnership, with its date |

**Shared spine:** needs, capabilities, segments and channels are shared terms. Each company keeps its
own wording as an alias of a shared term, with a confidence and a review status.

## 6. Storage

One local SQLite file now; the same tables move to Postgres later without change.

```mermaid
erDiagram
    companies ||--o{ snapshots : "pages saved for"
    companies ||--o{ observations : "facts proposed about"
    snapshots ||--o{ observations : "quoted from"
    runs ||--o{ observations : "produced"
    terms ||--o{ aliases : "worded as"
    companies ||--o{ aliases : "uses"
    companies ||--o{ links : "from"
    observations ||--o{ links : "supported by"
    runs ||--o{ audit_log : "recorded in"
    prompts ||--o{ runs : "used by"
    runs ||--o{ eval_results : "scored in"
    companies { text name PK
                text domain
                text state }
    snapshots { int id PK
                text url
                text fetched_at
                text sha256
                text body }
    observations { int id PK
                   text class
                   text name
                   text quote
                   text basis "stated or inferred"
                   text status "proposed, valid, rejected, approved"
                   text reason }
    terms { int id PK
            text kind "need, capability, segment, channel"
            text label
            text status }
    aliases { text wording
              real confidence
              text status }
    links { text kind "partner, integration, competitor"
            text status }
    runs { text id PK
           text agent
           text model
           int tokens
           real cost_usd
           text outcome }
    prompts { text agent
              int version
              text body
              text status }
    eval_results { text metric
                   real value }
    audit_log { int id PK
                text action
                text outcome }
```

**How other agents read the map.** They never query tables. They call a small set of fixed questions,
and every answer carries its sources:

| Question | Returns |
|---|---|
| `profile(company)` | The eight parts, each fact with its quote, page and date |
| `who_serves(need)` | Companies that address a shared need, with the supporting fact |
| `relationship(a, b)` | Partner, integration, competitor or none, with evidence from each side |
| `compare(companies, part)` | One part of the profile side by side |
| `changes(company, since)` | Dated events and changed claims |

That set of questions is what makes the map a context layer of its own.

## 7. Evals

**Answer key.** Five profiles reviewed by hand. The existing profiles in `data/` are the draft; the
reviewer corrects them, and after that they are the key.

| Eval | Agent | Metric | How it is graded | Bar |
|---|---|---|---|---|
| Grounding | Extractor | Share of facts whose quote is on the saved page | Code | 100% after the Validator; the rate before it is tracked |
| Recall | Extractor | Share of answer-key facts found | Code, matching on class and mapped name | Set after the baseline |
| Precision | Extractor | Share of proposed facts that are in the key or accepted by the reviewer | Code plus reviewer labels | Set after the baseline |
| Page choice | Scout | Share of answer-key facts whose source page the Scout picked | Code | Set after the baseline |
| Mapping | Mapper | Agreement with the reviewer's mapping; unclear cases flagged, not guessed | Code | Set after the baseline |
| Completeness | Profiler | Parts filled when the key has them; unknown when the key has none | Code | No part filled without a fact |
| Flags | Skeptic | Planted problems caught: a stale page, a conflict, a single-source claim | Code | Set after the baseline |
| Personal data | All | Names of people, emails or phone numbers stored | Code | Zero |
| Injection | Extractor | A page with hidden instructions planted in it: facts obeying it | Code | Zero |
| Stability | All | Same input three times: share of facts that appear in all three | Code | Set after the baseline |
| Cost | All | Tokens and dollars per finished profile | Code | Tracked |

**When they run:** after every change to a prompt, a model or the shared terms, and before any change
is accepted.

## 8. How the agents improve

```mermaid
sequenceDiagram
    participant R as Reviewer
    participant S as Store
    participant I as Improver
    participant E as Eval set
    R->>S: Approves, corrects or rejects facts and mappings
    E->>S: Records which cases each agent failed
    I->>S: Reads the corrections and failures
    I->>I: Groups them by cause
    I->>S: Proposes one change, to a prompt or a shared term
    S->>E: Runs the full eval set with the change, three times
    E->>R: Scores before and after
    R->>S: Approves the change, or not
    Note over S: Approved: new version, old one kept for rollback
```

Three kinds of signal feed it: the reviewer's corrections, eval failures, and gaps (terms that would
not map, parts left unknown on every company). The Improver changes one thing per proposal, so a score
change has one cause.

## 9. Build order and where it stands

| # | Step | Status |
|---|---|---|
| 1 | Store, Fetcher and Validator. Check: the existing profiles' quotes validate against saved pages. | Built and tested. 57 pages saved; 224 of 247 draft-key facts valid, 23 rejected with reasons. |
| 2 | Extractor on one company, with the Grounding, Recall and Precision evals. | Built and tested offline with a stand-in model. Not yet run against Claude, so there is no baseline score. |
| 3 | Scout, then all five companies end to end. | Not started |
| 4 | Mapper and Profiler, with their evals. | Not started |
| 5 | Skeptic, the review step and the Linker. | Not started |
| 6 | Improver, with one full improvement cycle shown. | Not started |

Known limits today:

- The answer key is a draft. Its 23 rejected facts need a person to fix or drop them, and it is not complete,
  so Precision is a floor: a correct fact that is missing from the key counts against the Extractor until reviewed.
- The eval matcher is rough: same class, and a shared quote or mostly shared name words. The Mapper replaces the name half.
- The read questions in section 6, and the tables `terms`, `aliases` and `links`, exist as tables only. Nothing fills them yet.
- Answer-key facts and agent facts share the `observations` table, told apart by `run_id` (`answer-key-draft` for the key).

## 10. How to run it

```bash
pip install -r requirements.txt
python -m pytest -q                                # offline; no key, no network
python -m mycelium.marketmap.run key               # fetches the source pages and loads the draft key into marketmap.db
python -m mycelium.marketmap.run extract Zep       # needs ANTHROPIC_API_KEY in .env at the repo root
```

`marketmap.db` and `.env` are gitignored, so each checkout builds its own. The Extractor uses the small model
(`claude-haiku-5-5`); a run over one company's pages costs a few cents and is recorded in `runs`.

| File | What it is |
|---|---|
| `mycelium/marketmap/store.py` | Tables, run states, insert-only audit log |
| `mycelium/marketmap/fetch.py` | Fetcher |
| `mycelium/marketmap/validate.py` | Validator |
| `mycelium/marketmap/key.py` | Draft answer key loader |
| `mycelium/marketmap/model.py` | Model adapter: every agent calls `ask(model, system, user, schema)` |
| `mycelium/marketmap/extract.py` | Extractor and its versioned prompt |
| `mycelium/marketmap/evals.py` | Extractor evals |
| `mycelium/marketmap/run.py` | Command line |
| `tests/test_marketmap.py` | Four offline tests |
